"""JSON API endpoints for AJAX interactions and integrations."""
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.config.database.connection import get_db
from app.models import Post, PostStatus
from app.services.seo_service import SEOService
from app.auth.dependencies import get_current_user
from app.models import User
from typing import Optional

router = APIRouter(prefix="/api")


class SEOAnalyzeRequest(BaseModel):
    title: str = Field(default="", max_length=500)
    content: str = Field(default="", max_length=100000)
    meta_description: str = Field(default="", max_length=1000)
    keywords: str = Field(default="", max_length=1000)


class SuggestKeywordsRequest(BaseModel):
    title: str = Field(default="", max_length=500)
    content: str = Field(default="", max_length=100000)


class AutoMetaRequest(BaseModel):
    content: str = Field(default="", max_length=100000)


class ReadingProgressRequest(BaseModel):
    post_id: int
    progress_percentage: float = Field(default=0.0, ge=0.0, le=100.0)
    time_spent_seconds: int = Field(default=0, ge=0)


@router.get("/posts/trending")
async def api_trending_posts(db: Session = Depends(get_db)):
    """Get trending posts as JSON."""
    posts = (
        db.query(Post)
        .filter(Post.status == PostStatus.PUBLISHED)
        .order_by(Post.view_count.desc())
        .limit(5)
        .all()
    )
    return [
        {
            "id": p.id,
            "title": p.title,
            "slug": p.slug,
            "views": p.view_count,
            "reading_time": p.reading_time,
        }
        for p in posts
    ]


@router.post("/seo/analyze")
async def api_seo_analyze(
    request: Request,
    body: SEOAnalyzeRequest,
    current_user: User = Depends(get_current_user),
):
    """Analyze content for SEO quality. Returns score and suggestions."""
    result = SEOService.analyze_post(
        title=body.title,
        content=body.content,
        meta_description=body.meta_description,
        keywords=body.keywords,
    )
    return result


@router.post("/seo/suggest-keywords")
async def api_suggest_keywords(
    request: Request,
    body: SuggestKeywordsRequest,
    current_user: User = Depends(get_current_user),
):
    """Suggest keywords based on content analysis."""
    keywords = SEOService.suggest_keywords(
        title=body.title,
        content=body.content,
    )
    return {"keywords": keywords}


@router.post("/seo/auto-meta")
async def api_auto_meta(
    request: Request,
    body: AutoMetaRequest,
    current_user: User = Depends(get_current_user),
):
    """Auto-generate meta description from content."""
    meta_desc = SEOService.auto_generate_meta_description(body.content)
    return {"meta_description": meta_desc}


@router.post("/posts/{post_id}/like")
async def api_like_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Like a post (increment counter)."""
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    post.like_count = (post.like_count or 0) + 1
    db.commit()
    return {"likes": post.like_count}


@router.get("/stats")
async def api_stats(db: Session = Depends(get_db)):
    """Public site statistics."""
    from sqlalchemy import func
    from app.models import Comment
    from app.models import User as UserModel
    from app.models import UserRole

    return {
        "total_posts": db.query(Post).filter(Post.status == PostStatus.PUBLISHED).count(),
        "total_authors": db.query(UserModel).filter(UserModel.role.in_([UserRole.AUTHOR, UserRole.ADMIN])).count(),
        "total_views": db.query(func.sum(Post.view_count)).scalar() or 0,
    }
# Reading Progress API
@router.post("/reading-progress")
async def api_update_reading_progress(
    progress_data: ReadingProgressRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update reading progress for a post."""
    from app.models import ReadingProgress

    post_id = progress_data.post_id
    progress_percentage = progress_data.progress_percentage
    time_spent = progress_data.time_spent_seconds

    # Check if post exists
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    # Get or create reading progress record
    progress = db.query(ReadingProgress).filter(
        ReadingProgress.user_id == current_user.id,
        ReadingProgress.post_id == post_id
    ).first()

    if not progress:
        progress = ReadingProgress(
            user_id=current_user.id,
            post_id=post_id,
            progress_percentage=progress_percentage,
            time_spent_seconds=time_spent
        )
        db.add(progress)
    else:
        progress.progress_percentage = max(progress.progress_percentage, progress_percentage)
        progress.time_spent_seconds += time_spent
        if progress_percentage >= 100.0 and not progress.completed_at:
            from datetime import datetime
            progress.completed_at = datetime.utcnow()

    db.commit()
    return {"success": True, "progress": progress.progress_percentage}


@router.get("/reading-progress/{post_id}")
async def api_get_reading_progress(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get reading progress for a post."""
    from app.models import ReadingProgress

    progress = db.query(ReadingProgress).filter(
        ReadingProgress.user_id == current_user.id,
        ReadingProgress.post_id == post_id
    ).first()

    if progress:
        return {
            "progress_percentage": progress.progress_percentage,
            "completed_at": progress.completed_at.isoformat() if progress.completed_at else None,
            "time_spent_seconds": progress.time_spent_seconds
        }
    return {"progress_percentage": 0.0, "completed_at": None, "time_spent_seconds": 0}


# User Following API
@router.post("/users/{user_id}/follow")
async def api_follow_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Follow a user."""
    from app.models import UserFollow

    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot follow yourself")

    # Check if target user exists
    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")

    # Check if already following
    existing_follow = db.query(UserFollow).filter(
        UserFollow.follower_id == current_user.id,
        UserFollow.following_id == user_id
    ).first()

    if existing_follow:
        raise HTTPException(status_code=400, detail="Already following this user")

    # Create follow relationship
    follow = UserFollow(follower_id=current_user.id, following_id=user_id)
    db.add(follow)
    db.commit()

    return {"success": True, "message": f"Now following {target_user.display_name or target_user.username}"}


@router.delete("/users/{user_id}/follow")
async def api_unfollow_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Unfollow a user."""
    from app.models import UserFollow

    follow = db.query(UserFollow).filter(
        UserFollow.follower_id == current_user.id,
        UserFollow.following_id == user_id
    ).first()

    if not follow:
        raise HTTPException(status_code=400, detail="Not following this user")

    db.delete(follow)
    db.commit()

    return {"success": True, "message": "Unfollowed successfully"}


@router.get("/users/{user_id}/followers")
async def api_get_user_followers(
    user_id: int,
    db: Session = Depends(get_db),
):
    """Get user's followers."""
    from app.models import UserFollow

    followers = db.query(UserFollow).filter(
        UserFollow.following_id == user_id
    ).all()

    return {
        "followers": [
            {
                "id": f.follower.id,
                "username": f.follower.username,
                "display_name": f.follower.display_name,
                "avatar": f.follower.avatar
            } for f in followers
        ],
        "count": len(followers)
    }


@router.get("/users/{user_id}/following")
async def api_get_user_following(
    user_id: int,
    db: Session = Depends(get_db),
):
    """Get users that this user is following."""
    from app.models import UserFollow

    following = db.query(UserFollow).filter(
        UserFollow.follower_id == user_id
    ).all()

    return {
        "following": [
            {
                "id": f.following.id,
                "username": f.following.username,
                "display_name": f.following.display_name,
                "avatar": f.following.avatar
            } for f in following
        ],
        "count": len(following)
    }


@router.get("/notifications/unread-count")
async def api_unread_notifications(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models import Notification

    count = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.is_read == False)
        .count()
    )
    return {"count": count}
