"""Appeal Kit preview website: address in, Wake County evidence out. No accounts, no cookies, no address logging.
Run: uvicorn web.app:app --no-access-log   (see web/README.md)"""

from __future__ import annotations

import os
import tempfile
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from appealkit import packet
from appealkit.service import NOT_SINGLE_FAMILY, Engine, listing
from web import view

HERE = Path(__file__).parent
MAX_ADDRESS = 200
LIMITS = {"check": 20, "pdf": 10}  # per IP per minute
SITE_LIMIT = 200  # all lookups + PDFs per minute, site-wide: bounds bulk enumeration even with many IPs
MAX_BODY = 10_000  # bytes; the only form is one short address or a REID
PROXY_HOPS = int(os.environ.get("APPEALKIT_PROXY_HOPS", "1"))  # X-Forwarded-For entries added by trusted proxies
site: deque = deque()
hits: dict[tuple[str, str], deque] = defaultdict(deque)  # shortcut: per-process memory, fine for one Space instance
templates = Jinja2Templates(directory=HERE / "templates")  # autoescape is on for .html
templates.env.globals.update(DISCLAIMER=packet.DISCLAIMER, PREVIEW_NOTE=packet.PREVIEW_NOTE, MISS_RATE_NOTE=packet.MISS_RATE_NOTE,
                             POSITION=packet.POSITION, headline=packet.headline)
templates.env.filters["money"] = packet.money
templates.env.filters["pct"] = lambda v: f"{abs(v):.1%}"
templates.env.globals.update(view=view, STEPS=view.steps(), POSITION_SHORT=view.POSITION_SHORT)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.engine = getattr(app.state, "engine", None) or Engine.from_files(os.environ.get("APPEALKIT_DATA", "data/raw"))
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    if request.method == "POST":  # reject big or multipart bodies before any parsing (uploads were spooled uncapped)
        size = request.headers.get("content-length")
        ctype = request.headers.get("content-type", "")
        if not size or int(size) > MAX_BODY or not ctype.startswith("application/x-www-form-urlencoded"):
            return Response("Request too large or wrong type.", 413, media_type="text/plain")
    r = await call_next(request)
    r.headers["Content-Security-Policy"] = "default-src 'self'"
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Referrer-Policy"] = "no-referrer"
    r.headers["Cache-Control"] = "no-store"
    return r


def client_ip(request: Request) -> str:
    """The address the trusted proxy saw: count PROXY_HOPS entries from the right of X-Forwarded-For, never the left
    (clients can write anything there). shortcut: verify PROXY_HOPS against the real header once deployed (web/README.md)."""
    chain = [x.strip() for x in request.headers.get("x-forwarded-for", "").split(",") if x.strip()]
    if len(chain) >= PROXY_HOPS > 0:
        return chain[-PROXY_HOPS]
    return request.client.host if request.client else "?"


def limited(request: Request, kind: str) -> bool:
    now = time.monotonic()
    while site and now - site[0] > 60:
        site.popleft()
    if len(site) >= SITE_LIMIT:
        return True
    q = hits[(client_ip(request), kind)]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= LIMITS[kind]:
        return True
    q.append(now)
    site.append(now)
    if len(hits) > 5000:  # drop idle clients so the table can't grow without bound
        for k in [k for k, v in hits.items() if not v or now - v[-1] > 60]:
            del hits[k]
    return False


def page(request: Request, name: str, status: int = 200, **ctx) -> HTMLResponse:
    return templates.TemplateResponse(request, name, ctx, status_code=status)


def message(request: Request, text: str, status: int = 200) -> HTMLResponse:
    return page(request, "result.html", status, kind="message", text=text)


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return page(request, "index.html")


@app.post("/check", response_class=HTMLResponse)
def check(request: Request, address: str = Form("")):
    if limited(request, "check"):
        return message(request, "Too many checks from your network. Please wait a minute and try again.", 429)
    address = address.strip()
    if not address or len(address) > MAX_ADDRESS:
        return message(request, f"Enter a Wake County address, 1 to {MAX_ADDRESS} characters.", 400)
    kind, got = request.app.state.engine.lookup(address)
    if kind == "found":
        return page(request, "result.html", kind=kind, e=got)
    if kind == "not_single_family":
        return message(request, NOT_SINGLE_FAMILY.format(address=got.ADDRESS, city=got.CITY))
    choices = [(int(r.REID), t) for r, t in zip(got.itertuples(), listing(got))]
    return page(request, "result.html", kind=kind, query=address, choices=choices)


@app.post("/packet")
def pdf(request: Request, reid: int = Form(0)):
    if limited(request, "pdf"):
        return Response("Too many requests. Please wait a minute.", 429, media_type="text/plain")
    kind, e = request.app.state.engine.lookup(str(reid)) if 0 < reid < 10**7 else ("none", None)
    if kind != "found":
        return Response("No single-family Wake County parcel with that REID.", 404, media_type="text/plain")
    with tempfile.TemporaryDirectory() as d:  # no letter: CLI-only, see docs/LEGAL.md
        packet.render_pdf(e, f"{d}/p.pdf")
        body = Path(f"{d}/p.pdf").read_bytes()
    return Response(body, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="appeal-kit-{reid}.pdf"'})
