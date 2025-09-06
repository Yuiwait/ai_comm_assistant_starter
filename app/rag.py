import os, glob, re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

def _read_kb(dir_path):
    docs = []
    paths = sorted(glob.glob(os.path.join(dir_path, "*.md")))
    for p in paths:
        with open(p, "r", encoding="utf-8") as f:
            docs.append((os.path.basename(p), f.read()))
    return docs

def chunk_text(text, chunk_size=700):
    chunks = []
    for i in range(0, len(text), chunk_size):
        chunks.append(text[i:i+chunk_size])
    return chunks

def build_index(kb_dir, chunk_size=700):
    docs = _read_kb(kb_dir)
    chunks, meta = [], []
    for fname, content in docs:
        for ch in chunk_text(content, chunk_size=chunk_size):
            chunks.append(ch)
            meta.append({"source": fname, "text": ch})
    if not chunks:
        return None, None, None
    vec = TfidfVectorizer(stop_words="english")
    X = vec.fit_transform(chunks)
    return vec, X, meta

def retrieve(vec, X, meta, query, top_k=3):
    if not vec or X is None:
        return []
    q = vec.transform([query])
    sims = cosine_similarity(q, X)[0]
    idxs = sims.argsort()[::-1][:top_k]
    results = []
    for i in idxs:
        results.append({"score": float(sims[i]), **meta[i]})
    return results
