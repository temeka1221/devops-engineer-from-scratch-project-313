from datetime import datetime

from sqlalchemy import func
from sqlmodel import Field, SQLModel

from app.config import BASE_URL


class LinkCreate(SQLModel):
    original_url: str = Field(min_length=1)
    short_name: str = Field(min_length=1)


class Link(LinkCreate, table=True):
    id: int | None = Field(default=None, primary_key=True)
    short_name: str = Field(unique=True)
    created_at: datetime | None = Field(
        default=None, sa_column_kwargs={"server_default": func.now()}
    )


class LinkPublic(SQLModel):
    id: int
    original_url: str
    short_name: str
    short_url: str


def to_public(link: Link) -> LinkPublic:
    return LinkPublic(
        id=link.id,
        original_url=link.original_url,
        short_name=link.short_name,
        short_url=f"{BASE_URL}/r/{link.short_name}",
    )
