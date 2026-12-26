# 1.3 Testing a FastAPI service on a real database
# Example "test_fakes" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# Replacing what a test must not touch: a payment service with httpx.MockTransport, a clock and the current user
# with dependency_overrides. pip install "fastapi[standard]" httpx pytest pytest-asyncio
import os
import subprocess
import sys
import tempfile

APP = '''
from datetime import UTC, datetime
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException


async def pay_http():
    async with httpx.AsyncClient(base_url="https://pay.example.com", timeout=2) as client:
        yield client


def now() -> datetime:
    return datetime.now(UTC)


async def current_user(authorization: Annotated[str, Header()] = "") -> dict:
    if authorization != "Bearer valid-token":          # stands for the token check of chapter 1.1
        raise HTTPException(401, "Not logged in")
    return {"name": "ann", "role": "customer"}


User = Annotated[dict, Depends(current_user)]
app = FastAPI()


@app.post("/orders/{order_id}/pay")
async def pay(order_id: int, user: User, http: Annotated[httpx.AsyncClient, Depends(pay_http)],
              at: Annotated[datetime, Depends(now)]):
    if at.hour == 3:
        raise HTTPException(503, "Closed for the nightly check")
    try:
        r = await http.post("/charges", json={"order": order_id, "cents": 1200},
                            headers={"Idempotency-Key": f"order-{order_id}"})
    except httpx.TimeoutException:
        raise HTTPException(504, "The payment service did not answer")
    if r.status_code == 402:
        raise HTTPException(402, "Card declined")
    r.raise_for_status()
    return {"paid": True, "charge": r.json()["id"]}


@app.delete("/orders/{order_id}")
async def cancel(order_id: int, user: User):
    if user["role"] != "admin":
        raise HTTPException(403, "Admins only")
    return {"cancelled": order_id}
'''
CONFTEST = '''
from datetime import UTC, datetime

import httpx
import pytest
import app as appmod

app = appmod.app


class FakePay:
    """Answers like the payment service and keeps every request it got."""
    def __init__(self):
        self.requests = []
        self.answer = httpx.Response(201, json={"id": "ch_1"})

    def __call__(self, request):
        self.requests.append(request)
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


@pytest.fixture
def pay():
    return FakePay()


@pytest.fixture
async def anonymous(pay):
    async def fake_http():
        async with httpx.AsyncClient(base_url="https://pay.example.com", transport=httpx.MockTransport(pay)) as c:
            yield c
    app.dependency_overrides[appmod.pay_http] = fake_http
    app.dependency_overrides[appmod.now] = lambda: datetime(2026, 5, 4, 12, 0, tzinfo=UTC)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()                   # or the next test inherits the fakes


@pytest.fixture
def login():
    def as_role(role):
        app.dependency_overrides[appmod.current_user] = lambda: {"name": "test", "role": role}
    return as_role
'''
TESTS = '''
import json
from datetime import UTC, datetime

import httpx
import app as appmod


async def test_pay_sends_the_right_request(anonymous, login, pay):
    login("customer")
    r = await anonymous.post("/orders/7/pay")
    assert r.json() == {"paid": True, "charge": "ch_1"}
    sent = pay.requests[0]
    assert sent.url == "https://pay.example.com/charges"
    assert json.loads(sent.content) == {"order": 7, "cents": 1200}
    assert sent.headers["Idempotency-Key"] == "order-7"


async def test_declined_card(anonymous, login, pay):
    login("customer")
    pay.answer = httpx.Response(402)
    assert (await anonymous.post("/orders/7/pay")).status_code == 402


async def test_payment_service_is_silent(anonymous, login, pay):
    login("customer")
    pay.answer = httpx.ReadTimeout("no answer")
    assert (await anonymous.post("/orders/7/pay")).status_code == 504


async def test_closed_at_three(anonymous, login, pay):
    login("customer")
    appmod.app.dependency_overrides[appmod.now] = lambda: datetime(2026, 5, 4, 3, 30, tzinfo=UTC)
    assert (await anonymous.post("/orders/7/pay")).status_code == 503
    assert pay.requests == []


async def test_roles(anonymous, login):
    login("customer")
    assert (await anonymous.delete("/orders/7")).status_code == 403
    login("admin")
    assert (await anonymous.delete("/orders/7")).status_code == 200


async def test_the_real_login_check(anonymous):        # no login() here: the real function runs
    assert (await anonymous.delete("/orders/7")).status_code == 401
    r = await anonymous.delete("/orders/7", headers={"Authorization": "Bearer valid-token"})
    assert r.status_code == 403
'''
INI = "[pytest]\nasyncio_mode = auto\n"
folder = tempfile.mkdtemp()
for name, body in {"app.py": APP, "conftest.py": CONFTEST, "test_pay.py": TESTS, "pytest.ini": INI}.items():
    with open(os.path.join(folder, name), "w") as f:
        f.write(body)
r = subprocess.run([sys.executable, "-m", "pytest", "-v", "-p", "no:cacheprovider", "--tb=short"], cwd=folder,
                   capture_output=True, text=True)
for line in r.stdout.splitlines():
    if ("::" in line and "[" in line) or (line.startswith("E  ") and "Error" in line) or " passed" in line or " failed" in line:
        print(line.split(" [")[0].split(" in 0.")[0].strip("= "))
