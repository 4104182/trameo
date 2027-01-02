"""Web links to pages of this instance, turned into page links in a stored page (#806).

Pages written before #782 may hold `/p/<id>` links as ordinary web links. They open inside
Trameo, but do not follow the page they lead to when it is renamed. This rewrites them in
place, as small changes of the Yjs document: nothing else of the page moves.

Only whole links are read, never addresses written as plain text: those are reported. A link
is left as it is when turning it would lose something (its own formatting, the place of a
comment), or when it leads to no page of the same workspace.
"""

import re
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final

from pycrdt import Doc, StickyIndex, XmlElement, XmlFragment, XmlText

from trameo.blocks.content import MAX_DEPTH
from trameo.transfer.markdown_in import instance_page

LINK: Final = "link"
_UUID: Final = r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}"
_BARE: Final = re.compile(rf"(?:https?://[^\s/]+)?/p/{_UUID}(?:#[^\s]*)?")

# A run of text and its formatting, as stored (`comment--<id>` keys included).
type Run = tuple[str, dict[str, Any]]


@dataclass(slots=True)
class Rewritten:
    """What was found in a page. `update` is the change to apply, None when there is none."""

    update: bytes | None = None
    links: int = 0
    # Links left as they are: with a formatting of their own, or in a commented passage.
    formatted: int = 0
    commented: int = 0
    # Links to a page that is not in the workspace (any more).
    unknown: int = 0
    # Addresses of pages written as plain text.
    bare: list[str] = field(default_factory=list)


@dataclass(frozen=True, slots=True)
class _Target:
    page_id: str
    anchor: str | None
    text: str

    def attrs(self, title: str) -> dict[str, Any]:
        # The text already there is what is shown while the page is unknown to the reader:
        # the title of the target is not copied into this page.
        attrs = {"pageId": self.page_id, "title": self.text}
        if self.anchor:
            attrs["anchor"] = self.anchor
        if self.text != title:
            attrs["label"] = self.text
        return attrs


def rewrite_links(
    doc: Doc[Any],
    root: str,
    titles: Mapping[str, str],
    bases: Sequence[str],
    anchors: Iterable[Any] = (),
) -> Rewritten:
    """Rewrites the links of the content of a page (`root`), in `doc` itself.

    `titles`: the pages of the workspace, by id. `bases`: the addresses of the instance
    (`https://notes.example.org`). `anchors`: the positions the comments of the page hold on
    to, as stored."""
    found = Rewritten()
    before = doc.get_state()
    commented = _Commented(doc, root, anchors)
    fragment = doc.get(root, type=XmlFragment)
    with doc.transaction():
        for parent, path in _parents(fragment):
            # From the last child: replacing one does not move those still to come.
            for index in range(len(parent.children) - 1, -1, -1):
                child = parent.children[index]
                if isinstance(child, XmlText):
                    _rewrite_text(
                        parent, index, child, (*path, index), titles, tuple(bases), commented, found
                    )
    if found.links:
        found.update = doc.get_update(before)
    found.bare.reverse()
    return found


def _parents(
    node: XmlFragment | XmlElement, path: tuple[int, ...] = ()
) -> Iterator[tuple[XmlFragment | XmlElement, tuple[int, ...]]]:
    """Every element that may hold text and its place, the last ones first."""
    if len(path) >= MAX_DEPTH:
        return
    children = list(node.children)
    for index in range(len(children) - 1, -1, -1):
        child = children[index]
        if isinstance(child, XmlElement):
            yield from _parents(child, (*path, index))
    yield node, path


def _rewrite_text(
    parent: XmlFragment | XmlElement,
    index: int,
    text: XmlText,
    path: tuple[int, ...],
    titles: Mapping[str, str],
    bases: tuple[str, ...],
    commented: _Commented,
    found: Rewritten,
) -> None:
    diff = text.diff()
    if any(not isinstance(chunk, str) for chunk, _ in diff):
        return
    runs: list[Run] = [(chunk, dict(attrs or {})) for chunk, attrs in diff]
    pieces: list[Run | _Target] = []
    links = 0
    for group in reversed(_groups(runs)):
        target = _target(group, titles, bases, found)
        if target is None:
            pieces.extend(reversed(group))
        else:
            pieces.append(target)
            links += 1
    pieces.reverse()
    if not links:
        return
    if commented.holds(path):
        found.commented += links
        return
    found.links += links
    first = next(i for i, piece in enumerate(pieces) if isinstance(piece, _Target))
    kept = sum(len(piece[0].encode()) for piece in pieces[:first] if not isinstance(piece, _Target))
    # What follows the first link is written again after it, as the editor does when a link
    # to a page is inserted in the middle of a text.
    pending: list[Run] = []

    def flush() -> None:
        if pending:
            added = parent.children.insert(index + 1, XmlText())
            for value, attrs in pending:  # from the last one
                added.insert(0, value, attrs or None)
            pending.clear()

    for piece in reversed(pieces[first:]):
        if isinstance(piece, _Target):
            flush()
            parent.children.insert(
                index + 1, XmlElement("pageLink", piece.attrs(titles[piece.page_id]))
            )
        else:
            pending.append(piece)
    flush()
    if kept:
        del text[kept : len(text)]
    else:
        del parent.children[index]


def _groups(runs: Sequence[Run]) -> list[list[Run]]:
    """Runs one after the other that carry the same link, together."""
    groups: list[list[Run]] = []
    for run in runs:
        link = run[1].get(LINK)
        if groups and link is not None and groups[-1][-1][1].get(LINK) == link:
            groups[-1].append(run)
        else:
            groups.append([run])
    return groups


def _target(
    group: Sequence[Run], titles: Mapping[str, str], bases: tuple[str, ...], found: Rewritten
) -> _Target | None:
    link = group[0][1].get(LINK)
    text = "".join(value for value, _ in group)
    if link is None:
        found.bare.extend(reversed(_BARE.findall(text)))
        return None
    href = link.get("href") if isinstance(link, Mapping) else None
    page = instance_page(href, bases) if isinstance(href, str) else None
    if page is None or not text.strip():
        return None
    page_id, anchor = page
    if page_id not in titles:
        found.unknown += 1
        return None
    if any(len(attrs) > 1 for _, attrs in group):
        found.formatted += 1
        return None
    return _Target(page_id, anchor, text)


def _position(anchor: Any) -> dict[str, Any] | None:
    """A position as the library reads it: a stored document gives its numbers as floats,
    and what a device wrote may be anything. None for a position in no text."""
    if not isinstance(anchor, Mapping):
        return None
    for key in ("item", "type"):
        place = anchor.get(key)
        if not isinstance(place, Mapping):
            continue
        client, clock = place.get("client"), place.get("clock")
        if (
            isinstance(client, bool)
            or isinstance(clock, bool)
            or not isinstance(client, int | float)
            or not isinstance(clock, int | float)
        ):
            return None
        if not (0 <= client < 2**53 and 0 <= clock < 2**32):
            return None
        before = isinstance(anchor.get("assoc"), int | float) and anchor["assoc"] < 0
        return {key: {"client": int(client), "clock": int(clock)}, "assoc": -1 if before else 0}
    return None


class _Commented:
    """The texts a comment holds on to. The library does not say in which text a position
    is: a character is added at the start of the text in a copy of the page, and the positions
    that move are in it."""

    def __init__(self, doc: Doc[Any], root: str, anchors: Iterable[Any]) -> None:
        self._root = root
        self._positions: list[StickyIndex] = []
        for anchor in anchors:
            position = _position(anchor)
            if position is not None:
                self._positions.append(StickyIndex.from_json(position))
        self._copy: Doc[Any] | None = None
        if self._positions:
            self._copy = Doc()
            self._copy.apply_update(doc.get_update())

    def _offsets(self, doc: Doc[Any]) -> list[int | None]:
        offsets: list[int | None] = []
        with doc.transaction() as txn:
            for position in self._positions:
                try:
                    offsets.append(position.get_index(txn))
                except Exception:
                    offsets.append(None)
                except BaseException as exc:
                    # The library panics on a position the page does not hold.
                    if type(exc).__name__ != "PanicException":
                        raise
                    offsets.append(None)
        return offsets

    def holds(self, path: tuple[int, ...]) -> bool:
        if self._copy is None:
            return False
        node: Any = self._copy.get(self._root, type=XmlFragment)
        for index in path:
            node = node.children[index]
        before = self._offsets(self._copy)
        node.insert(0, "x")
        return self._offsets(self._copy) != before


__all__ = ["Rewritten", "rewrite_links"]
