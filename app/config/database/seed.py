"""
Database seeder: creates initial admin user, categories, and sample posts.
Run once to populate the database with test data.
"""
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.auth.security import hash_password
from app.models import User, UserRole, Post, PostStatus, Category, Tag, Comment, NewsletterSubscriber
from app.utils.helpers import get_reading_time, generate_excerpt
import json


def seed_database(db: Session):
    """Populate database with initial data for testing and development."""

    # Check if already seeded
    if db.query(User).first():
        print("Database already seeded. Skipping...")
        return

    print("Seeding database...")

    # Create admin user
    admin = User(
        username="admin",
        email="admin@insightflow.com",
        hashed_password=hash_password("AdminPass123!"),
        display_name="Admin User",
        bio="Platform administrator and lead content creator at InsightFlow.",
        role=UserRole.ADMIN,
        is_active=True,
        is_verified=True,
    )
    db.add(admin)
    db.flush()

    # Create author users
    authors = []
    author_data = [
        ("sarah_chen", "sarah@insightflow.com", "Sarah Chen", "Full-stack developer and technical writer passionate about web technologies and cloud architecture."),
        ("alex_rivera", "alex@insightflow.com", "Alex Rivera", "Data scientist and ML engineer. Writing about AI trends and practical data solutions."),
        ("jordan_taylor", "jordan@insightflow.com", "Jordan Taylor", "DevOps specialist and open-source contributor. Sharing insights on infrastructure and automation."),
    ]
    for username, email, display_name, bio in author_data:
        author = User(
            username=username,
            email=email,
            hashed_password=hash_password("AuthorPass123!"),
            display_name=display_name,
            bio=bio,
            role=UserRole.AUTHOR,
            is_active=True,
            is_verified=True,
        )
        db.add(author)
        authors.append(author)
    db.flush()

    # Create categories
    categories_data = [
        ("Web Development", "web-development", "Frontend and backend web development tutorials, frameworks, and best practices.", "#3b82f6", "code"),
        ("Artificial Intelligence", "artificial-intelligence", "AI research, machine learning applications, and the future of intelligent systems.", "#8b5cf6", "brain"),
        ("Cloud Computing", "cloud-computing", "Cloud platforms, serverless architecture, and infrastructure as code.", "#10b981", "cloud"),
        ("Cybersecurity", "cybersecurity", "Security best practices, threat analysis, and protecting digital assets.", "#ef4444", "shield"),
        ("DevOps", "devops", "CI/CD pipelines, containerization, and infrastructure automation.", "#f59e0b", "terminal"),
        ("Data Science", "data-science", "Data analysis, visualization, and statistical modeling techniques.", "#ec4899", "bar-chart"),
    ]
    categories = []
    for name, slug, desc, color, icon in categories_data:
        cat = Category(name=name, slug=slug, description=desc, color=color, icon=icon)
        db.add(cat)
        categories.append(cat)
    db.flush()

    # Create tags
    tags_data = [
        "Python", "JavaScript", "React", "FastAPI", "PostgreSQL", "Docker",
        "Kubernetes", "AWS", "Machine Learning", "TypeScript", "API", "Security",
        "Performance", "Tutorial", "Beginner", "Advanced",
    ]
    tags = []
    for tag_name in tags_data:
        from app.utils.slugify import slugify
        tag = Tag(name=tag_name, slug=slugify(tag_name))
        db.add(tag)
        tags.append(tag)
    db.flush()

    # Create sample blog posts (SEO-optimized content)
    posts_data = [
        {
            "title": "Building Scalable Web Applications with FastAPI: A Complete Guide",
            "content": """## Introduction to FastAPI

FastAPI has rapidly become one of the most popular Python web frameworks, and for good reason. It combines the simplicity of Flask with the performance of asynchronous programming and the developer experience of automatic API documentation.

In this comprehensive guide, we'll walk through everything you need to know to build production-ready web applications with FastAPI.

### Why Choose FastAPI?

FastAPI offers several compelling advantages over other Python web frameworks:

- **Performance**: Built on Starlette and Pydantic, FastAPI is one of the fastest Python frameworks available, rivaling Node.js and Go in benchmarks.
- **Developer Experience**: Automatic OpenAPI documentation, type hints, and validation save countless hours of development time.
- **Async Support**: Native async/await support makes it easy to handle concurrent requests efficiently.
- **Type Safety**: Pydantic models provide runtime type checking and automatic request validation.

### Setting Up Your Project

Let's start by setting up a well-structured FastAPI project. A clean project structure is essential for maintainability.""",
            "excerpt": "Learn how to build scalable web applications with FastAPI, the modern Python web framework that combines performance, developer experience, and type safety.",
            "status": PostStatus.PUBLISHED,
            "category_name": "Web Development",
            "tags": ["fastapi", "python", "web-development", "api"],
            "author_username": "sarah_chen"
        },
        {
            "title": "Machine Learning in Production: Best Practices and Common Pitfalls",
            "content": """Machine learning models in production require careful consideration of deployment, monitoring, and maintenance strategies.

This article covers the essential practices for deploying ML models successfully.""",
            "excerpt": "Deploying machine learning models to production requires careful planning. Learn the best practices and avoid common pitfalls.",
            "status": PostStatus.PUBLISHED,
            "category_name": "Artificial Intelligence",
            "tags": ["machine-learning", "production", "deployment", "monitoring"],
            "author_username": "alex_rivera"
        },
        {
            "title": "DevOps for Modern Applications: Infrastructure as Code",
            "content": """Infrastructure as Code (IaC) has revolutionized how we manage and deploy infrastructure. Using tools like Terraform and Ansible, teams can treat infrastructure with the same versioning and testing practices as application code.

This approach brings several benefits:
- Version control for infrastructure
- Automated testing and validation
- Consistent environments across development, staging, and production
- Faster deployment cycles
- Reduced manual errors

### Getting Started with IaC

The first step is choosing the right tools for your organization...""",
            "excerpt": "Infrastructure as Code transforms how we manage cloud resources. Learn the principles and tools that make IaC essential for modern DevOps.",
            "status": PostStatus.PUBLISHED,
            "category_name": "DevOps",
            "tags": ["devops", "infrastructure", "terraform", "automation"],
            "author_username": "jordan_taylor"
        }
    ]

    for post_data in posts_data:
        author = db.query(User).filter(User.username == post_data["author_username"]).first()
        category = db.query(Category).filter(Category.name == post_data["category_name"]).first()
        from app.utils.slugify import generate_unique_slug

        post = Post(
            title=post_data["title"],
            slug=generate_unique_slug(post_data["title"], db, Post),
            content=post_data["content"],
            excerpt=post_data["excerpt"],
            status=post_data["status"],
            author_id=author.id,
            category_id=category.id,
            reading_time=get_reading_time(post_data["content"]),
            published_at=datetime.utcnow() if post_data["status"] == PostStatus.PUBLISHED else None,
        )
        db.add(post)
        db.flush()

        # Add tags to post
        for tag_name in post_data["tags"]:
            tag = db.query(Tag).filter(Tag.name == tag_name).first()
            if tag:
                post.tags.append(tag)

    # Create sample comments
    comments_data = [
        {
            "content": "Great article! This really helped me understand FastAPI better. The performance comparisons were particularly enlightening.",
            "post_title": "Building Scalable Web Applications with FastAPI: A Complete Guide",
            "user_email": "reader1@example.com"
        },
        {
            "content": "I've been using FastAPI for a few months now, and it's been a game-changer for our API development. The automatic documentation is a lifesaver!",
            "post_title": "Building Scalable Web Applications with FastAPI: A Complete Guide",
            "user_email": "reader2@example.com"
        },
        {
            "content": "Thanks for the detailed DevOps guide. The IaC section was exactly what I needed to convince my team to adopt these practices.",
            "post_title": "DevOps for Modern Applications: Infrastructure as Code",
            "user_email": "reader3@example.com"
        }
    ]

    for comment_data in comments_data:
        post = db.query(Post).filter(Post.title == comment_data["post_title"]).first()
        user = db.query(User).filter(User.email == comment_data["user_email"]).first()
        if not user:
            # Create a reader user if they don't exist
            user = User(
                username=comment_data["user_email"].split("@")[0],
                email=comment_data["user_email"],
                hashed_password=hash_password("TempPass123!"),
                role=UserRole.READER,
                is_active=True,
            )
            db.add(user)
            db.flush()

        comment = Comment(
            content=comment_data["content"],
            post_id=post.id,
            user_id=user.id,
            is_approved=True,
        )
        db.add(comment)

    # Create newsletter subscribers
    subscribers_data = [
        {"email": "newsletter1@example.com", "is_active": True},
        {"email": "newsletter2@example.com", "is_active": True},
        {"email": "newsletter3@example.com", "is_active": False},
    ]

    for subscriber_data in subscribers_data:
        subscriber = NewsletterSubscriber(
            email=subscriber_data["email"],
            is_active=subscriber_data["is_active"],
        )
        db.add(subscriber)

    db.commit()
    print("Database seeded successfully!")
