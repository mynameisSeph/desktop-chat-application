# LocalRag

ต้องมี: Windows, Python 3.11+, .NET 10 SDK

1. วาง `llama-server.exe` และ DLL จาก llama.cpp releases ใน `runtime/llama.cpp/`
2. วางโมเดล GGUF ใน `models/` โดยตั้งชื่อ `chat.gguf`, `bge-m3.gguf`, `reranker.gguf`
3. เปิด PowerShell: `powershell -ExecutionPolicy Bypass -File scripts\start-dev.ps1`
4. เปิดอีกหน้าต่าง: `dotnet run --project desktop/LocalRag.App`
5. กด "เพิ่ม PDF" แล้วพิมพ์คำถาม

ทดสอบ API ได้ที่ http://127.0.0.1:8000/docs
