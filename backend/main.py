"""CEDT Lost & Found API: the entry point that puts every piece together.

Run it with:  uvicorn main:app --reload
Then open:    http://127.0.0.1:8000/docs
"""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

import config
from database import Base, engine, get_db
from routers import auth, claims, posts


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once when the server starts: create missing tables and folders.
    Base.metadata.create_all(engine)
    (config.UPLOAD_DIR / "posts").mkdir(parents=True, exist_ok=True)
    (config.UPLOAD_DIR / "proofs").mkdir(parents=True, exist_ok=True)
    yield


app = FastAPI(
    title="CEDT Lost & Found API",
    description="Report lost and found items around CEDT, Chulalongkorn University, "
    "and get them back to their owners safely.",
    version="1.0.0",
    lifespan=lifespan,
)

# Let the React app (a different address) call this API from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(posts.router)
app.include_router(claims.router)
app.include_router(claims.me_router)

# Post photos are public. Proof photos are NOT mounted here: they go through
# GET /claims/{id}/photo, which checks who is asking.
(config.UPLOAD_DIR / "posts").mkdir(parents=True, exist_ok=True)
app.mount("/uploads/posts", StaticFiles(directory=config.UPLOAD_DIR / "posts"), name="post-photos")


@app.get("/", tags=["status"])
def home():
    return {"message": "Hello from CEDT Lost & Found", "docs": "/docs"}


@app.get("/health", tags=["status"])
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))  # also checks the database is reachable
    return {"status": "ok"}
