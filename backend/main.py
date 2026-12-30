"""CEDT Lost & Found API: the entry point that puts every piece together.

Run it with:  uvicorn main:app --reload
Then open:    http://127.0.0.1:8000/docs
"""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

import config
from database import get_db
from migrate import upgrade_database
from routers import auth, claims, posts
from storage import read_image


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Runs once when the server starts: bring the tables up to date
    # with the migrations in migrations/versions (see migrate.py).
    if config.RUN_MIGRATIONS:
        upgrade_database()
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

@app.middleware("http")
async def security_headers(request, call_next):
    """Safe defaults on every API answer (checked by tests/test_headers.py)."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("X-Frame-Options", "DENY")
    # The API only returns JSON and images, never pages, so it needs nothing else.
    # /docs is the exception: it loads its page scripts from a CDN.
    if not request.url.path.startswith(("/docs", "/redoc", "/openapi.json")):
        response.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
    return response


app.include_router(auth.router)
app.include_router(posts.router)
app.include_router(claims.router)
app.include_router(claims.me_router)



@app.get("/photos/posts/{name}", tags=["photos"], response_class=Response)
def post_photo(name: str, db: Session = Depends(get_db)):
    """Post photos are public. Proof photos are NOT served here: they go through
    GET /claims/{id}/photo, which checks who is asking."""
    data = read_image(db, f"posts/{name}")
    if data is None:
        raise HTTPException(404, "Photo not found")
    # The name is random and never reused, so browsers may cache it forever.
    return Response(data, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=31536000, immutable"})


@app.get("/", tags=["status"])
def home():
    return {"message": "Hello from CEDT Lost & Found", "docs": "/docs"}


@app.get("/health", tags=["status"])
def health():
    # Render calls this every few seconds. It must not touch the database: that
    # keeps Neon awake all day and uses up its free monthly compute hours.
    return {"status": "ok"}
