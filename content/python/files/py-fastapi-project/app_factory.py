# 1.1 A real FastAPI project: layout, settings, lifespan, errors and auth
# Example "app_factory" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# One FastAPI project, written in one file here but split into the modules a real project has.
# pip install "fastapi[standard]" httpx
import asyncio
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field


# ---------- app/schemas.py: the shapes that go in and out ----------
class BookIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    year: int = Field(ge=0, le=2100)


class BookOut(BookIn):
    id: int


# ---------- app/api/deps.py: small parts that many routers share ----------
def require_admin(x_admin_key: Annotated[str | None, Header()] = None):
    if x_admin_key != "let-me-in":                       # chapter 6.1 replaces this with a real token check
        raise HTTPException(403, "Admins only")


# ---------- app/api/routers/books.py: one router per area of the API ----------
books = APIRouter(prefix="/books", tags=["books"])
SHELF = {1: BookOut(id=1, title="Dune", year=1965)}


@books.get("", response_model=list[BookOut])
def list_books():
    return list(SHELF.values())


@books.post("", response_model=BookOut, status_code=201)
def add_book(book: BookIn):
    new = BookOut(id=max(SHELF) + 1, **book.model_dump())
    SHELF[new.id] = new
    return new


# ---------- app/api/routers/admin.py: every route here needs the admin check ----------
admin = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


@admin.delete("/books/{book_id}", status_code=204)
def remove_book(book_id: int):
    SHELF.pop(book_id, None)


# ---------- app/api/routers/health.py: outside the versioned API ----------
health = APIRouter(tags=["ops"])


@health.get("/healthz")
def healthz():
    return {"status": "ok"}


# ---------- app/main.py: the factory puts the parts together ----------
def create_app() -> FastAPI:
    app = FastAPI(title="Bookshop", version="1.0.0", max_body_size=1_000)   # bodies over 1,000 bytes get 413
    v1 = APIRouter(prefix="/api/v1")
    v1.include_router(books)
    v1.include_router(admin)
    app.include_router(v1)
    app.include_router(health)
    return app


app = create_app()
print("Routes the factory made (read from the OpenAPI schema):")
for path, ops in app.openapi()["paths"].items():
    for method, op in ops.items():
        print(f"  {method.upper():6} {path:31} {str(op["tags"]):11} {op["summary"]}")


async def main():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        for method, url, kw in [
            ("GET", "/api/v1/books", {}),
            ("POST", "/api/v1/books", {"json": {"title": "Emma", "year": 1815}}),
            ("POST", "/api/v1/books", {"json": {"title": "x" * 2000, "year": 2000}}),
            ("DELETE", "/api/v1/admin/books/1", {}),
            ("DELETE", "/api/v1/admin/books/1", {"headers": {"X-Admin-Key": "let-me-in"}}),
            ("GET", "/healthz", {}),
            ("GET", "/books", {}),
        ]:
            r = await client.request(method, url, **kw)
            body = r.text[:60] if r.content else "(empty)"
            print(f"{method:6} {url:26} {r.status_code} {body}")
    other = create_app()                                    # a second, separate app: what each test can get
    print("two apps from the factory are different objects:", other is not app)


asyncio.run(main())
