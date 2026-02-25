# simple in-memory session store

_memory_store = {}


def add_memory(session_id: str, query: str, answer: str):
    if not session_id:
        return

    _memory_store.setdefault(session_id, []).append({
        "query": query,
        "answer": answer
    })


def get_memory(session_id: str):
    if not session_id:
        return []

    return _memory_store.get(session_id, [])