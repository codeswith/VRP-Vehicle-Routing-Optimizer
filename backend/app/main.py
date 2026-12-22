from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, text

from .api import auth, datasets, runs, studio
from .config import get_settings
from .db import Base, SessionLocal, engine
from .models import Run, SensitivityJob, User
from .security import hash_password
from .services import graph_store, llm, rag

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("vrp")


@asynccontextmanager
async def lifespan(_: FastAPI):
    s = get_settings()
    if s.jwt_secret.startswith("dev-only"):
        log.warning("JWT_SECRET is the development default - set a real secret before sharing this deployment.")
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        # a restart kills in-flight jobs; don't leave them "running" forever
        for model in (Run, SensitivityJob):
            for row in db.scalars(select(model).where(model.status.in_(("queued", "running")))):
                row.status, row.error = "failed", "Interrupted by a server restart - please run again."
        if not db.scalar(select(User).where(User.email == s.admin_email.lower())):
            db.add(User(email=s.admin_email.lower(), name="Administrator", password_hash=hash_password(s.admin_password)))
        db.commit()
        log.info("Knowledge base: %d chunks", rag.ingest_kb(db))
    try:
        graph_store.init_schema()
        log.info("Neo4j connected")
    except Exception as e:  # noqa: BLE001
        log.warning("Neo4j unavailable at startup (%s) - graph features degrade to Postgres fallback", e)
    yield


app = FastAPI(title="VRP API", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in get_settings().cors_origins.split(",")],
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
for r in (auth.router, datasets.router, runs.router, studio.router):
    app.include_router(r)


@app.get("/api/health")
def health():
    pg = True
    try:
        with engine.connect() as c:
            c.execute(text("select 1"))
    except Exception:  # noqa: BLE001
        pg = False
    return {"status": "ok" if pg else "degraded", "postgres": pg, "neo4j": graph_store.available(), "llm": llm.status()}
