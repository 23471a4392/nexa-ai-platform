"""Knowledge graph entity and co-occurrence relationship extractor across indexed documents."""
import re
from collections import Counter, defaultdict
from typing import Any, Dict, List, Set

from db import get_db

ENTITY_RE = re.compile(r"\b(?:[A-Z]{2,}[0-9]*|[A-Z][a-zA-Z0-9]{2,})\b")
IGNORE_ENTITIES = {"The", "This", "That", "Here", "When", "With", "From", "Into", "PDF", "TXT", "AND", "FOR"}


def extract_entities(text: str, max_entities: int = 10) -> List[str]:
    """Extract notable named entities and technical acronyms from document text."""
    counts: Counter = Counter()
    for match in ENTITY_RE.findall(text or ""):
        cleaned = match.strip()
        if cleaned in IGNORE_ENTITIES or len(cleaned) < 2:
            continue
        counts[cleaned] += 1
    return [ent for ent, _ in counts.most_common(max_entities)]


def build_knowledge_graph(limit_docs: int = 50) -> Dict[str, Any]:
    """Build a document-entity knowledge graph from indexed SQLite documents."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, name, doc_type, content FROM documents ORDER BY created_at DESC LIMIT ?", (limit_docs,))
    docs = [dict(r) for r in cur.fetchall()]
    conn.close()

    nodes: List[Dict[str, Any]] = []
    edges: List[Dict[str, Any]] = []
    entity_docs: Dict[str, Set[str]] = defaultdict(set)
    cooccurrence: Counter = Counter()

    for doc in docs:
        doc_node_id = f"doc:{doc['id']}"
        nodes.append({
            "id": doc_node_id,
            "label": doc["name"],
            "kind": "document",
            "doc_type": doc["doc_type"],
        })
        ents = extract_entities(f"{doc['name']} {doc.get('content', '')}")
        for ent in ents:
            entity_docs[ent].add(doc_node_id)
            edges.append({
                "source": doc_node_id,
                "target": f"ent:{ent}",
                "relation": "mentions",
                "weight": 1,
            })
        for i in range(len(ents)):
            for j in range(i + 1, len(ents)):
                pair = tuple(sorted((ents[i], ents[j])))
                cooccurrence[pair] += 1

    for ent, doc_refs in sorted(entity_docs.items()):
        nodes.append({
            "id": f"ent:{ent}",
            "label": ent,
            "kind": "entity",
            "doc_frequency": len(doc_refs),
        })

    for (e1, e2), weight in cooccurrence.most_common(40):
        edges.append({
            "source": f"ent:{e1}",
            "target": f"ent:{e2}",
            "relation": "cooccurs_with",
            "weight": weight,
        })

    return {
        "nodes": nodes,
        "edges": edges,
        "stats": {
            "documents": len(docs),
            "entities": len(entity_docs),
            "edges": len(edges),
        },
    }
