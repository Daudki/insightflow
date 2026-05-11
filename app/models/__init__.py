"""Import all models so they are registered with Base.metadata."""
from app.config.database.connection import Base
from .users import User, UserRole, UserSession, UserBlock, UserReport
from .posts import Post, PostStatus, PostMeta, PostImage, PostRelated, PostLike, Bookmark, post_tags
from .comments import Comment, CommentLike
from .category import Category
from .tags import Tag
from .newsletter import NewsletterSubscriber, NewsletterCampaign, NewsletterLog
from .engagement import UserFollow, ReadingProgress, Poll, PollOption, PollVote
from .post_series import PostSeries, series_posts
from .media import Media, MediaFolder
from .contact import ContactMessage
from .system import SiteSetting, Notification, AuditLog, Redirect, ScheduledTask, FailedJob
from .post_revision import PostRevision
from .analytics import PageView, PostAnalyticsDaily, SearchLog

__all__ = [
    "Base",
    "User", "UserRole", "UserSession", "UserBlock", "UserReport",
    "Post", "PostStatus", "PostMeta", "PostImage", "PostRelated", "PostLike", "Bookmark", "post_tags",
    "Comment", "CommentLike",
    "Category",
    "Tag",
    "NewsletterSubscriber", "NewsletterCampaign", "NewsletterLog",
    "UserFollow",
    "ReadingProgress",
    "Poll", "PollOption", "PollVote",
    "PostSeries", "series_posts",
    "Media", "MediaFolder",
    "ContactMessage",
    "SiteSetting", "Notification", "AuditLog", "Redirect", "ScheduledTask", "FailedJob",
    "PostRevision",
    "PageView", "PostAnalyticsDaily", "SearchLog",
]
