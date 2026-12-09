import json, httpx
from .config import *

SYSTEM = ("ตอบจากข้อมูลอ้างอิงที่ให้เท่านั้น ระบุอ้างอิงเป็น [1], [2] "
          'ถ้าข้อมูลไม่พอ ให้ตอบว่า "ไม่พบข้อมูลในเอกสาร"')

def post(url, body):
    r = httpx.post(url, json=body, timeout=300)
    r.raise_for_status()
    return r.json()

def embed(texts):
    out = []
    for i in range(0, len(texts), 16):
        out += [d["embedding"] for d in post(EMBED_URL, {"input": texts[i:i+16]})["data"]]
    return out

def rerank(question, chunks):
    if not chunks:
        return []
    res = post(RERANK_URL, {"query": question, "documents": [c["text"] for c in chunks]})
    best = sorted(res["results"], key=lambda x: x["relevance_score"], reverse=True)
    return [chunks[x["index"]] for x in best[:TOP_K] if x["relevance_score"] >= MIN_SCORE]

def line(**data):
    return json.dumps(data, ensure_ascii=False) + "\n"

def generate(question, chunks):
    if not chunks:
        yield line(token="ไม่พบข้อมูลในเอกสาร")
        return
    context = "\n\n".join(f"[{i}] ({c['file']} หน้า {c['page']})\n{c['text']}"
                          for i, c in enumerate(chunks, 1))
    body = {"temperature": 0.1, "stream": True, "messages": [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"ข้อมูลอ้างอิง:\n{context}\n\nคำถาม: {question}"}]}
    with httpx.stream("POST", CHAT_URL, json=body, timeout=None) as r:
        r.raise_for_status()
        for raw in r.iter_lines():
            if raw.startswith("data: ") and raw != "data: [DONE]":
                choices = json.loads(raw[6:]).get("choices")
                token = choices[0]["delta"].get("content") if choices else None
                if token:
                    yield line(token=token)
    refs = "\n".join(f"[{i}] {c['file']} หน้า {c['page']}" for i, c in enumerate(chunks, 1))
    yield line(token="\n\n" + refs)

def rerank_scores(question, chunks):
    res = post(RERANK_URL, {"query": question, "documents": [c["text"] for c in chunks]})
    return {x["index"]: x["relevance_score"] for x in res["results"]}