from sqlmodel import Session, create_engine

from app.config import DATABASE_URL


def normalize_db_url(url: str) -> str:
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


engine = create_engine(normalize_db_url(DATABASE_URL))


def get_session():
    with Session(engine) as session:
        yield session
