"""Nguồn model cố định; chỉ CLI tải mạng, inference chỉ đọc file local."""

import hashlib
import json
import shutil
import ssl
import urllib.request
import uuid

import certifi

TEXT_REPO = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
TEXT_REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
CLIP_REPO = "timm/vit_base_patch32_clip_224.openai"
CLIP_REVISION = "a6f597a30f7b82c51704746581f9a4e41421e878"
TEXT_SHA = "eaa086f0ffee582aeb45b36e34cdd1fe2d6de2bef61f8a559a1bbc9bd955917b"
CLIP_SHA = "e6d1bd7789aa45192b3bf90570a789b478bae1b74ebcce7eddd908e83a2b7c31"
RECIPES = {
    "text": {
        "repo": TEXT_REPO,
        "revision": TEXT_REVISION,
        "weight": "model.safetensors",
        "sha256": TEXT_SHA,
        "dimension": 384,
        "fingerprint": "minilm-chunk2-" + TEXT_REVISION,
        "files": [
            "model.safetensors",
            "config.json",
            "config_sentence_transformers.json",
            "modules.json",
            "sentence_bert_config.json",
            "special_tokens_map.json",
            "tokenizer.json",
            "tokenizer_config.json",
            "1_Pooling/config.json",
        ],
    },
    "image": {
        "repo": CLIP_REPO,
        "revision": CLIP_REVISION,
        "weight": "open_clip_model.safetensors",
        "sha256": CLIP_SHA,
        "dimension": 512,
        "fingerprint": "clip-b32-quickgelu-v1-" + CLIP_REVISION,
        "files": ["open_clip_model.safetensors", "open_clip_config.json"],
    },
}


def digest_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_bundle(directory, kind, full=False):
    recipe = RECIPES[kind]
    try:
        manifest = json.loads((directory / kind / "manifest.json").read_text())
        if manifest["revision"] != recipe["revision"]:
            return False
        for name in recipe["files"]:
            path = directory / kind / name
            expected = manifest["files"][name]
            if not path.is_file() or path.stat().st_size != expected["size"]:
                return False
            if full and digest_file(path) != expected["sha256"]:
                return False
        return manifest["files"][recipe["weight"]]["sha256"] == recipe["sha256"]
    except (OSError, KeyError, ValueError, TypeError):
        return False


def prepare_bundle(directory, kind):
    if verify_bundle(directory, kind, full=True):
        print(kind, "đã có model hợp lệ.", flush=True)
        return
    recipe = RECIPES[kind]
    directory.mkdir(parents=True, exist_ok=True)
    temporary = directory / (".prepare-" + uuid.uuid4().hex)
    temporary.mkdir()
    manifest = {"revision": recipe["revision"], "files": {}}
    context = ssl.create_default_context(cafile=certifi.where())
    try:
        for name in recipe["files"]:
            print("Đang tải", kind, name, flush=True)
            target = temporary / name
            target.parent.mkdir(parents=True, exist_ok=True)
            url = f"https://huggingface.co/{recipe['repo']}/resolve/{recipe['revision']}/{name}"
            request = urllib.request.Request(url, headers={"User-Agent": "AI-Engineer/1.0"})
            with urllib.request.urlopen(request, context=context, timeout=30) as response:
                with target.open("wb") as output:
                    size = 0
                    while True:
                        chunk = response.read(1024 * 1024)
                        if not chunk:
                            break
                        size += len(chunk)
                        if size > 650 * 1024 * 1024:
                            raise ValueError("File model vượt giới hạn.")
                        output.write(chunk)
            digest = digest_file(target)
            if name == recipe["weight"] and digest != recipe["sha256"]:
                raise ValueError("SHA-256 của trọng số không khớp.")
            manifest["files"][name] = {"size": size, "sha256": digest}
        (temporary / "manifest.json").write_text(json.dumps(manifest, indent=2))
        destination = directory / kind
        if destination.exists():
            raise ValueError("Model cũ không hợp lệ; dừng server, đổi tên thư mục rồi chạy lại.")
        temporary.rename(destination)
        print("Đã chuẩn bị model", kind, flush=True)
    finally:
        if temporary.exists():
            shutil.rmtree(temporary)
