$root = Split-Path $PSScriptRoot
$llama = "$root\runtime\llama.cpp\llama-server.exe"
function Start-Llama($model, $port, $extra) {
  Start-Process $llama "-m `"$root\models\$model`" --port $port $extra"
}
Start-Llama "chat.gguf" 8081 "-c 8192 -np 1 --reasoning off"
Start-Llama "bge-m3.gguf" 8082 "--embedding --pooling cls -ub 8192 --device none"
Start-Llama "reranker.gguf" 8083 "--reranking -ub 8192 --device none"
Set-Location "$root\backend"
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000