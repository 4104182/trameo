"""The reading list (#889, ADR 0060): saving a web page, and connecting what saves it.

An item is a page at the root of a personal workspace whose entry holds where it comes from
(`trameo.documents.tree`). What is saved comes from any web site: the address is checked,
the text is Markdown turned into blocks that run nothing, and the images are recognized by
their content. The server never fetches the address or its images.

A client is connected without ever seeing the account's password: it asks for a code, the
person allows it in Trameo, then the client collects a token that can only save. Requests
are kept in memory only and last ten minutes.
"""

import asyncio
import re
import secrets
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Final, Literal
from urllib.parse import urlsplit, urlunsplit
from uuid import UUID

from trameo.files import AttachmentInfo
from trameo.identity.credentials import token_hash
from trameo.transfer.markdown_in import FileTarget, PageTarget

MAX_URL: Final = 4000
CONNECTION_TTL: Final = 600.0
# Seconds a client leaves between two questions.
POLL_SECONDS: Final = 3
MAX_PENDING: Final = 1000
# Without the letters and digits taken for one another.
_ALPHABET: Final = "BCDFGHJKLMNPQRSTVWXZ23456789"
_CODE_LENGTH: Final = 8
# How the Markdown of a saved page names an image sent before it.
_IMAGE: Final = re.compile(r"\bimages/([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})\b")
# Blocks that hold at least one other.
_NEVER_EMPTY: Final = frozenset(
    {"blockquote", "callout", "listItem", "taskItem", "tableCell", "tableHeader", "detailsContent"}
)
_CONTROL: Final = re.compile(r"[\x00-\x20\x7f]")


def clean_url(value: str) -> str | None:
    """The address as it is kept and compared: http or https, without the name and
    password it may hold, nor the place in the page. None for any other address."""
    if len(value) > MAX_URL or _CONTROL.search(value.strip()) or "\\" in value:
        return None
    try:
        parts = urlsplit(value.strip())
        host, port = parts.hostname, parts.port
    except ValueError:
        return None
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https") or not host:
        return None
    if ":" in host:
        host = f"[{host}]"
    if port is not None and port != {"http": 80, "https": 443}[scheme]:
        host = f"{host}:{port}"
    # `#/page` and `#!page` tell the pages of some sites apart; any other is a place.
    fragment = parts.fragment if parts.fragment.startswith(("/", "!")) else ""
    return urlunsplit((scheme, host, parts.path or "/", parts.query, fragment))


def image_type(data: bytes) -> str | None:
    """The type of an image, from its content: those a browser shows and that carry no
    script (no SVG). None for anything else."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[4:8] == b"ftyp" and data[8:12] in (b"avif", b"avis"):
        return "image/avif"
    return None


def image_ids(markdown: str) -> list[UUID]:
    """The images a saved page names, once each."""
    return list(dict.fromkeys(UUID(found) for found in _IMAGE.findall(markdown)))


class SavedFiles:
    """What the Markdown of a saved page may name: its images only, never a page."""

    def __init__(self, files: Mapping[UUID, AttachmentInfo]) -> None:
        self._files = files

    def page(self, target: str) -> PageTarget | None:
        return None

    def page_by_id(self, page_id: str) -> PageTarget | None:
        return None

    def file(self, target: str) -> FileTarget | None:
        named = _IMAGE.fullmatch(target)
        found = self._files.get(UUID(named[1])) if named else None
        if found is None:
            return None
        return FileTarget(found.id, found.name, found.media_type, found.size)


def source_block(url: str) -> dict[str, Any]:
    """The first line of an item, its address: it stays when the item is moved."""
    return _link(url, url)


def _link(href: str, label: str) -> dict[str, Any]:
    link = {"type": "link", "attrs": {"href": href}}
    return {"type": "paragraph", "content": [{"type": "text", "text": label, "marks": [link]}]}


def _text_block(text: str) -> dict[str, Any]:
    return {
        "type": "codeBlock",
        "attrs": {"language": "markdown"},
        "content": [{"type": "text", "text": text}],
    }


def without_sources(blocks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The blocks without the "imported" ones, which keep a source Trameo does not
    interpret: HTML goes, an image that was not sent becomes a link to it, and a text too
    long to be laid out stays as it is written (#962)."""
    kept: list[dict[str, Any]] = []
    for block in blocks:
        if block.get("type") == "importedBlock":
            attrs = block.get("attrs")
            if not isinstance(attrs, dict):
                continue
            source = str(attrs.get("source", ""))
            if attrs.get("format") != "markdown":
                continue
            # Only an online image has a label: `![text](address)`.
            if "label" not in attrs:
                kept.append(_text_block(source))
                continue
            text, _, address = source.rpartition("](")
            href = clean_url(address.removesuffix(")"))
            if href:
                kept.append(_link(href, text.removeprefix("![") or href))
            continue
        if isinstance(block.get("content"), list):
            block = {**block, "content": without_sources(block["content"])}
            if not block["content"] and block["type"] in _NEVER_EMPTY:
                block["content"] = [{"type": "paragraph"}]
        kept.append(block)
    return kept


ConnectionState = Literal["pending", "allowed", "refused"]


@dataclass(slots=True)
class Connection:
    name: str
    code: str
    expires: float
    state: ConnectionState = "pending"
    # Who allowed it, and the session they did it from: it must still be open when the
    # client collects its token.
    user_id: UUID | None = None
    session: bytes | None = None


@dataclass(slots=True)
class ReadingConnections:
    """The clients waiting to be connected, by the digest of their secret."""

    _waiting: dict[bytes, Connection] = field(default_factory=dict)
    # One item saved at a time: the same address sent twice gives one item.
    saving: asyncio.Lock = field(default_factory=asyncio.Lock)

    def start(self, name: str) -> tuple[str, Connection] | None:
        """The secret of a new request, and the request; None when too many are waiting."""
        self._sweep()
        if len(self._waiting) >= MAX_PENDING:
            return None
        secret = secrets.token_urlsafe(32)
        taken = {c.code for c in self._waiting.values()}
        while (code := "".join(secrets.choice(_ALPHABET) for _ in range(_CODE_LENGTH))) in taken:
            pass
        made = Connection(name, code, time.monotonic() + CONNECTION_TTL)
        self._waiting[token_hash(secret)] = made
        return secret, made

    def by_code(self, code: str) -> Connection | None:
        """The request waiting for an answer under this code."""
        self._sweep()
        wanted = code.replace("-", "").strip().upper()
        return next(
            (c for c in self._waiting.values() if c.code == wanted and c.state == "pending"), None
        )

    def by_secret(self, secret: str) -> Connection | None:
        self._sweep()
        return self._waiting.get(token_hash(secret))

    def forget(self, secret: str) -> None:
        self._waiting.pop(token_hash(secret), None)

    def _sweep(self) -> None:
        now = time.monotonic()
        for digest in [d for d, c in self._waiting.items() if c.expires <= now]:
            del self._waiting[digest]
