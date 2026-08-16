#!/usr/bin/env python3
"""Generate a blog image with Gemini and host it on S3.

Loads GOOGLE_API_KEY from <cursor-dir>/skills/blog/.env (never print it).
Uploads via AWS CLI. Prints JSON with local path and public HTTPS URL.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

def resolve_skill_dir() -> Path:
    here = Path(__file__).resolve()
    if here.parent.name == "scripts" and here.parent.parent.name == "blog":
        return here.parent.parent
    if here.parent.name == "scripts":
        candidate = here.parent.parent / "skills" / "blog"
        if candidate.is_dir():
            return candidate
    cwd = Path.cwd() / ".cursor" / "skills" / "blog"
    if cwd.is_dir():
        return cwd
    return Path.home() / ".cursor" / "skills" / "blog"


SKILL_DIR = resolve_skill_dir()
ENV_PATH = SKILL_DIR / ".env"
GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"
MODELS = (
    "gemini-3.1-flash-image",
    "gemini-2.5-flash-image",
    "gemini-2.5-flash-image-preview",
)
DEFAULT_REGION = "us-east-1"
DEFAULT_PREFIX = "blog"
SLUG_RE = re.compile(r"[^a-z0-9-]+")


def load_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, raw = line.split("=", 1)
        values[key.strip()] = raw.strip().strip('"').strip("'")
    return values


def api_key() -> str:
    env = load_env(ENV_PATH)
    key = (
        os.environ.get("GOOGLE_AI_API_KEY")
        or os.environ.get("GOOGLE_API_KEY")
        or env.get("GOOGLE_AI_API_KEY")
        or env.get("GOOGLE_API_KEY")
        or ""
    )
    if not key:
        raise SystemExit(f"GOOGLE_API_KEY missing. Expected {ENV_PATH}")
    return key


def s3_config() -> tuple[str, str, str]:
    env = load_env(ENV_PATH)
    bucket = os.environ.get("BLOG_S3_BUCKET") or env.get("BLOG_S3_BUCKET") or ""
    region = os.environ.get("BLOG_S3_REGION") or env.get("BLOG_S3_REGION") or DEFAULT_REGION
    prefix = os.environ.get("BLOG_S3_PREFIX") or env.get("BLOG_S3_PREFIX") or DEFAULT_PREFIX
    if not bucket:
        raise SystemExit(f"BLOG_S3_BUCKET missing. Set it in {ENV_PATH}")
    return bucket, region, prefix.strip("/")


def slugify(text: str) -> str:
    slug = SLUG_RE.sub("-", text.lower().strip())
    slug = re.sub(r"-{2,}", "-", slug).strip("-")
    return slug[:80] or "untitled"


def build_prompt(topic: str, kind: str, extra: str) -> str:
    role = {
        "hero": "editorial 16:9 blog hero / Open Graph card, 1200x630 feel",
        "inline": "16:9 inline illustration for a blog section",
        "og": "16:9 social share card with clear focal subject",
    }.get(kind, "editorial 16:9 blog image")
    parts = [
        f"Generate a photorealistic {role}.",
        f"Topic: {topic}.",
        "No text, letters, logos, watermarks, or UI chrome.",
        "Natural lighting, sharp subject, uncluttered composition, high-end magazine quality.",
    ]
    if extra:
        parts.append(extra.strip())
    return " ".join(parts)


def extract_image(payload: dict) -> tuple[bytes, str] | None:
    for candidate in payload.get("candidates") or []:
        content = candidate.get("content") or {}
        for part in content.get("parts") or []:
            inline = part.get("inlineData") or part.get("inline_data")
            if not inline:
                continue
            data = inline.get("data")
            mime = inline.get("mimeType") or inline.get("mime_type") or "image/png"
            if not data:
                continue
            raw = base64.b64decode(data)
            if raw.startswith(b"\x89PNG") or raw.startswith(b"\xff\xd8\xff") or (
                len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP"
            ):
                return raw, mime
    return None


def generate_gemini(prompt: str, key: str) -> tuple[bytes, str, str]:
    last_error = "no model succeeded"
    for model in MODELS:
        body = json.dumps(
            {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "responseModalities": ["TEXT", "IMAGE"],
                    "imageConfig": {"aspectRatio": "16:9"},
                },
            }
        ).encode("utf-8")
        url = f"{GEMINI_BASE}/models/{model}:generateContent?key={urllib.parse.quote(key)}"
        req = urllib.request.Request(
            url,
            data=body,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=90) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:400]
            last_error = f"{model} HTTP {exc.code}: {detail}"
            print(f"[gemini] {last_error}", file=sys.stderr)
            continue
        except Exception as exc:
            last_error = f"{model}: {exc}"
            print(f"[gemini] {last_error}", file=sys.stderr)
            continue
        if payload.get("error"):
            last_error = f"{model}: {payload['error']}"
            print(f"[gemini] {last_error}", file=sys.stderr)
            continue
        extracted = extract_image(payload)
        if extracted:
            return extracted[0], extracted[1], model
        last_error = f"{model}: no image part in response"
        print(f"[gemini] {last_error}", file=sys.stderr)
    raise SystemExit(f"Gemini image generation failed: {last_error}")


def ext_for(data: bytes, mime: str) -> str:
    if data.startswith(b"\x89PNG") or "png" in mime:
        return ".png"
    if data.startswith(b"\xff\xd8\xff") or "jpeg" in mime or "jpg" in mime:
        return ".jpg"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return ".png"


def write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def upload_s3(local: Path, key: str, bucket: str, region: str, content_type: str) -> str:
    dest = f"s3://{bucket}/{key}"
    cmd = [
        "aws",
        "s3",
        "cp",
        str(local),
        dest,
        "--region",
        region,
        "--content-type",
        content_type,
        "--cache-control",
        "public, max-age=31536000, immutable",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise SystemExit(f"aws s3 cp failed: {result.stderr.strip() or result.stdout.strip()}")
    return f"https://{bucket}.s3.{region}.amazonaws.com/{key}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a Gemini blog image and host it on S3")
    parser.add_argument("--topic", required=True, help="Article topic or image subject")
    parser.add_argument("--out", required=True, help="Draft folder")
    parser.add_argument("--slug", default="", help="URL slug; derived from topic if omitted")
    parser.add_argument("--kind", default="hero", choices=("hero", "inline", "og"))
    parser.add_argument("--prompt", default="", help="Extra visual direction")
    parser.add_argument("--name", default="", help="Output filename stem; defaults to kind")
    parser.add_argument("--no-upload", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    out_dir = Path(args.out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    slug = slugify(args.slug or args.topic)
    stem = args.name or args.kind
    prompt = build_prompt(args.topic, args.kind, args.prompt)
    key = api_key()
    data, mime, model = generate_gemini(prompt, key)
    suffix = ext_for(data, mime)
    local_path = out_dir / f"{stem}{suffix}"
    write_bytes(local_path, data)
    credit = f"AI-generated via {model}. No attribution required.\nPrompt: {prompt}\n"
    (out_dir / f"{stem}-credit.txt").write_text(credit, encoding="utf-8")

    public_url = ""
    if not args.no_upload:
        bucket, region, prefix = s3_config()
        object_key = f"{prefix}/{slug}/{stem}{suffix}"
        public_url = upload_s3(local_path, object_key, bucket, region, mime)
        (out_dir / f"{stem}-url.txt").write_text(public_url + "\n", encoding="utf-8")

    result = {
        "ok": True,
        "source": "gemini",
        "model": model,
        "kind": args.kind,
        "slug": slug,
        "path": str(local_path),
        "url": public_url,
        "bytes": len(data),
    }
    if args.json:
        print(json.dumps(result))
    else:
        print(public_url or str(local_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
