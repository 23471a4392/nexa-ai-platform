# NexaAI RAG & Document Intelligence Pipeline

## Architecture Overview

NexaAI's Retrieval-Augmented Generation (RAG) subsystem is implemented locally inside SQLite (`document_chunks` + `documents`) with deterministic indexing, optional PII redaction, hybrid lexical + semantic ranking, and LRU+TTL query caching.

```
Upload / Create ──▶ Format Parser ──▶ Optional PII Redaction ──▶ Token Chunker
                                                                      │
Query ──▶ Guardrails ──▶ LRU/TTL Cache ──▶ Hybrid Search (BM25 + Cosine) ◀── Hashed Embeddings (128-dim)
```

## Components & Code References

1. **Multi-Format Parser** (`backend/services/doc_parser.py`)
   - Supports `.json`, `.csv`, `.html`, `.md`, and `.txt` extraction via `parse_document_bytes()`.
   - Endpoint: `POST /api/documents/upload` (multipart file upload or raw text JSON).

2. **PII Detection & Redaction** (`backend/services/pii_redactor.py`)
   - Masks emails, phone numbers, SSNs, and API key patterns via `detect_and_redact_pii()`.
   - Enabled per document on `POST /api/documents` with `"redact_pii": true`, or standalone via `POST /api/documents/redact`.

3. **Token-Aware Overlap Chunker** (`backend/services/chunker.py`)
   - `chunk_text(text, chunk_size=120, overlap=24)` splits input preserving sentence boundaries (`SENTENCE_SPLIT_RE`) with sliding token overlap.
   - `persist_document_chunks()` stores ordered chunks in `document_chunks`.

4. **Deterministic Vector Embedder** (`backend/services/embedder.py`)
   - `embed_text(text, dims=128)` builds blake2b feature-hashed n-gram vectors normalized to unit L2 length (`DEFAULT_DIMS = 128`; `POST /api/embeddings` accepts `16 <= dims <= 1536`).
   - `embed_document_chunks()` persists JSON float arrays into `document_chunks.embedding_json`.

5. **Hybrid BM25 + Cosine Retriever** (`backend/services/retriever.py`)
   - `hybrid_search(query, top_k=5, doc_type=None, alpha=0.6)` ensures lazy backfill via `ensure_all_documents_indexed()`, scores lexical BM25 alongside cosine vector similarity, and emits structured source citations.
   - Endpoints: `GET` / `POST /api/documents/search`.

6. **Query Cache & Knowledge Graph**
   - `rag_query_cache` (`backend/services/query_cache.py`) caches query results and invalidates on document upload, creation, update, or deletion. Inspectable via `GET /api/cache/stats` and `POST /api/cache/clear`.
   - `build_knowledge_graph()` (`backend/services/knowledge_graph.py`) extracts co-occurring entities and document links at `GET /api/knowledge/graph`.
