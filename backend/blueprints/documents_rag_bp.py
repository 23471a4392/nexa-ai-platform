"""Documents, RAG chunking, embeddings, hybrid search, guardrails, knowledge graph, and cache routes."""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from flask import Blueprint, Response, jsonify, request

from core_helpers import create_notification, get_current_user, log_audit
from db import get_db
from services.chunker import persist_document_chunks
from services.doc_inspector import get_document_chunks, get_document_detail, summarize_document
from services.doc_metadata import normalize_tags, update_document_revision, update_document_tags
from services.doc_parser import format_size_bytes, parse_document_bytes
from services.embedder import embed_document_chunks, embed_text
from services.export_service import export_documents
from services.guardrail_engine import evaluate_guardrails
from services.knowledge_graph import build_knowledge_graph
from services.pii_redactor import detect_and_redact_pii
from services.query_cache import rag_query_cache
from services.rbac_service import enforce_permission
from services.retriever import hybrid_search
from utils.validators import sanitize_text

documents_rag_bp = Blueprint("documents_rag_bp", __name__)


@documents_rag_bp.get('/api/documents')
def list_documents():
    search = request.args.get('search', '').strip().lower()
    doc_type = request.args.get('type', 'all').strip().lower()
    tag_filter = request.args.get('tag', '').strip().lower()

    conn = get_db()
    cur = conn.cursor()
    query = 'SELECT * FROM documents WHERE 1=1'
    params = []

    if doc_type != 'all':
        query += ' AND LOWER(doc_type) = ?'
        params.append(doc_type)
    if search:
        query += ' AND (LOWER(name) LIKE ? OR LOWER(content) LIKE ?)'
        params.extend([f"%{search}%", f"%{search}%"])

    query += ' ORDER BY created_at DESC'
    cur.execute(query, params)
    docs = []
    for r in cur.fetchall():
        d = dict(r)
        tags = json.loads(d.get('tags_json') or '[]')
        d['tags'] = tags
        d['version'] = d.get('version') or 1
        if tag_filter and tag_filter not in [t.lower() for t in tags]:
            continue
        docs.append(d)
    conn.close()
    return jsonify(docs)


@documents_rag_bp.post('/api/documents/upload')
def upload_document():
    """Ingest a multipart file or raw text payload with automatic format parsing and indexing."""
    user = get_current_user() or {'id': 'u_km', 'name': 'Knowledge Specialist'}
    if 'file' in request.files:
        uploaded = request.files['file']
        filename = sanitize_text(uploaded.filename or 'Uploaded_Document.txt', max_length=180) or 'Uploaded_Document.txt'
        raw_bytes = uploaded.read()
        content, doc_type = parse_document_bytes(raw_bytes, filename)
        size_bytes = format_size_bytes(len(raw_bytes))
    else:
        data = request.get_json(silent=True) or {}
        filename = sanitize_text(data.get('name', 'Uploaded_Document.txt'), max_length=180) or 'Uploaded_Document.txt'
        raw_content = str(data.get('content', ''))
        content, doc_type = parse_document_bytes(raw_content.encode('utf-8'), filename)
        size_bytes = format_size_bytes(len(raw_content.encode('utf-8')))

    if not content.strip():
        return jsonify({"error": "Uploaded document contains no extractable text"}), 400

    doc_id = f"doc_{uuid.uuid4().hex[:8]}"
    vectors_count = int(len(content) * 1.8) + 120
    now = datetime.now(timezone.utc).isoformat()

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        '''
        INSERT INTO documents (id, workspace_id, user_id, name, doc_type, size_bytes, vectors_count, chunks_count, status, content, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''',
        (doc_id, 'ws_enterprise_1', user['id'], filename, doc_type, size_bytes, vectors_count, 0, 'Indexed', content, now),
    )
    conn.commit()
    conn.close()

    persisted_chunks = persist_document_chunks(doc_id, content)
    embed_document_chunks(doc_id)
    chunks_count = len(persisted_chunks)

    conn = get_db()
    cur = conn.cursor()
    cur.execute('UPDATE documents SET chunks_count = ? WHERE id = ?', (chunks_count, doc_id))
    log_audit(conn, user['id'], user['name'], 'DOCUMENT_UPLOAD', f"Parsed and indexed {filename} ({doc_type}, {chunks_count} chunks)")
    conn.commit()
    conn.close()
    rag_query_cache.invalidate_all()

    return jsonify({
        "status": "success",
        "id": doc_id,
        "name": filename,
        "doc_type": doc_type,
        "size_bytes": size_bytes,
        "vectors_count": vectors_count,
        "chunks_count": chunks_count,
    }), 201


@documents_rag_bp.post('/api/documents')
def create_document():
    user = get_current_user() or {'id': 'u_km', 'name': 'Knowledge Specialist'}
    data = request.get_json(silent=True) or {}
    name = data.get('name', '').strip() or 'Untitled_Document.pdf'
    doc_type = data.get('type', 'PDF').strip()
    content = data.get('content', '').strip() or 'Indexed knowledge content.'
    size_bytes = data.get('size', '1.5 MB')
    tags = normalize_tags(data.get('tags', []))
    pii_redactions = 0
    if data.get('redact_pii'):
        redaction = detect_and_redact_pii(content)
        content = redaction['redacted_text']
        pii_redactions = redaction['redaction_count']

    doc_id = f"doc_{uuid.uuid4().hex[:8]}"
    vectors_count = int(len(content) * 1.8) + 120
    now = datetime.now(timezone.utc).isoformat()

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        '''
        INSERT INTO documents (id, workspace_id, user_id, name, doc_type, size_bytes, vectors_count, chunks_count, status, content, tags_json, version, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
        ''',
        (doc_id, 'ws_enterprise_1', user['id'], name, doc_type, size_bytes, vectors_count, 0, 'Indexed', content, json.dumps(tags), now),
    )
    conn.commit()
    conn.close()

    persisted_chunks = persist_document_chunks(doc_id, content)
    embed_document_chunks(doc_id)
    chunks_count = len(persisted_chunks)

    conn = get_db()
    cur = conn.cursor()
    cur.execute('UPDATE documents SET chunks_count = ? WHERE id = ?', (chunks_count, doc_id))
    log_audit(conn, user['id'], user['name'], 'DOCUMENT_INDEX', f"Uploaded and indexed {name} ({vectors_count} vectors, {chunks_count} chunks)")
    create_notification(conn, 'all', user['id'], 'Document Ingested', f"{name} is indexed and accessible for RAG.", 'success')
    conn.commit()
    conn.close()
    rag_query_cache.invalidate_all()

    return jsonify({
        "status": "success",
        "id": doc_id,
        "name": name,
        "doc_type": doc_type,
        "vectors_count": vectors_count,
        "chunks_count": chunks_count,
        "pii_redactions": pii_redactions,
    }), 201


@documents_rag_bp.get('/api/knowledge/graph')
def knowledge_graph_endpoint():
    """Return document-entity knowledge graph nodes and relationship edges."""
    limit_docs = max(1, min(200, int(request.args.get('limit', 50))))
    return jsonify(build_knowledge_graph(limit_docs=limit_docs))


@documents_rag_bp.post('/api/guardrails/check')
def check_guardrails_endpoint():
    """Run prompt-injection and safety policy checks on candidate text."""
    data = request.get_json(silent=True) or {}
    text = str(data.get('text', ''))
    threshold = float(data.get('threshold', 0.8))
    return jsonify(evaluate_guardrails(text, block_threshold=threshold))


@documents_rag_bp.post('/api/documents/redact')
def redact_document_preview():
    """Scan and redact PII from arbitrary document text before indexing."""
    data = request.get_json(silent=True) or {}
    text = str(data.get('text', ''))
    return jsonify(detect_and_redact_pii(text))


@documents_rag_bp.post('/api/documents/<doc_id>/reindex')
def reindex_document(doc_id):
    user = get_current_user() or {'id': 'u_km', 'name': 'Knowledge Specialist'}
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM documents WHERE id = ?', (doc_id,))
    doc = cur.fetchone()
    if not doc:
        conn.close()
        return jsonify({"error": "Document not found"}), 404

    new_vectors = int(doc['vectors_count'] * 1.05) + 10
    now = datetime.now(timezone.utc).isoformat()
    conn.close()
    persisted_chunks = persist_document_chunks(doc_id, doc['content'] or '')
    embed_document_chunks(doc_id)

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        'UPDATE documents SET vectors_count = ?, chunks_count = ?, created_at = ? WHERE id = ?',
        (new_vectors, len(persisted_chunks), now, doc_id),
    )
    log_audit(conn, user['id'], user['name'], 'DOCUMENT_REINDEX', f"Re-indexed {doc['name']} ({new_vectors} vectors)")
    conn.commit()
    conn.close()

    return jsonify({"status": "success", "vectors_count": new_vectors, "chunks_count": len(persisted_chunks)})


@documents_rag_bp.route('/api/documents/search', methods=['GET', 'POST'])
def search_documents():
    """Execute hybrid BM25 + vector semantic search across indexed documents."""
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        query = str(data.get('query', data.get('q', ''))).strip()
        top_k = int(data.get('top_k', 5))
        doc_type = data.get('type')
        alpha = float(data.get('alpha', 0.6))
    else:
        query = request.args.get('q', '').strip()
        top_k = int(request.args.get('top_k', 5))
        doc_type = request.args.get('type')
        alpha = float(request.args.get('alpha', 0.6))

    if not query:
        return jsonify({"error": "Search query 'q' is required"}), 400

    cache_key = f"{query.lower()}|{top_k}|{(doc_type or 'all').lower()}|{round(alpha, 2)}"
    cached = rag_query_cache.get(cache_key)
    if cached is not None:
        return jsonify({
            "query": query,
            "count": len(cached),
            "cached": True,
            "results": cached,
        })

    results = hybrid_search(query=query, top_k=top_k, doc_type=doc_type, alpha=alpha)
    rag_query_cache.set(cache_key, results)
    return jsonify({
        "query": query,
        "count": len(results),
        "cached": False,
        "results": results,
    })


@documents_rag_bp.get('/api/cache/stats')
def cache_stats_endpoint():
    """Return RAG query cache utilization and hit-rate metrics."""
    return jsonify(rag_query_cache.stats())


@documents_rag_bp.post('/api/cache/clear')
def cache_clear_endpoint():
    """Clear all cached RAG search responses."""
    cleared = rag_query_cache.invalidate_all()
    return jsonify({"status": "success", "cleared_entries": cleared})


@documents_rag_bp.post('/api/embeddings')
def create_embeddings():
    """Generate dense vector embeddings for one or more input texts."""
    data = request.get_json(silent=True) or {}
    raw_input = data.get('input', '')
    dims = int(data.get('dims', 128))
    if dims < 16 or dims > 1536:
        return jsonify({"error": "dims must be between 16 and 1536"}), 422
    texts = raw_input if isinstance(raw_input, list) else [str(raw_input)]
    vectors = [{"index": idx, "embedding": embed_text(str(t), dims=dims)} for idx, t in enumerate(texts)]
    return jsonify({"model": "nexa-embed-v1", "dims": dims, "data": vectors})


@documents_rag_bp.get('/api/documents/export')
def export_documents_endpoint():
    """Export indexed knowledge base catalog in JSON or CSV format."""
    fmt = request.args.get('format', 'json')
    doc_type = request.args.get('type')
    try:
        payload, mimetype, filename = export_documents(fmt=fmt, doc_type=doc_type)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422
    return Response(
        payload,
        mimetype=mimetype,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@documents_rag_bp.get('/api/documents/<doc_id>')
def get_document_by_id(doc_id):
    doc = get_document_detail(doc_id)
    if not doc:
        return jsonify({"error": "Document not found"}), 404
    return jsonify(doc)


@documents_rag_bp.get('/api/documents/<doc_id>/chunks')
def list_document_chunks(doc_id):
    include_vectors = request.args.get('include_vectors', 'false').lower() in ('1', 'true', 'yes')
    chunks = get_document_chunks(doc_id, include_vectors=include_vectors)
    if chunks is None:
        return jsonify({"error": "Document not found"}), 404
    return jsonify({"document_id": doc_id, "count": len(chunks), "chunks": chunks})


@documents_rag_bp.get('/api/documents/<doc_id>/summary')
def document_summary(doc_id):
    max_sentences = int(request.args.get('sentences', 3))
    summary = summarize_document(doc_id, max_sentences=max(1, min(10, max_sentences)))
    if not summary:
        return jsonify({"error": "Document not found"}), 404
    return jsonify(summary)


@documents_rag_bp.put('/api/documents/<doc_id>/tags')
def set_document_tags(doc_id):
    data = request.get_json(silent=True) or {}
    tags = data.get('tags', [])
    updated = update_document_tags(doc_id, tags)
    if updated is None:
        return jsonify({"error": "Document not found"}), 404
    return jsonify({"status": "success", "document_id": doc_id, "tags": updated})


@documents_rag_bp.patch('/api/documents/<doc_id>')
def patch_document(doc_id):
    data = request.get_json(silent=True) or {}
    updated = update_document_revision(
        doc_id,
        name=data.get('name'),
        content=data.get('content'),
        tags=data.get('tags'),
    )
    if not updated:
        return jsonify({"error": "Document not found"}), 404
    rag_query_cache.invalidate_all()
    return jsonify({"status": "success", **updated})


@documents_rag_bp.delete('/api/documents/<doc_id>')
def delete_document(doc_id):
    user = get_current_user() or {'id': 'u_km', 'name': 'Knowledge Specialist', 'role': 'knowledge_manager'}
    enforce_permission(user, 'documents:delete')
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT name FROM documents WHERE id = ?', (doc_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return jsonify({"error": "Document not found"}), 404

    name = row['name']
    cur.execute('DELETE FROM documents WHERE id = ?', (doc_id,))
    log_audit(conn, user['id'], user['name'], 'DOCUMENT_DELETE', f"Deleted document {name}")
    conn.commit()
    conn.close()
    rag_query_cache.invalidate_all()
    return jsonify({"status": "success", "deleted": doc_id})
