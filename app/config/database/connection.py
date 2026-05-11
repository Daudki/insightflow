"""Database connection and session management with FTS5 support."""
from sqlalchemy import create_engine, event, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config.settings import settings

# Create database engine
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    echo=settings.DEBUG,
)

# Create SessionLocal class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create Base class
Base = declarative_base()


def get_db():
    """Dependency to get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Initialize database tables and FTS5 virtual table."""
    Base.metadata.create_all(bind=engine)
    _init_fts(engine)


def _init_fts(engine):
    """Initialize FTS5 full-text search virtual table for posts.
    Gracefully handles environments without FTS5 support."""
    is_sqlite = "sqlite" in settings.DATABASE_URL
    if not is_sqlite:
        return

    with engine.connect() as conn:
        try:
            # Try to enable FTS5 extension (may not be available)
            conn.execute(text("PRAGMA enable_fts = 1"))
        except Exception:
            pass

        try:
            # Create FTS5 virtual table
            conn.execute(text("""
                CREATE VIRTUAL TABLE IF NOT EXISTS posts_fts USING fts5(
                    title, content, excerpt,
                    content='posts',
                    content_rowid='id',
                    tokenize='porter unicode61'
                )
            """))

            # Create triggers to keep FTS5 index in sync
            conn.execute(text("""
                CREATE TRIGGER IF NOT EXISTS posts_ai AFTER INSERT ON posts BEGIN
                    INSERT INTO posts_fts(rowid, title, content, excerpt)
                    VALUES (new.id, new.title, new.content, new.excerpt);
                END
            """))
            conn.execute(text("""
                CREATE TRIGGER IF NOT EXISTS posts_ad AFTER DELETE ON posts BEGIN
                    INSERT INTO posts_fts(posts_fts, rowid, title, content, excerpt)
                    VALUES ('delete', old.id, old.title, old.content, old.excerpt);
                END
            """))
            conn.execute(text("""
                CREATE TRIGGER IF NOT EXISTS posts_au AFTER UPDATE ON posts BEGIN
                    INSERT INTO posts_fts(posts_fts, rowid, title, content, excerpt)
                    VALUES ('delete', old.id, old.title, old.content, old.excerpt);
                    INSERT INTO posts_fts(rowid, title, content, excerpt)
                    VALUES (new.id, new.title, new.content, new.excerpt);
                END
            """))

            # Initial sync
            count = conn.execute(text("SELECT COUNT(*) FROM posts_fts")).scalar()
            total = conn.execute(text("SELECT COUNT(*) FROM posts")).scalar()
            if count < total:
                conn.execute(text("""
                    INSERT OR REPLACE INTO posts_fts(rowid, title, content, excerpt)
                    SELECT id, title, content, excerpt FROM posts
                """))

            conn.commit()
        except Exception as e:
            print(f"Note: FTS5 not available ({e}). Falling back to LIKE search.")
            pass


def init_fts_trigger_raw(conn):
    """Re-index FTS5 table (call after bulk imports)."""
    conn.execute(text("DELETE FROM posts_fts"))
    conn.execute(text("""
        INSERT INTO posts_fts(rowid, title, content, excerpt)
        SELECT id, title, content, excerpt FROM posts
    """))


def get_db_session():
    """Get a database session for synchronous operations."""
    return SessionLocal()
