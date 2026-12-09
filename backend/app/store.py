import sqlite3
from contextlib import contextmanager
import numpy as np
from rank_bm25 import BM25Okapi
from pythainlp.tokenize import word_tokenize
from .config import DB, CANDIDATES

@contextmanager
def db():
    DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("CREATE TABLE IF NOT EXISTS chunks"
                "(id INTEGER PRIMARY KEY, file TEXT, page INT, text TEXT, vec BLOB)")
    try:
        with con:
            yield con
    finally:
        con.close()

def replace(file, chunks, vectors):
    with db() as con:
        con.execute("DELETE FROM chunks WHERE file=?", (file,))
        con.executemany("INSERT INTO chunks(file,page,text,vec) VALUES(?,?,?,?)",
            [(file, p, t, np.asarray(v, np.float32).tobytes())
             for (p, t), v in zip(chunks, vectors)])

def files():
    with db() as con:
        return [r[0] for r in con.execute("SELECT DISTINCT file FROM chunks ORDER BY file")]

def chunks_of(file):
    with db() as con:
        return [dict(r) for r in con.execute(
            "SELECT page, text FROM chunks WHERE file=? ORDER BY id", (file,))]

def tokens(text):
    return [w.lower() for w in word_tokenize(text, keep_whitespace=False)]

def search(question, qvec):
    """Hybrid search (vector + BM25) merged with Reciprocal Rank Fusion."""
    with db() as con:
        rows = [dict(r) for r in con.execute("SELECT * FROM chunks")]
    if not rows:
        return []
    m = np.stack([np.frombuffer(r["vec"], np.float32) for r in rows])
    q = np.asarray(qvec, np.float32)
    dense = m @ q / (np.linalg.norm(m, axis=1) * np.linalg.norm(q) + 1e-9)
    sparse = BM25Okapi([tokens(r["text"]) for r in rows]).get_scores(tokens(question))
    fused = {}
    for scores in (dense, sparse):
        for rank, i in enumerate(np.argsort(scores)[::-1][:CANDIDATES]):
            fused[int(i)] = fused.get(int(i), 0) + 1 / (60 + rank)
    return [rows[i] for i in sorted(fused, key=fused.get, reverse=True)[:CANDIDATES]]
