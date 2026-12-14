"""AI chat sessions, inference router, model registry, and message feedback routes."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from flask import Blueprint, Response, jsonify, request

from core_helpers import get_current_user, log_audit
from db import get_db
from services.chat_manager import export_chat_transcript, search_chat_messages, update_chat_metadata
from services.feedback_service import get_feedback_summary, submit_message_feedback
from services.guardrail_engine import evaluate_guardrails
from services.inference_router import run_completion
from services.model_registry import estimate_inference_cost, get_model, list_models
from services.quota_service import check_token_quota
from services.rag_chat import build_rag_grounded_reply

chats_inference_bp = Blueprint("chats_inference_bp", __name__)


@chats_inference_bp.post('/api/inference/complete')
def inference_complete_endpoint():
    """Execute a structured chat/RAG completion with model validation and token metering."""
    check_token_quota()
    data = request.get_json(silent=True) or {}
    result = run_completion(
        prompt=str(data.get('prompt', data.get('query', ''))),
        model_name=str(data.get('model', 'Nexa Reasoner Pro')),
        use_rag=bool(data.get('use_rag', True)),
        max_tokens=int(data.get('max_tokens', 1024)),
        temperature=float(data.get('temperature', 0.3)),
    )
    return jsonify(result)


@chats_inference_bp.get('/api/models')
def list_models_endpoint():
    """List registered AI models with optional capability filter."""
    cap = request.args.get('capability')
    models = list_models(capability=cap)
    return jsonify({"count": len(models), "models": models})


@chats_inference_bp.get('/api/models/<model_id>')
def get_model_endpoint(model_id):
    model = get_model(model_id)
    if not model:
        return jsonify({"error": "Model not found"}), 404
    return jsonify(model)


@chats_inference_bp.post('/api/models/estimate-cost')
def estimate_model_cost_endpoint():
    data = request.get_json(silent=True) or {}
    model_id = str(data.get('model', 'Nexa Reasoner Pro'))
    in_tok = int(data.get('input_tokens', 0))
    out_tok = int(data.get('output_tokens', 0))
    return jsonify(estimate_inference_cost(model_id, in_tok, out_tok))


@chats_inference_bp.get('/api/chats')
def list_chats():
    user = get_current_user() or {'id': 'u_admin'}
    conn = get_db()
    cur = conn.cursor()
    cur.execute('SELECT * FROM chats WHERE user_id = ? ORDER BY COALESCE(pinned, 0) DESC, updated_at DESC', (user['id'],))
    chats = []
    for r in cur.fetchall():
        chat_dict = dict(r)
        chat_dict['pinned'] = bool(chat_dict.get('pinned'))
        cur.execute('SELECT * FROM messages WHERE chat_id = ? ORDER BY created_at ASC', (chat_dict['id'],))
        chat_dict['messages'] = [dict(m) for m in cur.fetchall()]
        chats.append(chat_dict)
    conn.close()
    return jsonify(chats)


@chats_inference_bp.get('/api/chats/search')
def search_chats_endpoint():
    user = get_current_user() or {'id': 'u_admin'}
    q = request.args.get('q', '').strip()
    if not q:
        return jsonify({"error": "Search query 'q' is required"}), 400
    hits = search_chat_messages(user['id'], q)
    return jsonify({"query": q, "count": len(hits), "results": hits})


@chats_inference_bp.patch('/api/chats/<chat_id>')
def patch_chat_endpoint(chat_id):
    data = request.get_json(silent=True) or {}
    updated = update_chat_metadata(
        chat_id,
        title=data.get('title'),
        pinned=data.get('pinned'),
        model=data.get('model'),
    )
    if not updated:
        return jsonify({"error": "Chat not found"}), 404
    return jsonify({"status": "success", "chat": updated})


@chats_inference_bp.get('/api/chats/<chat_id>/export')
def export_chat_endpoint(chat_id):
    fmt = request.args.get('format', 'markdown')
    try:
        exported = export_chat_transcript(chat_id, fmt=fmt)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422
    if not exported:
        return jsonify({"error": "Chat not found"}), 404
    payload, mimetype, filename = exported
    return Response(
        payload,
        mimetype=mimetype,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@chats_inference_bp.post('/api/chats')
def create_chat():
    user = get_current_user() or {'id': 'u_admin'}
    data = request.get_json(silent=True) or {}
    title = data.get('title', '').strip() or f"AI Session #{uuid.uuid4().hex[:4]}"
    model = data.get('model', 'Nexa Reasoner Pro')

    chat_id = f"chat_{uuid.uuid4().hex[:8]}"
    now = datetime.now(timezone.utc).isoformat()

    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        '''
        INSERT INTO chats (id, workspace_id, user_id, title, model, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ''',
        (chat_id, 'ws_enterprise_1', user['id'], title, model, now, now),
    )

    msg_id = f"m_{uuid.uuid4().hex[:8]}"
    welcome_text = "Hello! I am your NexaAI Enterprise Assistant. How can I assist with your documents, workflows, or analytical queries today?"
    cur.execute(
        '''
        INSERT INTO messages (id, chat_id, sender, text, created_at)
        VALUES (?, ?, 'ai', ?, ?)
        ''',
        (msg_id, chat_id, welcome_text, now),
    )

    conn.commit()
    conn.close()

    return jsonify({"status": "success", "id": chat_id, "title": title, "model": model}), 201


@chats_inference_bp.post('/api/chats/<chat_id>/messages')
def send_chat_message(chat_id):
    user = get_current_user() or {'id': 'u_admin'}
    data = request.get_json(silent=True) or {}
    user_text = data.get('text', '').strip()
    model = data.get('model', 'Nexa Reasoner Pro')

    if not user_text:
        return jsonify({"error": "Message text is required"}), 400

    guardrail = evaluate_guardrails(user_text)
    if not guardrail["allowed"]:
        conn = get_db()
        log_audit(conn, user['id'], user.get('name', 'User'), 'GUARDRAIL_BLOCK', f"Blocked unsafe prompt in {chat_id}")
        conn.commit()
        conn.close()
        return jsonify({
            "error": "Prompt blocked by NexaAI security guardrails",
            "code": "guardrail_blocked",
            "guardrail": guardrail,
        }), 400

    now = datetime.now(timezone.utc).isoformat()
    rag_result = build_rag_grounded_reply(user_text, model)
    ai_text = rag_result["reply"]

    conn = get_db()
    cur = conn.cursor()

    user_msg_id = f"m_{uuid.uuid4().hex[:8]}"
    cur.execute(
        '''
        INSERT INTO messages (id, chat_id, sender, text, created_at)
        VALUES (?, ?, 'user', ?, ?)
        ''',
        (user_msg_id, chat_id, user_text, now),
    )

    ai_msg_id = f"m_{uuid.uuid4().hex[:8]}"
    cur.execute(
        '''
        INSERT INTO messages (id, chat_id, sender, text, created_at)
        VALUES (?, ?, 'ai', ?, ?)
        ''',
        (ai_msg_id, chat_id, ai_text, now),
    )

    cur.execute('UPDATE chats SET updated_at = ? WHERE id = ?', (now, chat_id))
    tokens_consumed = int((len(user_text) + len(ai_text)) * 1.3)
    cur.execute('UPDATE workspaces SET tokens_used = tokens_used + ?, requests_count = requests_count + 1 WHERE id = "ws_enterprise_1"', (tokens_consumed,))

    conn.commit()
    conn.close()

    return jsonify({
        "user_message": {"id": user_msg_id, "sender": "user", "text": user_text, "created_at": now},
        "ai_message": {"id": ai_msg_id, "sender": "ai", "text": ai_text, "created_at": now},
        "citations": rag_result["citations"],
        "grounded": rag_result["grounded"],
    })


@chats_inference_bp.post('/api/messages/<message_id>/feedback')
def submit_feedback_endpoint(message_id):
    user = get_current_user() or {'id': 'u_admin'}
    data = request.get_json(silent=True) or {}
    try:
        fb = submit_message_feedback(
            message_id=message_id,
            user_id=user['id'],
            rating=data.get('rating', ''),
            comment=data.get('comment', ''),
        )
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 422
    if not fb:
        return jsonify({"error": "Message not found"}), 404
    return jsonify({"status": "success", "feedback": fb}), 201


@chats_inference_bp.get('/api/feedback/summary')
def feedback_summary_endpoint():
    return jsonify(get_feedback_summary())


@chats_inference_bp.delete('/api/chats/<chat_id>')
def delete_chat(chat_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('DELETE FROM messages WHERE chat_id = ?', (chat_id,))
    cur.execute('DELETE FROM chats WHERE id = ?', (chat_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "success", "deleted": chat_id})
