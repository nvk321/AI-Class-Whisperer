import os
import json
import pickle
from typing import List


BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)
VSTORE_IDX = os.path.join(DATA_DIR, "vectorstore.faiss")
VSTORE_META = os.path.join(DATA_DIR, "vectorstore_meta.pkl")

_embed_model = None
_gen_pipeline = None


def get_embed_model():
    global _embed_model
    if _embed_model is None:
        # lazy import to avoid heavy imports at module import time
        from sentence_transformers import SentenceTransformer
        _embed_model = SentenceTransformer("all-MiniLM-L6-v2")
    return _embed_model


def get_generator():
    global _gen_pipeline
    if _gen_pipeline is None:
        try:
            from transformers import pipeline
            _gen_pipeline = pipeline("text2text-generation", model="google/flan-t5-small", device=-1)
        except Exception:
            _gen_pipeline = None
    return _gen_pipeline


class LocalVectorStore:
    def __init__(self):
        self.index = None
        self.meta = []
        self.dim = 384
        self._load()

    def _load(self):
        if os.path.exists(VSTORE_IDX) and os.path.exists(VSTORE_META):
            try:
                import faiss
                self.index = faiss.read_index(VSTORE_IDX)
                with open(VSTORE_META, "rb") as f:
                    self.meta = pickle.load(f)
            except Exception:
                self.index = None
                self.meta = []

    def _save(self):
        if self.index is not None:
            import faiss
            faiss.write_index(self.index, VSTORE_IDX)
            with open(VSTORE_META, "wb") as f:
                pickle.dump(self.meta, f)

    def add(self, doc_id: int, text: str):
        model = get_embed_model()
        chunks = [text[i:i+500] for i in range(0, len(text), 500)]
        embs = model.encode(chunks, convert_to_numpy=True)
        if self.index is None:
            self.dim = embs.shape[1]
            import faiss
            self.index = faiss.IndexFlatL2(self.dim)
        # ensure float32
        self.index.add(embs.astype('float32'))
        for c in chunks:
            self.meta.append({"note_id": doc_id, "text": c})
        self._save()

    def query(self, q: str, topk: int = 3):
        model = get_embed_model()
        qv = model.encode([q], convert_to_numpy=True).astype('float32')
        if self.index is None or self.index.ntotal == 0:
            return []
        D, I = self.index.search(qv, topk)
        results = []
        for idx in I[0]:
            if idx < len(self.meta):
                results.append(self.meta[idx])
        return results


_VSTORE = LocalVectorStore()


def add_document(note_id: int, text: str):
    if not text or not text.strip():
        return
    _VSTORE.add(note_id, text)


def reindex_all():
    # For demo, rebuild from scratch: scan DB
    try:
        from modules import db as dbmod
        notes = dbmod.list_notes()
        # reset index
        if os.path.exists(VSTORE_IDX):
            os.remove(VSTORE_IDX)
        if os.path.exists(VSTORE_META):
            os.remove(VSTORE_META)
        global _VSTORE
        _VSTORE = LocalVectorStore()
        for n in notes:
            nid = n.get("id")
            note = dbmod.get_note(nid)
            add_document(nid, note.get("extracted_text") or "")
    except Exception as e:
        print("Reindex error:", e)


def ask(question: str, topk: int = 3):
    hits = _VSTORE.query(question, topk=topk)
    context = "\n\n".join([h.get("text") for h in hits])
    gen = get_generator()
    if gen:
        prompt = f"You are a helpful tutor. Use the following context to answer the question and cite note ids:\n\nCONTEXT:\n{context}\n\nQUESTION: {question}\n\nAnswer concisely and list note ids used."
        out = gen(prompt, max_length=256, do_sample=False)
        answer = out[0]["generated_text"]
    else:
        # fallback: return retrieved context
        answer = "\n\n".join([f"[note {h.get('note_id')}] {h.get('text')[:200]}" for h in hits])
    return {"answer": answer, "sources": [h.get("note_id") for h in hits]}

