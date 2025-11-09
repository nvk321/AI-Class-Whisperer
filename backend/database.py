import os
import logging
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

logger = logging.getLogger(__name__)

# Default DATABASE_URL prefers Postgres for production; for local dev you can
# set DATABASE_URL to a sqlite URL such as: sqlite:///./ai_class_whisperer.db
# Default to MySQL using the pymysql driver for local development. If you prefer
# Postgres, set DATABASE_URL accordingly (and install the appropriate driver).
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "mysql+pymysql://user:password@localhost:3306/ai_class_whisperer",
)

# Try to create the SQLAlchemy engine using the configured DATABASE_URL.
# If the DB driver (for example psycopg2 for Postgres) is not installed,
# fall back to a local SQLite DB for developer convenience and avoid crashing
# the whole app during startup. The user can install `psycopg2-binary`
# in their virtualenv to use Postgres locally.
def _make_engine(url: str):
    """Create an SQLAlchemy engine. For sqlite, pass connect_args.
    """
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False})
    return create_engine(url)

engine = None
try:
    engine = _make_engine(DATABASE_URL)
except ModuleNotFoundError as e:
    # DB driver missing; fall back to sqlite and log instructions.
    driver_hint = "pymysql (for MySQL) or psycopg2-binary (for Postgres)"
    if "mysql" in DATABASE_URL:
        driver_hint = "pymysql (install with `pip install pymysql`)"
    elif "postgres" in DATABASE_URL or "postgresql" in DATABASE_URL:
        driver_hint = "psycopg2-binary (install with `pip install psycopg2-binary`)"

    logger.warning(
        "Database driver missing: %s. Falling back to a local SQLite database for development.\n"
        "To use the configured DB URL, install the appropriate driver: %s",
        e,
        driver_hint,
    )

    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./ai_class_whisperer.db")
    engine = _make_engine(DATABASE_URL)
else:
    # We created an engine for the configured DB. Try opening a short-lived
    # connection to detect authentication/connection problems early. If that
    # fails (bad credentials / server unreachable), fall back to a local
    # SQLite file-based DB to keep the dev server runnable.
    try:
        conn = engine.connect()
        conn.close()
    except Exception as e:
        logger.warning(
            "Could not connect to configured DATABASE_URL (%s): %s\nFalling back to local SQLite for development.",
            DATABASE_URL,
            e,
        )
        DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./ai_class_whisperer.db")
        engine = _make_engine(DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Note(Base):
    __tablename__ = "notes"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(256), nullable=False)
    subject = Column(String(128), nullable=True)
    uploader = Column(String(128), nullable=True)
    filename = Column(String(256), nullable=False)
    text = Column(Text, nullable=True)
    refined_text = Column(Text, nullable=True)
    is_handwritten = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

# To create tables, run: Base.metadata.create_all(bind=engine)
