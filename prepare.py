import hashlib
import json
from pathlib import Path
import secrets
import urllib.request

root = Path(__file__).resolve().parent
env = root / ".env"
if not env.exists() or not any(x.startswith("POSTGRES_PASSWORD=") for x in env.read_text(encoding="utf-8-sig").splitlines()):
    with env.open("a", encoding="utf-8") as file:
        file.write("\nPOSTGRES_PASSWORD=" + secrets.token_hex(24) + "\n")

users = root / "demo.json"
if not users.exists():
    roles = ["admin", "startup", "expert"] + [f"expert{i}" for i in range(2, 13)]
    with users.open("x", encoding="utf-8") as file:
        json.dump({role+"@example.org":secrets.token_hex(12) for role in roles},file,indent=2)

url = "https://huggingface.co/Xenova/paraphrase-multilingual-MiniLM-L12-v2/resolve/main/"
model = root / "model"
model.mkdir(exist_ok=True)
for source, name, checksum in [
    ("onnx/model_quantized.onnx", "model.onnx", "66fc00f5f29afcaff34092e1bdd20008ca3918265a82fb9695a551e510cc4ebc"),
    ("tokenizer.json", "tokenizer.json", "b60b6b43406a48bf3638526314f3d232d97058bc93472ff2de930d43686fa441"),
]:
    path = model / name
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == checksum:
        continue
    print("Downloading", source)
    temp = path.with_suffix(".part")
    urllib.request.urlretrieve(url + source, temp)
    if hashlib.sha256(temp.read_bytes()).hexdigest() != checksum:
        raise RuntimeError(f"Checksum mismatch: {source}")
    temp.replace(path)
print("Ready. Run docker compose up -d --build")
