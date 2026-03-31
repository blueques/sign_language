"""
File upload / download helpers for audio and video files.
"""

import os
import uuid
import time
import aiofiles
from pathlib import Path
from typing import Optional, Tuple
from fastapi import UploadFile, HTTPException

from app.config import settings
from loguru import logger


ALLOWED_AUDIO_TYPES = {
    "audio/wav", "audio/wave", "audio/x-wav",
    "audio/mpeg", "audio/mp3",
    "audio/ogg", "audio/flac",
    "audio/webm",
}

ALLOWED_VIDEO_TYPES = {
    "video/mp4", "video/avi", "video/x-msvideo",
    "video/webm", "video/quicktime",
    "video/x-matroska",
}

AUDIO_EXTENSIONS = {".wav", ".mp3", ".ogg", ".flac", ".webm"}
VIDEO_EXTENSIONS = {".mp4", ".avi", ".webm", ".mov", ".mkv"}


def _normalize_content_type(content_type: Optional[str]) -> str:
    """
    Strip codec parameters from MIME types.
    
    'audio/webm;codecs=opus'  → 'audio/webm'
    'video/webm;codecs=vp9'   → 'video/webm'
    'audio/mp3'                → 'audio/mp3'
    """
    if not content_type:
        return ""
    # Take only the base MIME type, ignore everything after ;
    return content_type.split(";")[0].strip().lower()


def _generate_filename(original: str, prefix: str = "") -> str:
    """Generate a unique filename preserving the original extension."""
    ext = Path(original).suffix.lower()
    unique = uuid.uuid4().hex[:12]
    ts = int(time.time())
    return f"{prefix}{ts}_{unique}{ext}"


async def save_upload_file(
    upload_file: UploadFile,
    sub_dir: str = "audio",
    allowed_types: Optional[set] = None,
    max_size: Optional[int] = None,
) -> Tuple[str, str]:
    """
    Save an uploaded file to disk.
    Returns (absolute_path, relative_url_path).
    """
    # Normalize the content type before checking
    raw_type = upload_file.content_type or ""
    normalized_type = _normalize_content_type(raw_type)

    if allowed_types and normalized_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{raw_type}' not allowed. "
                   f"Allowed: {allowed_types}",
        )

    max_size = max_size or settings.max_file_size_bytes
    dest_dir = os.path.join(settings.UPLOAD_DIR, sub_dir)
    os.makedirs(dest_dir, exist_ok=True)

    # If filename has no extension, guess from content type
    original_name = upload_file.filename or "file"
    if not Path(original_name).suffix and normalized_type:
        ext_map = {
            "audio/webm": ".webm",
            "audio/wav": ".wav",
            "audio/wave": ".wav",
            "audio/mpeg": ".mp3",
            "audio/mp3": ".mp3",
            "audio/ogg": ".ogg",
            "audio/flac": ".flac",
            "video/webm": ".webm",
            "video/mp4": ".mp4",
            "video/quicktime": ".mov",
        }
        ext = ext_map.get(normalized_type, ".bin")
        original_name = f"file{ext}"

    filename = _generate_filename(original_name, prefix=f"{sub_dir}_")
    file_path = os.path.join(dest_dir, filename)

    total = 0
    async with aiofiles.open(file_path, "wb") as f:
        while chunk := await upload_file.read(1024 * 64):  # 64KB chunks
            total += len(chunk)
            if total > max_size:
                os.remove(file_path)
                raise HTTPException(
                    status_code=413,
                    detail=f"File exceeds maximum size of {settings.MAX_FILE_SIZE_MB}MB",
                )
            await f.write(chunk)

    relative_path = f"/uploads/{sub_dir}/{filename}"
    logger.info(f"Saved upload: {file_path} ({total} bytes, type={raw_type})")
    return file_path, relative_path


async def save_audio_upload(upload_file: UploadFile) -> Tuple[str, str]:
    return await save_upload_file(upload_file, "audio", ALLOWED_AUDIO_TYPES)


async def save_video_upload(upload_file: UploadFile) -> Tuple[str, str]:
    return await save_upload_file(upload_file, "video", ALLOWED_VIDEO_TYPES)


def delete_file(file_path: str) -> bool:
    """Delete a file from disk. Returns True if deleted."""
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"Deleted file: {file_path}")
            return True
    except OSError as e:
        logger.error(f"Error deleting file {file_path}: {e}")
    return False


def get_file_size(file_path: str) -> int:
    """Return file size in bytes."""
    return os.path.getsize(file_path) if os.path.exists(file_path) else 0


def cleanup_old_files(directory: str, max_age_hours: int = 24):
    """Remove files older than max_age_hours from directory."""
    cutoff = time.time() - (max_age_hours * 3600)
    removed = 0
    for root, dirs, files in os.walk(directory):
        for fname in files:
            fpath = os.path.join(root, fname)
            if os.path.getmtime(fpath) < cutoff:
                os.remove(fpath)
                removed += 1
    logger.info(f"Cleanup: removed {removed} files from {directory}")
    return removed
