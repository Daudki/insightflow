from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.config.database.connection import get_db
from app.models import Poll, PollOption, PollVote, Post, PostStatus, User
from app.auth.dependencies import get_current_user, get_current_user_optional
from app.config.settings import settings
from app.seo.meta_tags import generate_meta_tags
from html import escape
from datetime import datetime

router = APIRouter()


@router.get("/polls", response_class=HTMLResponse)
async def polls_list(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    polls = db.query(Poll).filter(Poll.is_closed == False).order_by(Poll.created_at.desc()).all()
    meta = generate_meta_tags(title="Polls")
    return request.app.state.templates.TemplateResponse(
        "polls/list.html",
        {
            "request": request,
            "title": f"Polls | {settings.APP_NAME}",
            "app_name": settings.APP_NAME,
            "meta": meta,
            "polls": polls,
            "current_user": current_user,
        },
    )


@router.post("/polls/create")
async def create_poll(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    form = await request.form()
    question = escape(form.get("question", "").strip())[:500]
    post_id = form.get("post_id")
    options_raw = form.get("options", "").strip()

    if not question or not options_raw:
        return RedirectResponse(url="/create-post", status_code=303)

    options_list = [o.strip() for o in options_raw.split(",") if o.strip()]
    if len(options_list) < 2:
        return RedirectResponse(url="/create-post", status_code=303)

    poll = Poll(
        post_id=int(post_id) if post_id else None,
        question=question,
    )
    db.add(poll)
    db.flush()

    for i, opt_text in enumerate(options_list):
        option = PollOption(poll_id=poll.id, text=opt_text, sort_order=i)
        db.add(option)

    db.commit()
    return RedirectResponse(url=f"/polls/{poll.id}", status_code=303)


@router.get("/polls/{poll_id}", response_class=HTMLResponse)
async def poll_detail(
    request: Request,
    poll_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
):
    poll = db.query(Poll).filter(Poll.id == poll_id).first()
    if not poll:
        raise HTTPException(status_code=404, detail="Poll not found")

    has_voted = False
    if current_user:
        has_voted = db.query(PollVote).filter(
            PollVote.poll_id == poll_id,
            PollVote.user_id == current_user.id,
        ).first() is not None

    meta = generate_meta_tags(title=f"Poll: {poll.question}")
    return request.app.state.templates.TemplateResponse(
        "polls/detail.html",
        {
            "request": request,
            "title": f"Poll | {settings.APP_NAME}",
            "app_name": settings.APP_NAME,
            "meta": meta,
            "poll": poll,
            "has_voted": has_voted,
            "current_user": current_user,
        },
    )


@router.post("/polls/{poll_id}/vote")
async def vote_poll(
    request: Request,
    poll_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    poll = db.query(Poll).filter(Poll.id == poll_id).first()
    if not poll:
        raise HTTPException(status_code=404, detail="Poll not found")

    if poll.is_closed:
        raise HTTPException(status_code=400, detail="Poll is closed")

    existing = db.query(PollVote).filter(
        PollVote.poll_id == poll_id,
        PollVote.user_id == current_user.id,
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Already voted")

    form = await request.form()
    option_id = form.get("option_id")
    if not option_id:
        return RedirectResponse(url=f"/polls/{poll_id}", status_code=303)

    option = db.query(PollOption).filter(
        PollOption.id == int(option_id),
        PollOption.poll_id == poll_id,
    ).first()
    if not option:
        raise HTTPException(status_code=404, detail="Option not found")

    vote = PollVote(
        poll_id=poll_id,
        option_id=option.id,
        user_id=current_user.id,
    )
    option.vote_count += 1
    poll.total_votes += 1
    db.add(vote)
    db.commit()

    return RedirectResponse(url=f"/polls/{poll_id}", status_code=303)
