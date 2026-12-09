from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from . import ingest, llm, store, tasks

app = FastAPI(title="LocalRag")
NDJSON = "application/x-ndjson"

class Question(BaseModel):
    question: str

class DocRequest(BaseModel):
    file: str
    count: int = 5

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/documents")
def list_documents():
    return store.files()

@app.post("/documents")
def add_document(file: UploadFile):
    chunks = ingest.load_pdf(file.file.read())
    if not chunks:
        raise HTTPException(422, "No text found. A scanned PDF needs OCR first.")
    store.replace(file.filename, chunks, llm.embed([t for _, t in chunks]))
    tasks.cache.pop(file.filename, None)
    return {"file": file.filename, "chunks": len(chunks)}

@app.post("/chat")
def chat(q: Question):
    found = store.search(q.question, llm.embed([q.question])[0])
    return StreamingResponse(llm.generate(q.question, llm.rerank(q.question, found)),
                             media_type=NDJSON)

@app.post("/summarize")
def summarize(r: DocRequest):
    return StreamingResponse(tasks.run("summary", r.file), media_type=NDJSON)

@app.post("/critical-questions")
def critical_questions(r: DocRequest):
    return StreamingResponse(tasks.run("questions", r.file, r.count), media_type=NDJSON)

@app.get("/debug")
def debug(q: str):
    found = store.search(q, llm.embed([q])[0])
    sc = llm.rerank_scores(q, found)
    return [{"page": c["page"], "fused_rank": i + 1, "rerank": round(sc[i], 2)}
            for i, c in enumerate(found)]
