# ADR 0062 — Signed backups

- **Status**: accepted
- **Date**: 2026-12-28
- Completes [ADR 0012](0012-backups.md) and [ADR 0058](0058-backups-sealed-with-age.md).

## Context

A proof and a restore read everything they check from the manifest of the backup, and run its dump on PostgreSQL. Encryption hides a backup but does not tell who made it: age encrypts for a public recipient. The copies of the backups often live in places that others can write to.

## Decision

1. **One more key**, `TRAMEO_BACKUP_SIGNING_KEY`, printed by `trameo backup keys`. The server needs it to make backups; it is given to the worker only.
2. **HMAC-SHA256 of the manifest**, with the name of its folder. The manifest holds the digests of the dump and of the attached files, so the whole backup is covered, and an old backup cannot take the name of a recent one. A public-key signature was set aside: the server that makes the backups is also the one that checks them, and a new server gets the key along with the identity.
3. **Refused unless asked**: `verify` and `restore` refuse a backup that is unsigned, signed with another key or changed, and a signed one when the instance has no key. `--allow-unsigned` accepts it once; it is not signed for all that.
4. **The key is optional.** Without it, backups are made and read as before: an update must not make the backups of an instance unreadable, nor depend on a key that its administrator never saw and did not keep.

## Consequences

- A backup made before the key needs `--allow-unsigned`, until the retention removes it.
- A lost signing key loses no backup.
- Who takes the server, or the key, can sign.
- The dump is checked, then read again by `pg_restore`: someone who changes the files of the server itself at that very moment is out of reach of the signature.
