from fastapi import APIRouter, Request, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from app.config.database.connection import get_db
from app.models import User, Media, MediaFolder
from app.auth.dependencies import require_author
from app.auth.security_utils import (
    validate_uploaded_file, sanitize_filename, get_client_ip,
)
from app.services.audit_service import log_action
from app.services.media_service import MediaService
from app.config.settings import settings
from app.seo.meta_tags import generate_meta_tags
from html import escape
import os

router = APIRouter()

ALLOWED_IMAGE_EXTENSIONS = frozenset({'.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg'})


@router.get("/media", response_class=HTMLResponse)
async def media_library(
    request: Request,
    folder_id: int = None,
    current_user: User = Depends(require_author),
    db: Session = Depends(get_db),
):
    folders = db.query(MediaFolder).filter(
        MediaFolder.user_id == current_user.id
    ).order_by(MediaFolder.name).all()

    query = db.query(Media).filter(Media.uploaded_by == current_user.id)
    if folder_id:
        query = query.filter(Media.folder_id == folder_id)
    files = query.order_by(Media.created_at.desc()).all()

    meta = generate_meta_tags(title="Media Library")
    return request.app.state.templates.TemplateResponse(
        "media/library.html",
        {
            "request": request,
            "title": f"Media Library | {settings.APP_NAME}",
            "app_name": settings.APP_NAME,
            "meta": meta,
            "current_user": current_user,
            "files": files,
            "folders": folders,
            "current_folder_id": folder_id,
            "active_page": "media",
        },
    )


@router.post("/media/upload")
async def media_upload(
    request: Request,
    file: UploadFile = File(...),
    folder_id: int = Form(default=None),
    alt_text: str = Form(default=""),
    current_user: User = Depends(require_author),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    # Read file content for validation
    content = await file.read()
    filename = sanitize_filename(file.filename)

    # Validate file extension and content magic bytes
    is_valid, error_msg = validate_uploaded_file(
        content, filename, file.content_type or ""
    )
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)

    # Reset stream position after reading
    await file.seek(0)

    filepath = await MediaService.upload_file(file, "media")
    ext = os.path.splitext(filename)[1].lower()

    # Determine MIME type from content, not extension
    mime_map = {
        b'\xff\xd8': 'image/jpeg',
        b'\x89PNG': 'image/png',
        b'GIF87': 'image/gif',
        b'GIF89': 'image/gif',
        b'RIFF': 'image/webp',
    }
    detected_mime = 'image/jpeg'
    for magic, mime in mime_map.items():
        if content[:len(magic)] == magic:
            detected_mime = mime
            break
    if ext == '.svg':
        detected_mime = 'image/svg+xml'

    media = Media(
        filename=os.path.basename(filepath),
        original_filename=filename,
        filepath=filepath,
        filesize=len(content),
        mime_type=detected_mime,
        uploaded_by=current_user.id,
        folder_id=folder_id if folder_id and folder_id > 0 else None,
        alt_text=escape(alt_text)[:500],
    )
    db.add(media)
    db.commit()

    log_action(
        db, user_id=current_user.id, action="file_upload",
        resource_type="media", resource_id=media.id,
        details=f"Uploaded file: {filename} ({detected_mime}, {len(content)} bytes)",
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )

    return RedirectResponse(url="/media", status_code=303)


@router.post("/media/folder/create")
async def create_media_folder(
    request: Request,
    current_user: User = Depends(require_author),
    db: Session = Depends(get_db),
):
    form = await request.form()
    name = escape(form.get("name", "").strip())[:100]

    if name:
        from app.utils.slugify import slugify
        folder = MediaFolder(
            name=name,
            slug=slugify(name),
            user_id=current_user.id,
        )
        db.add(folder)
        db.commit()

    return RedirectResponse(url="/media", status_code=303)


@router.post("/media/{file_id}/delete")
async def media_delete(
    request: Request,
    file_id: int,
    current_user: User = Depends(require_author),
    db: Session = Depends(get_db),
):
    media = db.query(Media).filter(Media.id == file_id).first()
    if not media:
        raise HTTPException(status_code=404, detail="File not found")
    if media.uploaded_by != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Not authorized")

    file_path = os.path.join(settings.UPLOAD_DIR, media.filepath.lstrip("/uploads/"))
    if os.path.exists(file_path):
        os.remove(file_path)

    log_action(
        db, user_id=current_user.id, action="file_delete",
        resource_type="media", resource_id=file_id,
        details=f"Deleted file: {media.original_filename}",
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )

    db.delete(media)
    db.commit()
    return RedirectResponse(url="/media", status_code=303)
