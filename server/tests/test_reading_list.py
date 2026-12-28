"""The reading list (#889, ADR 0060): saving a web page, what is kept of it, and the token
that can only save."""

import json
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest
from fastapi import FastAPI
from pycrdt import Doc, Map, Text, XmlFragment

from tests.conftest import Account, MakeAccount
from tests.test_reviews import _change
from trameo.access.scope import cap_role
from trameo.api.reading_list import (
    CONNECTION_TTL,
    MAX_PENDING,
    ReadingConnections,
    SavedFiles,
    clean_url,
    image_type,
    without_sources,
)
from trameo.api.v1.reading_list import code_limiter, collect_limiter, start_limiter
from trameo.blocks import fragment_to_json
from trameo.documents.tree import PAGES, PageNode, read_tree
from trameo.identity.credentials import token_hash
from trameo.transfer.markdown_in import Options, convert
from trameo.workspaces.service import root_doc_id

LIST = "/api/v1/reading-list"
CONNECTIONS = f"{LIST}/connections"
ADDON = {"Origin": "moz-extension://6f1c0a5e-0000-4000-8000-000000000000"}
PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x07\x00\x00\x00\x05\x08\x06\x00\x00\x00"
    + b"\x00" * 40
)


@pytest.fixture(autouse=True)
def _no_limits() -> None:
    for limiter in (start_limiter, collect_limiter, code_limiter):
        limiter._hits.clear()


# --- Without a database ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("given", "kept"),
    [
        ("https://Example.org", "https://example.org/"),
        ("https://example.org:443/a?b=c#part", "https://example.org/a?b=c"),
        ("http://example.org:8080/a", "http://example.org:8080/a"),
        ("https://ana:secret@example.org/a", "https://example.org/a"),
        ("https://example.org/#/article/1", "https://example.org/#/article/1"),
        ("https://[::1]:8000/", "https://[::1]:8000/"),
    ],
)
def test_addresses_are_kept_in_one_form(given: str, kept: str) -> None:
    assert clean_url(given) == kept


@pytest.mark.parametrize(
    "given",
    [
        "javascript:alert(1)",
        "file:///etc/passwd",
        "data:text/html,x",
        "about:reader?url=x",
        "example.org",
        "https://",
        "https://example.org:x/",
        "https://exam\nple.org/",
        "https:\\\\example.org",
        "https://example.org/" + "a" * 4000,
    ],
)
def test_other_addresses_are_refused(given: str) -> None:
    assert clean_url(given) is None


def test_images_are_known_by_their_content() -> None:
    assert image_type(PNG) == "image/png"
    assert image_type(b"\x00\x00\x00\x20ftypavif") == "image/avif"
    assert image_type(b"<svg xmlns='http://www.w3.org/2000/svg' onload='alert(1)'/>") is None
    assert image_type(b"<html>") is None
    assert image_type(b"") is None


def test_waiting_connections_expire_and_are_bounded(monkeypatch: pytest.MonkeyPatch) -> None:
    now = [1000.0]
    monkeypatch.setattr("trameo.api.reading_list.time.monotonic", lambda: now[0])
    connections = ReadingConnections()
    started = connections.start("Add-on")
    assert started is not None
    secret, connection = started
    assert connections.by_code(connection.code.lower()) is connection
    for _ in range(MAX_PENDING - 1):
        assert connections.start("Other") is not None
    assert connections.start("One too many") is None
    now[0] += CONNECTION_TTL
    assert connections.by_code(connection.code) is None
    assert connections.by_secret(secret) is None
    assert connections.start("Again") is not None


def test_an_item_moved_or_in_the_trash_is_not_in_the_list() -> None:
    doc: Doc[Any] = Doc()
    keys = {"savedUrl": "https://example.org/", "savedAt": 5.0, "readAt": None}
    with doc.transaction():
        pages = doc.get(PAGES, type=Map)
        pages[str(uuid4())] = Map({"title": Text("item"), "parent": None, **keys})
        pages[str(uuid4())] = Map({"title": Text("moved"), "parent": str(uuid4()), **keys})
        pages[str(uuid4())] = Map(
            {"title": Text("trashed"), "parent": None, "trashedAt": 6.0, **keys}
        )
        pages[str(uuid4())] = Map({"title": Text("no date"), "savedUrl": "https://example.org/"})
        pages[str(uuid4())] = Map({"title": Text("no address"), "savedAt": 5.0, "savedUrl": 3})
    assert [n.title for n in read_tree(doc) if n.reading] == ["item"]


def test_a_text_too_long_to_be_laid_out_is_kept_as_it_is() -> None:
    """A long table, as many blocks as cells: it was dropped with the text around (#962)."""
    row = "| " + " | ".join("x" * 10) + " |"
    text = "\n".join(["Before.", "", row, "|" + " --- |" * 10, *[row] * 5_600, "", "After."])
    outcome = convert(text, SavedFiles({}), Options(origin="web"))
    [block] = without_sources(outcome.doc["content"])
    assert block["type"] == "codeBlock"
    assert block["content"] == [{"type": "text", "text": text}]


def test_online_images_become_links() -> None:
    text = "![A \\[b\\](c)](https://example.org/a.png)\n\n![](https://example.org/b.png)"
    outcome = convert(text, SavedFiles({}), Options(origin="web"))
    assert [block["type"] for block in outcome.doc["content"]] == ["importedBlock"] * 2
    links = [
        (node["text"], node["marks"][0]["attrs"]["href"])
        for block in without_sources(outcome.doc["content"])
        for node in block.get("content", [])
    ]
    assert links == [
        ("A [b](c)", "https://example.org/a.png"),
        ("https://example.org/b.png", "https://example.org/b.png"),
    ]


# --- Saving ------------------------------------------------------------------------------


async def _items(app: FastAPI, account: Account) -> list[PageNode]:
    root = await app.state.services.load_doc(root_doc_id(UUID(account.workspace_id)))
    return [n for n in read_tree(root) if n.reading]


@pytest.mark.db
async def test_a_page_is_saved_once_with_its_text_and_images(
    app: FastAPI, client: httpx.AsyncClient, alice: Account
) -> None:
    sent = await client.post(f"{LIST}/images?name=photo.png", headers=alice.headers, content=PNG)
    assert sent.status_code == 201, sent.text
    image = sent.json()["id"]
    body = {
        "url": "https://ana:secret@example.org/article#top",
        "title": "  An\n article ",
        "markdown": (
            f"# Heading\n\nSome **text**.\n\n![A photo](images/{image})\n\n"
            f"![Not sent](images/{uuid4()})\n\n[trap](javascript:alert(1))\n\n"
            "<script>alert(1)</script>\n\n> <iframe src='https://evil.example'></iframe>\n\n"
            "![Too large](https://example.org/large.png)\n"
        ),
    }
    saved = await client.post(LIST, headers=alice.headers, json=body)
    assert saved.status_code == 201, saved.text
    page_id = saved.json()["id"]
    [item] = await _items(app, alice)
    assert (str(item.id), item.title) == (page_id, "An article")
    assert item.saved_url == "https://example.org/article"

    page = await app.state.services.load_doc(page_id)
    xml = str(page.get("content", type=XmlFragment))
    assert "https://example.org/article" in xml
    assert "secret" not in xml
    assert image in xml
    assert 'naturalWidth="7' in xml
    assert "Some" in xml
    # A link that would run a script is text; HTML is not kept, even as a source to read.
    content = json.dumps(fragment_to_json(page.get("content", type=XmlFragment)))
    assert '"href": "javascript' not in content
    assert "importedBlock" not in content
    assert "<script" not in content
    assert "iframe" not in content
    # An image that was not sent is a link.
    assert '"href": "https://example.org/large.png"' in content
    await app.state.services.projector.flush()
    listed = await app.state.services.documents.get_page(UUID(page_id))
    assert listed is not None
    assert listed.saved_at is not None

    # Read, then saved again: the same item, to read, its content as it was.
    def read(doc: Doc[Any]) -> None:
        doc.get(PAGES, type=Map)[page_id]["readAt"] = 5.0

    await _change(app.state.services, root_doc_id(UUID(alice.workspace_id)), read)
    again = await client.post(
        LIST, headers=alice.headers, json={**body, "url": "https://EXAMPLE.org/article"}
    )
    assert (again.status_code, again.json()) == (200, {"id": page_id, "created": False})
    root = await app.state.services.load_doc(root_doc_id(UUID(alice.workspace_id)))
    entry = root.get(PAGES, type=Map)[page_id]
    assert entry["readAt"] is None
    assert entry["savedAt"] >= item.saved_at_ms
    assert len(await _items(app, alice)) == 1


@pytest.mark.db
async def test_an_address_in_the_trash_is_saved_anew(
    app: FastAPI, client: httpx.AsyncClient, alice: Account
) -> None:
    body = {"url": "https://example.org/trashed"}
    first = (await client.post(LIST, headers=alice.headers, json=body)).json()["id"]

    def trash(doc: Doc[Any]) -> None:
        doc.get(PAGES, type=Map)[first]["trashedAt"] = 5.0

    await _change(app.state.services, root_doc_id(UUID(alice.workspace_id)), trash)
    second = await client.post(LIST, headers=alice.headers, json=body)
    assert second.status_code == 201
    [item] = [i for i in await _items(app, alice) if i.saved_url == body["url"]]
    # Without a title, the site names it.
    assert item.title == "example.org"


@pytest.mark.db
async def test_what_cannot_be_saved_is_refused(client: httpx.AsyncClient, alice: Account) -> None:
    refused = await client.post(LIST, headers=alice.headers, json={"url": "file:///etc/passwd"})
    assert (refused.status_code, refused.json()["code"]) == (422, "not_a_web_address")
    svg = await client.post(f"{LIST}/images", headers=alice.headers, content=b"<svg/>")
    assert (svg.status_code, svg.json()["code"]) == (422, "not_an_image")
    many = "".join(f"![](images/{uuid4()})" for _ in range(101))
    refused = await client.post(
        LIST, headers=alice.headers, json={"url": "https://example.org", "markdown": many}
    )
    assert refused.json()["code"] == "too_many_images"
    assert (await client.post(LIST, json={"url": "https://example.org"})).status_code == 401


@pytest.mark.db
async def test_an_image_of_another_account_is_not_shown(
    app: FastAPI, client: httpx.AsyncClient, alice: Account, make_account: MakeAccount
) -> None:
    bob = await make_account()
    other = (await client.post(f"{LIST}/images", headers=bob.headers, content=PNG)).json()["id"]
    saved = await client.post(
        LIST,
        headers=alice.headers,
        json={"url": "https://example.org/other", "markdown": f"![x](images/{other})"},
    )
    page = await app.state.services.load_doc(saved.json()["id"])
    assert other not in str(page.get("content", type=XmlFragment))


@pytest.mark.db
async def test_items_are_left_out_of_the_cleanup(
    app: FastAPI, client: httpx.AsyncClient, alice: Account
) -> None:
    for n in range(2):
        await client.post(
            LIST,
            headers=alice.headers,
            json={"url": f"https://example.org/same/{n}", "title": "Same title, twice"},
        )
    await app.state.services.projector.flush()
    found = await client.get(
        f"/api/v1/workspaces/{alice.workspace_id}/cleanup", headers=alice.headers
    )
    assert found.status_code == 200, found.text
    assert "Same title, twice" not in found.text


# --- Connecting a client -----------------------------------------------------------------


async def _connect(client: httpx.AsyncClient, account: Account, name: str = "Add-on") -> str:
    started = await client.post(CONNECTIONS, headers=ADDON, json={"name": name})
    assert started.status_code == 201, started.text
    ask = started.json()
    assert ask["path"] == f"/connect?code={ask['code']}"
    collect = {"secret": ask["secret"]}
    waiting = await client.post(f"{CONNECTIONS}/collect", headers=ADDON, json=collect)
    assert waiting.json() == {"state": "pending", "token": None}
    shown = await client.get(f"{CONNECTIONS}/{ask['code']}", headers=account.headers)
    assert shown.json() == {"name": name, "code": ask["code"]}
    allowed = await client.post(
        f"{CONNECTIONS}/{ask['code']}", headers=account.headers, json={"allow": True}
    )
    assert allowed.status_code == 204, allowed.text
    given = await client.post(f"{CONNECTIONS}/collect", headers=ADDON, json=collect)
    assert given.json()["state"] == "allowed"
    # Given once.
    again = await client.post(f"{CONNECTIONS}/collect", headers=ADDON, json=collect)
    assert again.json() == {"state": "expired", "token": None}
    return str(given.json()["token"])


@pytest.mark.db
async def test_a_connected_client_only_saves(
    app: FastAPI, client: httpx.AsyncClient, alice: Account
) -> None:
    token = await _connect(client, alice, "Firefox add-on")
    bearer = {"Authorization": f"Bearer {token}", **ADDON}
    saved = await client.post(LIST, headers=bearer, json={"url": "https://example.org/by-token"})
    assert saved.status_code == 201, saved.text
    page_id = saved.json()["id"]
    assert (await client.post(f"{LIST}/images", headers=bearer, content=PNG)).status_code == 201

    # Every other route of the API refuses it, whatever the route asks for.
    ids = {"page_id": page_id, "workspace_id": alice.workspace_id}
    checked = 0
    for path, methods in app.openapi()["paths"].items():
        for method in methods:
            route = (method.upper(), path)
            if route in {("POST", LIST), ("POST", f"{LIST}/images")} or path.endswith(
                "/auth/device"
            ):
                continue
            url = path
            for part in path.split("{")[1:]:
                name = part.split("}")[0]
                url = url.replace(f"{{{name}}}", ids.get(name, str(uuid4())))
            response = await client.request(method.upper(), url, headers=bearer)
            if response.status_code < 400:
                # Open to all: the health of the server, its description, the connections.
                anonymous = await client.request(method.upper(), url, headers=ADDON)
                assert anonymous.status_code == response.status_code, route
            assert alice.email not in response.text, route
            checked += 1
    assert checked > 150
    page = await client.get(f"/api/v1/pages/{page_id}", headers=bearer)
    assert (page.status_code, page.json()["code"]) == (403, "token_for_saving")
    mcp = await client.post("/api/mcp", headers=bearer, json={"jsonrpc": "2.0", "id": 1})
    assert mcp.status_code == 401

    # Listed in the account's settings, and revoked there.
    [listed] = [
        t
        for t in (await client.get("/api/v1/me/tokens", headers=alice.headers)).json()
        if t["name"] == "Firefox add-on"
    ]
    assert listed["access"] == "save"
    revoked = await client.delete(f"/api/v1/me/tokens/{listed['id']}", headers=alice.headers)
    assert revoked.status_code == 204
    after = await client.post(LIST, headers=bearer, json={"url": "https://example.org/late"})
    assert (after.status_code, after.json()["code"]) == (401, "token_invalid")


@pytest.mark.db
async def test_a_saving_token_opens_no_sync(
    app: FastAPI, client: httpx.AsyncClient, alice: Account
) -> None:
    token = await _connect(client, alice)
    services = app.state.services
    assert await services.tokens.resolve_digest(token_hash(token)) is None
    assert await services.tokens.resolve(token) is None
    found = await services.tokens.resolve(token, saving=True)
    assert found is not None
    assert cap_role(found.user.id, UUID(alice.workspace_id), "owner", found.token) is None


@pytest.mark.db
async def test_a_client_disconnects_itself(client: httpx.AsyncClient, alice: Account) -> None:
    bearer = {"Authorization": f"Bearer {await _connect(client, alice)}", **ADDON}
    assert (await client.delete("/api/v1/auth/device", headers=bearer)).status_code == 204
    after = await client.post(LIST, headers=bearer, json={"url": "https://example.org"})
    assert after.status_code == 401


@pytest.mark.db
async def test_a_connection_needs_the_consent_of_a_session(
    client: httpx.AsyncClient, alice: Account
) -> None:
    ask = (await client.post(CONNECTIONS, headers=ADDON, json={"name": "Add-on"})).json()
    url = f"{CONNECTIONS}/{ask['code']}"
    assert (await client.get(url)).status_code == 401
    assert (await client.post(url, json={"allow": True})).status_code == 401
    # Another site cannot answer for the person, nor start with their cookie.
    forged = {**alice.headers, "Origin": "https://evil.example"}
    assert (await client.post(url, headers=forged, json={"allow": True})).status_code == 403
    assert (await client.post(CONNECTIONS, headers=forged, json={"name": "x"})).status_code == 403
    # Nor can a token.
    made = await client.post(
        "/api/v1/me/tokens", headers=alice.headers, json={"name": "script", "access": "write"}
    )
    bearer = {"Authorization": f"Bearer {made.json()['token']}"}
    refused = await client.post(url, headers=bearer, json={"allow": True})
    assert refused.json()["code"] == "session_required"
    # A token that only saves is not asked for with the others.
    asked = await client.post(
        "/api/v1/me/tokens", headers=alice.headers, json={"name": "script", "access": "save"}
    )
    assert asked.status_code == 422

    refused = await client.post(url, headers=alice.headers, json={"allow": False})
    assert refused.status_code == 204
    # Answered once.
    assert (await client.post(url, headers=alice.headers, json={"allow": True})).status_code == 404
    collected = await client.post(
        f"{CONNECTIONS}/collect", headers=ADDON, json={"secret": ask["secret"]}
    )
    assert collected.json() == {"state": "refused", "token": None}


@pytest.mark.db
async def test_nothing_is_given_once_the_session_has_ended(
    app: FastAPI, client: httpx.AsyncClient, make_account: Any
) -> None:
    bob: Account = await make_account()
    ask = (await client.post(CONNECTIONS, headers=ADDON, json={"name": "Add-on"})).json()
    await client.post(f"{CONNECTIONS}/{ask['code']}", headers=bob.headers, json={"allow": True})
    await client.post("/api/v1/auth/logout", headers=bob.headers)
    collected = await client.post(
        f"{CONNECTIONS}/collect", headers=ADDON, json={"secret": ask["secret"]}
    )
    assert collected.json() == {"state": "expired", "token": None}


@pytest.mark.db
async def test_requests_to_connect_are_limited(client: httpx.AsyncClient) -> None:
    codes = [
        (await client.post(CONNECTIONS, headers=ADDON, json={"name": "x"})).status_code
        for _ in range(21)
    ]
    assert codes == [201] * 20 + [429]


@pytest.mark.db
async def test_the_addresses_of_one_host_count_together(app: FastAPI) -> None:
    answers = []
    for i in range(1, 22):
        host = f"2001:db8:0:1::{i:x}" if i < 21 else "2001:db8:0:1:ffff::1"
        transport = httpx.ASGITransport(app=app, client=(host, 4000))
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as one:
            asked = await one.post(CONNECTIONS, headers=ADDON, json={"name": "x"})
            answers.append(asked.status_code)
    assert answers == [201] * 20 + [429]
