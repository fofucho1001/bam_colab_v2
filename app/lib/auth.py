"""Authentication gate for the write page.

AUTH_MODE=oidc      Login through an OpenID Connect provider (EGI Check-in / EOSC AAI,
                    institutional Keycloak, ...) via Streamlit's native st.login.
                    Authorisation: ADMIN_EMAILS and/or ADMIN_ENTITLEMENTS allow-lists.
AUTH_MODE=password  Local accounts from ADMIN_USERS="user:bcrypt_hash,...".
"""
from __future__ import annotations

import os
import time

import bcrypt
import streamlit as st


def _csv_env(name: str) -> set[str]:
    return {x.strip() for x in os.environ.get(name, "").split(",") if x.strip()}


def _oidc() -> str:
    if not st.user.is_logged_in:
        st.info("This page is restricted to data administrators. Please sign in.")
        st.button("Sign in", icon=":material/login:", on_click=st.login, type="primary")
        st.stop()

    email = (st.user.get("email") or "").lower()
    ent = st.user.get("eduperson_entitlement") or []
    ent = {ent} if isinstance(ent, str) else set(ent)
    admins = {e.lower() for e in _csv_env("ADMIN_EMAILS")}
    allowed = (email and email in admins) or bool(ent & _csv_env("ADMIN_ENTITLEMENTS"))

    with st.sidebar:
        st.caption(f"Signed in as **{st.user.get('name') or email or st.user.get('sub')}**")
        st.button("Sign out", on_click=st.logout, icon=":material/logout:")
    if not allowed:
        st.error("Your account is not authorised to add data. Ask an administrator "
                 "to add your e-mail or group to the allow-list.")
        st.stop()
    return email or str(st.user.get("sub"))


def _password() -> str:
    if user := st.session_state.get("auth_user"):
        with st.sidebar:
            st.caption(f"Signed in as **{user}**")
            if st.button("Sign out", icon=":material/logout:"):
                del st.session_state["auth_user"]
                st.rerun()
        return user

    users = dict(u.split(":", 1) for u in _csv_env("ADMIN_USERS"))
    with st.form("login"):
        st.subheader("Administrator sign-in")
        name = st.text_input("Username")
        pw = st.text_input("Password", type="password")
        if st.form_submit_button("Sign in", type="primary"):
            h = users.get(name)
            if h and bcrypt.checkpw(pw.encode(), h.encode()):
                st.session_state["auth_user"] = name
                st.rerun()
            time.sleep(1.5)  # slow down brute force
            st.error("Invalid username or password.")
    st.stop()


def require_admin() -> str:
    """Stop the page unless the visitor is an authorised admin; return their id."""
    mode = os.environ.get("AUTH_MODE", "oidc")
    if mode == "oidc":
        return _oidc()
    if mode == "password":
        return _password()
    st.error(f"Unknown AUTH_MODE '{mode}'.")
    st.stop()
