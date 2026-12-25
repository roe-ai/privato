"""Who gets an account: anyone while sign-ups are open; while they're paused, only people who have one, and a server's first person."""

from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from privato import db, google_oauth
from privato.main import app

ADMIN = {"Authorization": "Bearer test-admin"}


class Google:
    """Google's answers. The sign-in code is the person's email."""

    def __init__(self, **_):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        pass

    async def post(self, url: str, data: dict) -> httpx.Response:
        self.email = data["code"]
        return httpx.Response(200, json={"access_token": "token"})

    async def get(self, url: str, headers: dict) -> httpx.Response:
        profile = {"sub": f"google-{self.email}", "email": self.email, "email_verified": True, "name": "Ana"}
        return httpx.Response(200, json=profile, request=httpx.Request("GET", url))


@pytest.fixture(autouse=True)
def google(monkeypatch):
    monkeypatch.setattr(google_oauth, "httpx", SimpleNamespace(AsyncClient=Google))


async def sign_in(email: str, **body) -> httpx.Response:
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test", headers=ADMIN) as c:
        url = (await c.get("/admin/auth/google?nonce=n0nce")).json()["url"]
        state = parse_qs(urlparse(url).query)["state"][0]
        return await c.post("/admin/auth/google/complete", json={"code": email, "state": state, "nonce": "n0nce", **body})


async def users(email: str) -> int:
    return len(await db.q("SELECT id FROM users WHERE email = ?", email))


@pytest.mark.parametrize("body", [{}, {"new_accounts": False}])
async def test_paused_nobody_new_gets_an_account(body):
    for _ in range(2):
        res = await sign_in("new@example.com", **body)
        assert res.status_code == 403
        assert res.json() == {"error": "signups_paused", "message": "New sign-ups are paused. If you already have an account, sign in."}
    assert await users("new@example.com") == 0


async def test_open_anyone_gets_an_account_and_keeps_it_when_paused_again():
    made = (await sign_in("ana@example.com", new_accounts=True)).json()
    assert made["created"] is True
    again = (await sign_in("ana@example.com")).json()
    assert again["created"] is False and again["id"] == made["id"]
    assert await users("ana@example.com") == 1


async def test_paused_the_first_person_on_a_server_gets_in(monkeypatch, tmp_path):
    monkeypatch.setattr(db, "_conn", db.libsql.connect(str(tmp_path / "empty.db")))
    await db.migrate()
    assert (await sign_in("me@example.com")).json()["created"] is True
    assert (await sign_in("someone@example.com")).status_code == 403
