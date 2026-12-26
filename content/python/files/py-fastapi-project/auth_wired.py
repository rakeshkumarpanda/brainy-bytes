# 1.1 A real FastAPI project: layout, settings, lifespan, errors and auth
# Example "auth_wired" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Wiring the login from chapter 6.1 into a project: one deps module, router level checks, typed aliases.
# pip install "fastapi[standard]" httpx pyjwt
import asyncio
import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated

import httpx
import jwt
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Security
from fastapi.security import OAuth2PasswordBearer, SecurityScopes
from pydantic import BaseModel

SECRET = secrets.token_urlsafe(32)                           # in the project: settings.secret_key.get_secret_value()


# ---------- app/core/security.py: the token check, written once (taught in chapter 6.1) ----------
class User(BaseModel):
    name: str
    scopes: list[str]


oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/token", scopes={"books:write": "Add books", "admin": "Admin"})


def make_token(name, scopes):
    exp = datetime.now(timezone.utc) + timedelta(minutes=15)
    return jwt.encode({"sub": name, "scope": " ".join(scopes), "exp": exp}, SECRET, algorithm="HS256")


def current_user(needed: SecurityScopes, token: Annotated[str, Depends(oauth2)]) -> User:
    try:
        claims = jwt.decode(token, SECRET, algorithms=["HS256"])
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})
    user = User(name=claims["sub"], scopes=claims["scope"].split())
    missing = [s for s in needed.scopes if s not in user.scopes]
    if missing:
        raise HTTPException(403, f"Missing scope {missing[0]}")
    return user


# ---------- app/api/deps.py: short names the routers use ----------
CurrentUser = Annotated[User, Security(current_user)]                          # any logged in user
Writer = Annotated[User, Security(current_user, scopes=["books:write"])]        # needs books:write


# ---------- app/api/routers/*.py ----------
public = APIRouter(prefix="/books", tags=["books"])
mine = APIRouter(prefix="/me", tags=["me"])
admin = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Security(current_user, scopes=["admin"])])
SHELF = {1: {"title": "Dune", "owner": "ann"}}


@public.get("/{book_id}")
def read_book(book_id: int):                                  # no login needed
    return SHELF[book_id]


@public.post("", status_code=201)
def add_book(title: str, user: Writer):
    SHELF[len(SHELF) + 1] = {"title": title, "owner": user.name}
    return {"id": len(SHELF), "owner": user.name}


@mine.get("/books")
def my_books(user: CurrentUser):
    return [b["title"] for b in SHELF.values() if b["owner"] == user.name]


@admin.get("/stats")                                          # the router already checked the admin scope
def stats():
    return {"books": len(SHELF)}


def create_app() -> FastAPI:
    app = FastAPI()
    for router in (public, mine, admin):
        app.include_router(router)
    return app


async def main():
    app = create_app()
    ann = {"Authorization": "Bearer " + make_token("ann", ["books:write"])}
    boss = {"Authorization": "Bearer " + make_token("boss", ["admin"])}
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        for label, method, url, headers in [
            ("anyone reads a book", "GET", "/books/1", {}),
            ("no token, add a book", "POST", "/books?title=Emma", {}),
            ("ann adds a book", "POST", "/books?title=Emma", ann),
            ("ann lists her books", "GET", "/me/books", ann),
            ("ann asks for admin stats", "GET", "/admin/stats", ann),
            ("boss asks for admin stats", "GET", "/admin/stats", boss),
        ]:
            r = await c.request(method, url, headers=headers)
            print(f"{label:27} {r.status_code} {r.json()}")

        # in tests: skip the token entirely and pretend to be someone
        app.dependency_overrides[current_user] = lambda: User(name="tester", scopes=["admin"])
        print(f"{'test override, no token':27}", (await c.get("/admin/stats")).status_code)
        app.dependency_overrides.clear()
    schemes = app.openapi()["components"]["securitySchemes"]
    print("the docs show one login for every protected route:", list(schemes))


asyncio.run(main())
