import json
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import RedirectResponse
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.db import get_session
from app.models import Link, LinkCreate, LinkPublic, to_public

router = APIRouter()


def parse_range(value: str) -> tuple[int, int]:
    try:
        start, end = json.loads(value)
    except ValueError, TypeError:
        raise HTTPException(status_code=400, detail="Invalid range")
    if not (isinstance(start, int) and isinstance(end, int)) or not 0 <= start <= end:
        raise HTTPException(status_code=400, detail="Invalid range")
    return start, end


@router.post("/api/links", status_code=201)
def create_link(
    data: LinkCreate, session: Session = Depends(get_session)
) -> LinkPublic:
    link = Link.model_validate(data)
    session.add(link)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="Short name already exists")
    session.refresh(link)
    return to_public(link)


@router.get("/api/links/{link_id}")
def get_link(link_id: int, session: Session = Depends(get_session)) -> LinkPublic:
    link = session.get(Link, link_id)
    if link is None:
        raise HTTPException(status_code=404, detail="Link not found")
    return to_public(link)


@router.put("/api/links/{link_id}")
def update_link(
    link_id: int, data: LinkCreate, session: Session = Depends(get_session)
) -> LinkPublic:
    link = session.get(Link, link_id)
    if link is None:
        raise HTTPException(status_code=404, detail="Link not found")
    link.sqlmodel_update(data.model_dump())
    session.add(link)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="Short name already exists")
    session.refresh(link)
    return to_public(link)


@router.delete("/api/links/{link_id}", status_code=204)
def delete_link(link_id: int, session: Session = Depends(get_session)) -> None:
    link = session.get(Link, link_id)
    if link is None:
        raise HTTPException(status_code=404, detail="Link not found")
    session.delete(link)
    session.commit()


@router.get("/r/{short_name}")
def get_link_by_short_name(
    short_name: str, session: Session = Depends(get_session)
) -> RedirectResponse:
    link = session.exec(select(Link).where(Link.short_name == short_name)).first()
    if link is None:
        raise HTTPException(status_code=404, detail="Link not found")
    return RedirectResponse(link.original_url, status_code=302)


@router.get("/api/links")
def list_links(
    response: Response,
    range_: Annotated[str | None, Query(alias="range")] = None,
    session: Session = Depends(get_session),
) -> list[LinkPublic]:
    total = session.exec(select(func.count()).select_from(Link)).one()
    query = select(Link).order_by(Link.id)
    start = 0
    if range_ is not None:
        start, end = parse_range(range_)
        query = query.offset(start).limit(end - start + 1)
    links = session.exec(query).all()
    if links:
        content_range = f"links {start}-{start + len(links) - 1}/{total}"
    else:
        content_range = f"links */{total}"
    response.headers["Content-Range"] = content_range
    return [to_public(link) for link in links]
