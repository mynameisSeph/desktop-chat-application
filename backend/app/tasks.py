"""Whole-document tasks: summary and critical questions (map-reduce over chunks)."""
import json, httpx
from . import llm, store
from .config import CHAT_URL

BATCH, JOIN_LIMIT = 3500, 6000   # characters per model call
cache = {}                        # file -> section summaries (cleared on re-upload)

MAP = ("สรุปเนื้อหาส่วนนี้ของเอกสารเป็นข้อๆ ไม่เกิน 6 ข้อ จากข้อความที่ให้เท่านั้น "
       "ระบุเลขหน้าท้ายแต่ละข้อ เช่น (หน้า 3) ใช้ข้อความธรรมดา ไม่ใช้ markdown หรือ LaTeX "
       "ตัวเลขหรือเศษส่วนที่เรียงสลับให้ข้ามไป")
SUMMARY = ("เขียนสรุปเอกสารจากสรุปรายส่วนที่ให้ เริ่มด้วยภาพรวม 2-3 ประโยค "
           "แล้วตามด้วยประเด็นสำคัญเป็นข้อๆ พร้อมเลขหน้า ใช้ข้อความธรรมดา ไม่ใช้ markdown หรือ LaTeX "
           "ห้ามเพิ่มข้อมูลที่ไม่มีในสรุปรายส่วน")
QUESTIONS = ("สร้างคำถามเชิงวิพากษ์ {n} ข้อ จากเนื้อหาที่ให้ คำถามต้องกระตุ้นให้ผู้อ่านประเมิน "
             "เช่น ความสมเหตุสมผลของข้อสมมติ ความเพียงพอของหลักฐาน ข้อจำกัด ข้อโต้แย้ง หรือผลที่ตามมา "
             "ไม่ใช่คำถามที่ตอบได้ด้วยการคัดลอกประโยค แต่ละข้อใช้รูปแบบ: คำถาม แล้วขึ้นบรรทัดใหม่ "
             "'อ้างอิง:' ตามด้วยหน้าที่เกี่ยวข้อง และ 'เหตุผลที่ควรถาม:' หนึ่งประโยค "
             "ใช้ข้อความธรรมดา ไม่ใช้ markdown หรือ LaTeX ห้ามเพิ่มข้อเท็จจริงที่ไม่มีในเนื้อหา")

def chat(system, user):
    r = llm.post(CHAT_URL, {"temperature": 0.2, "max_tokens": 700, "messages": [
        {"role": "system", "content": system}, {"role": "user", "content": user}]})
    return r["choices"][0]["message"]["content"].strip()

def stream(system, user):
    body = {"temperature": 0.3, "stream": True, "messages": [
        {"role": "system", "content": system}, {"role": "user", "content": user}]}
    with httpx.stream("POST", CHAT_URL, json=body, timeout=None) as r:
        r.raise_for_status()
        for raw in r.iter_lines():
            if raw.startswith("data: ") and raw != "data: [DONE]":
                choices = json.loads(raw[6:]).get("choices")
                token = choices[0]["delta"].get("content") if choices else None
                if token:
                    yield llm.line(token=token)

def pack(texts, limit):
    groups, cur = [], ""
    for t in texts:
        if cur and len(cur) + len(t) > limit:
            groups.append(cur)
            cur = ""
        cur += t + "\n\n"
    return groups + [cur] if cur else groups

def condense(parts):
    while len("\n\n".join(parts)) > JOIN_LIMIT and len(parts) > 1:
        groups = pack(parts, BATCH)
        if len(groups) >= len(parts):
            break
        parts = [chat(MAP, g) for g in groups]
    return parts

def run(kind, file, count=5):
    rows = store.chunks_of(file)
    if not rows:
        yield llm.line(token="ไม่พบเอกสารนี้")
        return
    parts = cache.get(file)
    if parts is None:
        batches = pack([f"[หน้า {r['page']}]\n{r['text']}" for r in rows], BATCH)
        parts = []
        for i, b in enumerate(batches, 1):
            yield llm.line(status=f"กำลังอ่านส่วนที่ {i}/{len(batches)}")
            parts.append(chat(MAP, b))
        yield llm.line(status="กำลังรวมสรุป")
        cache[file] = parts = condense(parts)
    yield llm.line(status="กำลังเขียนคำตอบ")
    system = SUMMARY if kind == "summary" else QUESTIONS.format(n=count)
    yield from stream(system, "\n\n".join(parts))
