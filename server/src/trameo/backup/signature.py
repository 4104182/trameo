"""Signature of backups (ADR 0062): who made a backup, which encryption does not tell.

The manifest holds the digests of the dump and of the attached files, so signing it covers
the whole backup. The signature is an HMAC-SHA256 with `TRAMEO_BACKUP_SIGNING_KEY`: only who
holds that key makes backups that this instance proves or restores without being told to.
"""

import base64
import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass
from typing import Any

from trameo.backup.crypto import CryptoError

SIGNING_PREFIX = "tbk-sign-"
SIGNATURE = "signature"
_INFO = b"trameo backup manifest v1\n"


def new_signing_key() -> str:
    return SIGNING_PREFIX + base64.urlsafe_b64encode(secrets.token_bytes(32)).decode().rstrip("=")


@dataclass(frozen=True, slots=True, repr=False)
class Signer:
    key: bytes

    @property
    def key_id(self) -> str:
        """Names the key without telling it."""
        return hashlib.sha256(b"trameo backup signing key id\n" + self.key).hexdigest()[:16]

    def _digest(self, manifest: dict[str, Any], name: str) -> str:
        """`name`: the folder of the backup, so that an old backup is not passed off as a
        recent one."""
        content = {k: v for k, v in manifest.items() if k != SIGNATURE}
        body = json.dumps([name, content], sort_keys=True, separators=(",", ":"), allow_nan=False)
        return hmac.new(self.key, _INFO + body.encode(), hashlib.sha256).hexdigest()

    def sign(self, manifest: dict[str, Any], name: str) -> dict[str, Any]:
        """The manifest with its signature."""
        value = {"key_id": self.key_id, "hmac_sha256": self._digest(manifest, name)}
        return {**manifest, SIGNATURE: value}

    def problem(self, manifest: dict[str, Any], name: str) -> str | None:
        """Why the backup is not known to be made with this key; None when it is."""
        signature = manifest.get(SIGNATURE)
        if not isinstance(signature, dict):
            return "this backup is not signed"
        if signature.get("key_id") != self.key_id:
            return "this backup is signed with another key"
        given = signature.get("hmac_sha256")
        if not isinstance(given, str) or not hmac.compare_digest(
            given.encode("utf-8", "replace"), self._digest(manifest, name).encode()
        ):
            return "this backup was changed after it was made: its signature differs"
        return None


def signer_from(text: str | None) -> Signer | None:
    """The signing key as written in the settings. Raises `CryptoError`."""
    text = (text or "").strip()
    if not text:
        return None
    body = text.removeprefix(SIGNING_PREFIX)
    try:
        key = base64.b64decode(body + "=" * (-len(body) % 4), altchars=b"-_", validate=True)
    except ValueError:
        key = b""
    if body == text or len(key) != 32:
        raise CryptoError(
            f"TRAMEO_BACKUP_SIGNING_KEY: expected a key starting with {SIGNING_PREFIX}, as"
            " printed by `trameo backup keys`"
        )
    return Signer(key)
