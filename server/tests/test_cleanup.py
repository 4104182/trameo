"""Cleanup of a workspace (#114): duplicates, dead links, orphan pages, dismissing, and
merging two pages."""

import asyncio
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest
from fastapi import FastAPI
from pycrdt import Doc, Map, XmlElement, XmlFragment, XmlText
from sqlalchemy import text

from tests.conftest import Account, MakeAccount
from tests.test_page_links import _page_doc, _page_link, _paragraph, _settle, _text, _write
from trameo.api import page_merge
from trameo.blocks import fragment_to_json
from trameo.core.planned import PlannedValue
from trameo.documents.tree import CONTENT, NewItem, add_items


async def test_cleanup_lists_dismisses_and_merges(
    app: FastAPI, client: httpx.AsyncClient, admin: Account, make_account: MakeAccount
) -> None:
    app.state.services.link_projector.delay = 0.05
    shared = await client.post("/api/v1/workspaces", headers=admin.headers, json={"name": "Tri"})
    workspace_id, root_id = shared.json()["id"], shared.json()["root_doc_id"]
    bob = admin
    reader = await make_account(workspace_id, "viewer")
    hub, plan, plan2, child, lone, gone, trashed, template = (uuid4() for _ in range(8))
    root: Doc[Any] = Doc()
    add_items(
        root,
        [
            NewItem(hub, "page", "Accueil"),
            NewItem(plan, "page", "Plan  du voyage"),
            NewItem(
                plan2,
                "page",
                "plan du voyage ",
                properties=(PlannedValue("Voir", "relation", [str(hub)]),),
            ),
            NewItem(child, "page", "Sous-page", parent_id=plan2),
            NewItem(lone, "page", "Seule"),
            NewItem(trashed, "page", "Ancienne"),
            NewItem(
                template,
                "page",
                "Liens",
                properties=(PlannedValue("Lien", "relation", [str(plan2)]),),
            ),
        ],
        None,
    )
    root.get("pages", type=Map)[str(trashed)]["trashedAt"] = 1.0
    root.get("pages", type=Map)[str(template)]["parent"] = str(hub)
    await _write(app, root_id, root)
    await _write(
        app,
        str(hub),
        _page_doc(
            _paragraph(_text("Voir "), _page_link(plan, "Plan"), _page_link(plan2, "Plan 2")),
            _paragraph(_page_link(gone, "Disparue"), _page_link(trashed, "Ancienne")),
        ),
    )
    await _write(app, str(plan), _page_doc(_paragraph(_text("Premier"))))
    await _write(
        app, str(plan2), _page_doc(_paragraph(_text("Second, voir "), _text("ici", f"/p/{plan2}")))
    )
    await _write(app, str(lone), _page_doc(_paragraph(_page_link(hub, "Accueil"))))
    await _settle(app, workspace_id)

    url = f"/api/v1/workspaces/{workspace_id}/cleanup"
    assert (await client.get(url, headers=reader.headers)).status_code == 403
    found = (await client.get(url, headers=bob.headers)).json()
    [group] = found["duplicates"]
    assert {p["page_id"] for p in group["pages"]} == {str(plan), str(plan2)}
    dead = {d["target_id"]: d["target_title"] for d in found["dead_links"]}
    assert dead == {str(gone): None, str(trashed): "Ancienne"}
    # Hub is linked from Seule; Seule is linked from nobody, nor are the two plans' roots…
    orphans = {o["page"]["title"] for o in found["orphans"]}
    assert "Seule" in orphans
    assert "Accueil" not in orphans
    assert "Plan  du voyage" not in orphans

    # Dismissed: no longer listed, then listed again.
    dismissed = await client.post(
        f"{url}/dismiss", headers=bob.headers, json={"key": found["orphans"][0]["key"]}
    )
    assert dismissed.status_code == 204
    again = (await client.get(url, headers=bob.headers)).json()
    assert found["orphans"][0]["key"] not in [o["key"] for o in again["orphans"]]
    assert (
        await client.post(f"{url}/dismiss", headers=bob.headers, json={"key": "x"})
    ).status_code == 422
    # A well-formed key for an item the workspace does not list is refused too (#742).
    assert (
        await client.post(f"{url}/dismiss", headers=bob.headers, json={"key": f"orphan:{uuid4()}"})
    ).status_code == 422
    assert (await client.delete(f"{url}/dismiss", headers=bob.headers)).status_code == 204
    assert len((await client.get(url, headers=bob.headers)).json()["orphans"]) == len(
        found["orphans"]
    )

    # Merged: plan2 into plan.
    merge = f"/api/v1/pages/{plan}/merge"
    assert (
        await client.post(merge, headers=reader.headers, json={"page_id": str(plan2)})
    ).status_code == 403
    assert (
        await client.post(merge, headers=bob.headers, json={"page_id": str(plan)})
    ).status_code == 422
    # The merged page is limited to local models: the kept page takes it (#735).
    services = app.state.services
    source = await services.load_doc(root_id)
    limited: Doc[Any] = Doc()
    limited.apply_update(source.get_update())
    state = limited.get_state()
    limited.get("pages", type=Map)[str(plan2)]["aiAccess"] = "local"
    await services.hub.apply_server_update(root_id, limited.get_update(state), None)
    merged = await client.post(merge, headers=bob.headers, json={"page_id": str(plan2)})
    assert merged.status_code == 204, merged.text
    services = app.state.services
    kept = fragment_to_json((await services.load_doc(str(plan))).get(CONTENT, type=XmlFragment))
    text = repr(kept)
    assert "Premier" in text
    assert "Second" in text
    # Its link to itself now leads to the kept page.
    assert f"/p/{plan}" in text
    assert str(plan2) not in text
    hub_content = repr(
        fragment_to_json((await services.load_doc(str(hub))).get(CONTENT, type=XmlFragment))
    )
    assert str(plan2) not in hub_content
    assert str(plan) in hub_content
    tree = (await services.load_doc(root_id)).get("pages", type=Map)
    assert tree[str(plan2)].get("trashedAt") is not None
    assert tree[str(child)]["parent"] == str(plan)
    assert tree[str(plan)]["aiAccess"] == "local"
    # Relations to it lead to the kept page.
    assert str(plan2) not in repr(dict(tree[str(template)]))
    await _settle(app, workspace_id)
    after = (await client.get(url, headers=bob.headers)).json()
    assert after["duplicates"] == []


async def test_the_home_page_cannot_be_merged_away(
    app: FastAPI, client: httpx.AsyncClient, admin: Account
) -> None:
    """#720: a merge (write-level) must not move the home role by trashing the home page;
    merging another page into the home is fine."""
    shared = await client.post("/api/v1/workspaces", headers=admin.headers, json={"name": "Hm"})
    workspace_id, root_id = shared.json()["id"], shared.json()["root_doc_id"]
    a, b = uuid4(), uuid4()
    root: Doc[Any] = Doc()
    add_items(root, [NewItem(a, "page", "A"), NewItem(b, "page", "B")], None)
    await _write(app, root_id, root)
    await _write(app, str(a), _page_doc(_paragraph(_text("Un"))))
    await _write(app, str(b), _page_doc(_paragraph(_text("Deux"))))
    await _settle(app, workspace_id)
    home = await client.put(
        f"/api/v1/workspaces/{workspace_id}/home",
        headers=admin.headers,
        json={"page_id": str(a)},
    )
    assert home.status_code == 200, home.text
    # Merging A (the home) into B is refused.
    away = await client.post(
        f"/api/v1/pages/{b}/merge", headers=admin.headers, json={"page_id": str(a)}
    )
    assert away.status_code == 422
    assert away.json()["code"] == "merge_special_page"
    # Merging B into A keeps A the home.
    into = await client.post(
        f"/api/v1/pages/{a}/merge", headers=admin.headers, json={"page_id": str(b)}
    )
    assert into.status_code == 204, into.text
    listed = await client.get("/api/v1/workspaces", headers=admin.headers)
    row = next(w for w in listed.json() if w["id"] == workspace_id)
    assert row["home_page_id"] == str(a)


async def test_cleanup_answer_and_dismissals_are_bounded(
    app: FastAPI, client: httpx.AsyncClient, admin: Account, monkeypatch: pytest.MonkeyPatch
) -> None:
    """#688: the clean-up answer is cut per kind, and a workspace keeps a bounded number
    of dismissals."""
    import trameo.links.service as links_service

    monkeypatch.setattr(links_service, "MAX_CLEANUP_ITEMS", 1)
    monkeypatch.setattr(links_service, "MAX_DISMISSALS", 1)
    app.state.services.link_projector.delay = 0.05
    shared = await client.post("/api/v1/workspaces", headers=admin.headers, json={"name": "Bnd"})
    workspace_id, root_id = shared.json()["id"], shared.json()["root_doc_id"]
    a, b, c = uuid4(), uuid4(), uuid4()
    root: Doc[Any] = Doc()
    add_items(
        root,
        [
            NewItem(a, "page", "Seule A"),
            NewItem(b, "page", "Seule B"),
            NewItem(c, "page", "Seule C"),
        ],
        None,
    )
    await _write(app, root_id, root)
    await _settle(app, workspace_id)
    url = f"/api/v1/workspaces/{workspace_id}/cleanup"
    found = (await client.get(url, headers=admin.headers)).json()
    # Three orphans exist, but the answer is cut to the cap.
    assert len(found["orphans"]) == 1

    # The dismissal table is bounded: a second distinct key is not stored.
    links = app.state.services.links
    await links.dismiss(UUID(workspace_id), f"orphan:{a}", UUID(admin.user_id))
    await links.dismiss(UUID(workspace_id), f"orphan:{b}", UUID(admin.user_id))
    async with links._engine.connect() as conn:
        count = (
            await conn.execute(
                text("SELECT count(*) FROM cleanup_dismissals WHERE workspace_id = :w"),
                {"w": workspace_id},
            )
        ).scalar_one()
    assert count == 1


async def _two_pages(
    app: FastAPI, client: httpx.AsyncClient, admin: Account
) -> tuple[str, UUID, UUID, UUID]:
    """A workspace with two pages of one line, and a third one: its root, and their ids."""
    app.state.services.link_projector.delay = 0.05
    shared = await client.post("/api/v1/workspaces", headers=admin.headers, json={"name": "Deux"})
    workspace_id, root_id = shared.json()["id"], shared.json()["root_doc_id"]
    kept, merged, third = uuid4(), uuid4(), uuid4()
    root: Doc[Any] = Doc()
    items = [NewItem(kept, "page", "A"), NewItem(merged, "page", "B"), NewItem(third, "page", "C")]
    add_items(root, items, None)
    await _write(app, root_id, root)
    await _write(app, str(kept), _page_doc(_paragraph(_text("first line"))))
    await _write(app, str(merged), _page_doc(_paragraph(_text("second line"))))
    await _settle(app, workspace_id)
    return root_id, kept, merged, third


async def _content(app: FastAPI, page: UUID) -> str:
    doc = await app.state.services.load_doc(str(page))
    return repr(fragment_to_json(doc.get(CONTENT, type=XmlFragment)))


async def test_two_merges_at_once_add_the_content_once(
    app: FastAPI, client: httpx.AsyncClient, admin: Account
) -> None:
    root_id, kept, merged, third = await _two_pages(app, client, admin)

    async def merge(into: UUID) -> httpx.Response:
        return await client.post(
            f"/api/v1/pages/{into}/merge", headers=admin.headers, json={"page_id": str(merged)}
        )

    answers = await asyncio.gather(merge(kept), merge(kept), merge(third))
    assert sorted(a.status_code for a in answers) == [204, 422, 422]
    assert {a.json()["code"] for a in answers if a.status_code == 422} == {"merge_not_a_page"}
    both = await _content(app, kept) + await _content(app, third)
    assert both.count("second line") == 1
    tree = (await app.state.services.load_doc(root_id)).get("pages", type=Map)
    assert tree[str(merged)].get("trashedAt") is not None


async def test_what_is_written_during_a_merge_is_kept(
    app: FastAPI, client: httpx.AsyncClient, admin: Account, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A line of the merged page and a relation to it, written while the merge is prepared."""
    root_id, kept, merged, third = await _two_pages(app, client, admin)
    services = app.state.services
    prepare, loop = page_merge.merged_update, asyncio.get_running_loop()
    calls = 0

    async def meanwhile() -> None:
        page = await services.load_doc(str(merged))
        copy: Doc[Any] = Doc()
        copy.apply_update(page.get_update())
        before = copy.get_state()
        copy.get(CONTENT, type=XmlFragment).children.append(
            XmlElement("paragraph", None, [XmlText("late line")])
        )
        await services.hub.apply_server_update(str(merged), copy.get_update(before), None)
        root: Doc[Any] = Doc()
        root.apply_update((await services.load_doc(root_id)).get_update())
        before = root.get_state()
        root.get("pages", type=Map)[str(third)]["prop:see"] = [str(merged)]
        await services.hub.apply_server_update(root_id, root.get_update(before), None)

    def slow(*args: Any) -> bytes:
        nonlocal calls
        calls += 1
        if calls == 1:
            asyncio.run_coroutine_threadsafe(meanwhile(), loop).result(10)
        return prepare(*args)

    monkeypatch.setattr(page_merge, "merged_update", slow)
    done = await client.post(
        f"/api/v1/pages/{kept}/merge", headers=admin.headers, json={"page_id": str(merged)}
    )
    assert done.status_code == 204, done.text
    assert calls == 2
    content = await _content(app, kept)
    assert content.count("second line") == 1
    assert content.count("late line") == 1
    tree = (await services.load_doc(root_id)).get("pages", type=Map)
    assert list(tree[str(third)]["prop:see"]) == [str(kept)]
