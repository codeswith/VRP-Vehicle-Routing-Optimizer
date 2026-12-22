from __future__ import annotations

import json
from typing import Any, Iterator

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import SessionLocal, get_db
from ..models import ChatMessage, ChatSession, Run, User
from ..security import current_user
from ..services import llm, rag

router = APIRouter(prefix="/api/studio", tags=["ai-studio"])


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: int | None = None
    dataset_id: int | None = None
    run_id: int | None = None


@router.get("/status")
def status(_: User = Depends(current_user)):
    return llm.status()


@router.get("/suggestions")
def suggestions(run_id: int | None = None, _: User = Depends(current_user)):
    base = ["How is vehicle routing optimised here, and what is a time window?",
            "What do the utilisation and late-stop metrics mean?"]
    if run_id:
        return ["Summarise how this run improved over the baseline.",
                "Which routes are least efficient and why?",
                "Which depot carries the most workload before and after?",
                "What are the biggest risks to this plan? (use the sensitivity findings)",
                "How could I reduce cost further?"] + base[:1]
    return ["How do I format my CSV?"] + base


@router.get("/sessions")
def sessions(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.scalars(select(ChatSession).where(ChatSession.user_id == user.id).order_by(ChatSession.id.desc()).limit(30))
    return [{"id": s.id, "title": s.title, "created_at": s.created_at} for s in rows]


@router.get("/sessions/{sid}")
def session_messages(sid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    s = db.get(ChatSession, sid)
    if not s or s.user_id != user.id:
        raise HTTPException(404, "Chat not found")
    msgs = db.scalars(select(ChatMessage).where(ChatMessage.session_id == sid).order_by(ChatMessage.id))
    return {"id": s.id, "title": s.title, "messages": [{"role": m.role, "content": m.content, "sources": m.sources}
                                                      for m in msgs]}


@router.delete("/sessions/{sid}", status_code=204)
def delete_session(sid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    s = db.get(ChatSession, sid)
    if not s or s.user_id != user.id:
        raise HTTPException(404, "Chat not found")
    db.delete(s)
    db.commit()


def _sse(event: str, data: Any) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.post("/chat")
def chat(body: ChatIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    if body.run_id:
        r = db.get(Run, body.run_id)
        if not r or r.user_id != user.id:
            raise HTTPException(404, "Run not found")
        body.dataset_id = body.dataset_id or r.dataset_id
    if body.session_id:
        sess = db.get(ChatSession, body.session_id)
        if not sess or sess.user_id != user.id:
            raise HTTPException(404, "Chat not found")
    else:
        sess = ChatSession(user_id=user.id, title=body.message[:60])
        db.add(sess)
        db.commit()
    history = [{"role": m.role, "content": m.content}
               for m in db.scalars(select(ChatMessage).where(ChatMessage.session_id == sess.id).order_by(ChatMessage.id))]
    chunks = rag.retrieve(db, user.id, body.message, body.dataset_id, body.run_id)
    sources = [{"n": i, "title": c["title"], "scope": c["scope"], "excerpt": c["content"][:300]}
               for i, c in enumerate(chunks, start=1)]
    db.add(ChatMessage(session_id=sess.id, role="user", content=body.message))
    db.commit()
    sid, question = sess.id, body.message

    def gen() -> Iterator[str]:
        yield _sse("meta", {"session_id": sid, "sources": sources, "mode": llm.status()["mode"]})
        parts: list[str] = []
        try:
            for t in llm.stream_answer(question, history, chunks):
                parts.append(t)
                yield _sse("delta", {"text": t})
        except llm.LLMUnavailable as e:
            if parts:
                yield _sse("delta", {"text": f"\n\n_(Generation interrupted: {e})_"})
            else:
                text = llm.extractive_answer(question, chunks)
                parts.append(text)
                yield _sse("delta", {"text": text})
        except Exception as e:  # noqa: BLE001
            msg = f"\n\n_(Something went wrong while generating: {type(e).__name__})_"
            parts.append(msg)
            yield _sse("delta", {"text": msg})
        full = "".join(parts)
        with SessionLocal() as db2:
            db2.add(ChatMessage(session_id=sid, role="assistant", content=full, sources=sources))
            db2.commit()
        yield _sse("done", {"session_id": sid})

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
