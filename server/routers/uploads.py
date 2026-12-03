"""Safe media upload endpoint with magic-byte validation and Pillow re-encoding."""
from __future__ import annotations

import io
import uuid
from email.parser import BytesParser
from email.policy import default as email_default_policy
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from PIL import Image

from .. import config
from ..database import get_conn, get_setting
from ..security import require_active_user

router = APIRouter(prefix="/api/v1", tags=["uploads"])

ALLOWED_SIGNATURES = {
    b"\x89PNG\r\n\x1a\n": ".png",
    b"\xff\xd8\xff": ".jpg",
    b"GIF87a": ".gif",
    b"GIF89a": ".gif",
}
MAX_DIMENSION = 4096


def _detect_extension(content: bytes) -> str | None:
    for sig, ext in ALLOWED_SIGNATURES.items():
        if content.startswith(sig):
            return ext
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return ".webp"
    return None


def _extract_upload_bytes(content_type: str, raw_body: bytes) -> bytes:
    if content_type.lower().startswith("multipart/form-data"):
        header_prefix = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("latin-1", errors="ignore")
        msg = BytesParser(policy=email_default_policy).parsebytes(header_prefix + raw_body)
        if msg.is_multipart():
            for part in msg.iter_parts():
                if part.get_content_disposition() == "form-data" and part.get_filename():
                    payload = part.get_payload(decode=True)
                    if payload:
                        return payload
            for part in msg.iter_parts():
                if part.get_content_disposition() == "form-data":
                    payload = part.get_payload(decode=True)
                    if payload:
                        return payload
        return b""
    return raw_body


def _sanitize_image(data: bytes, ext: str) -> bytes:
    """Decode and re-encode image via Pillow to strip EXIF metadata and polyglot trailing payloads."""
    try:
        with Image.open(io.BytesIO(data)) as img:
            img.verify()
        with Image.open(io.BytesIO(data)) as img:
            width, height = img.size
            if width <= 0 or height <= 0 or width > MAX_DIMENSION or height > MAX_DIMENSION:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="图片分辨率超出安全限制（最大 4096×4096）")
            out = io.BytesIO()
            if ext == ".png":
                cleaned = img.convert("RGBA") if img.mode in ("RGBA", "LA", "P") else img.convert("RGB")
                cleaned.save(out, format="PNG", optimize=True)
            elif ext == ".jpg":
                img.convert("RGB").save(out, format="JPEG", quality=90, optimize=True)
            elif ext == ".webp":
                cleaned = img.convert("RGBA") if img.mode in ("RGBA", "LA") else img.convert("RGB")
                cleaned.save(out, format="WEBP", quality=90)
            elif ext == ".gif":
                img.convert("P", palette=Image.Palette.ADAPTIVE).save(out, format="GIF")
            else:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="不支持的图片格式")
            return out.getvalue()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="图片内容损坏或未通过安全解码校验") from None


@router.post("/uploads", status_code=status.HTTP_201_CREATED)
async def upload_image(
    request: Request,
    user: dict[str, Any] = Depends(require_active_user),
) -> dict[str, Any]:
    with get_conn() as conn:
        max_mb = int(get_setting(conn, "max_upload_mb", config.MAX_UPLOAD_BYTES // (1024 * 1024)) or 5)
    max_bytes = max(1, min(max_mb, 20)) * 1024 * 1024
    chunks: list[bytes] = []
    total = 0
    limit = max_bytes + 65536
    async for chunk in request.stream():
        total += len(chunk)
        if total > limit:
            raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=f"图片不能超过 {max_mb}MB")
        chunks.append(chunk)
    raw_body = b"".join(chunks)
    data = _extract_upload_bytes(request.headers.get("content-type", ""), raw_body)
    if not data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="文件内容为空")
    if len(data) > max_bytes:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=f"图片不能超过 {max_mb}MB")
    ext = _detect_extension(data)
    if not ext:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="仅支持 PNG / JPG / WEBP / GIF 图片")
    sanitized = _sanitize_image(data, ext)
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{ext}"
    (config.UPLOAD_DIR / filename).write_bytes(sanitized)
    return {"url": f"/uploads/{filename}", "size": len(sanitized), "uploadedBy": user["id"]}
