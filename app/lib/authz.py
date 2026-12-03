"""Who counts as an administrator. Shared by the write page (lib/auth.py) and the API (api/).

No Streamlit dependency.
"""
from __future__ import annotations

import os
from typing import Iterable

import bcrypt

_DUMMY_HASH = bcrypt.hashpw(b"unused", bcrypt.gensalt())  # keeps timing equal for unknown users


def csv_env(name: str) -> set[str]:
    return {x.strip() for x in os.environ.get(name, "").split(",") if x.strip()}


def admin_users() -> dict[str, str]:
    """ADMIN_USERS="user:bcrypt_hash,..." -> {user: hash}."""
    return dict(u.split(":", 1) for u in csv_env("ADMIN_USERS") if ":" in u)


def password_ok(users: dict[str, str], name: str, password: str) -> bool:
    stored = users.get(name)
    try:
        matches = bcrypt.checkpw(password.encode(), stored.encode() if stored else _DUMMY_HASH)
    except ValueError:  # malformed hash in ADMIN_USERS
        return False
    return bool(stored) and matches


def oidc_allowed(email: str | None, entitlements: Iterable[str] | str | None,
                 email_verified: bool | None = None) -> bool:
    """ADMIN_EMAILS and/or ADMIN_ENTITLEMENTS allow-lists, applied to OIDC claims."""
    if isinstance(entitlements, str):
        entitlements = [entitlements]
    ents = set(entitlements or [])
    email = (email or "").lower()
    admins = {e.lower() for e in csv_env("ADMIN_EMAILS")}
    by_email = bool(email) and email in admins and email_verified is not False
    return by_email or bool(ents & csv_env("ADMIN_ENTITLEMENTS"))
