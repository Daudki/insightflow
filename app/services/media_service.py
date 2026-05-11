"""File upload and image processing service."""
import os
import uuid
import struct
from fastapi import UploadFile, HTTPException
from app.config.settings import settings


class MediaService:
    """Handles file uploads with validation and image optimization."""

    ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
    MAX_SIZE_BYTES = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    MAGIC_BYTES = {
        b"\xff\xd8\xff": ".jpg",
        b"\x89PNG\r\n\x1a\n": ".png",
        b"GIF87a": ".gif",
        b"GIF89a": ".gif",
        b"RIFF": ".webp",
    }

    @staticmethod
    def _ensure_upload_dir():
        """Create upload directory if it doesn't exist."""
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    @staticmethod
    def _validate_magic_bytes(contents: bytes, ext: str) -> bool:
        """Validate file content magic bytes match the extension."""
        for magic, magic_ext in MediaService.MAGIC_BYTES.items():
            if contents[:len(magic)] == magic:
                return magic_ext == ext
        return False

    @staticmethod
    def validate_file(file: UploadFile, contents: bytes) -> None:
        """Validate file type (extension + magic bytes) and size."""
        ext = os.path.splitext(file.filename or "")[1].lower()
        if ext not in MediaService.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"File type {ext} not allowed. Accepted: {', '.join(MediaService.ALLOWED_EXTENSIONS)}",
            )
        if len(contents) > MediaService.MAX_SIZE_BYTES:
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Maximum size is {settings.MAX_UPLOAD_SIZE_MB}MB.",
            )
        if not MediaService._validate_magic_bytes(contents, ext):
            raise HTTPException(
                status_code=400,
                detail="File content does not match the expected file type.",
            )

    @staticmethod
    async def upload_file(file: UploadFile, subfolder: str = "posts") -> str:
        """Upload and save a file, return the relative path."""
        MediaService._ensure_upload_dir()

        # Read file content
        contents = await file.read()

        ext = os.path.splitext(file.filename or ".jpg")[1].lower()
        MediaService.validate_file(file, contents)
        subfolder_clean = os.path.basename(os.path.normpath(subfolder))

        # Generate unique filename
        filename = f"{uuid.uuid4().hex}{ext}"
        folder_path = os.path.join(settings.UPLOAD_DIR, subfolder_clean)
        os.makedirs(folder_path, exist_ok=True)
        file_path = os.path.join(folder_path, filename)

        # Validate and optimize image with Pillow
        try:
            from PIL import Image
            import io
            img = Image.open(io.BytesIO(contents))
            img.verify()
            img = Image.open(io.BytesIO(contents))
            # Convert to RGB if necessary (for PNG with transparency)
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")
            # Resize if too large
            max_dimension = 1920
            if max(img.size) > max_dimension:
                img.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)
            # Save optimized
            save_format = "JPEG" if ext in (".jpg", ".jpeg") else "PNG" if ext == ".png" else "WEBP"
            img.save(file_path, save_format, quality=85, optimize=True)
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid or corrupted image file: {str(e)}",
            )

        return f"/uploads/{subfolder_clean}/{filename}"