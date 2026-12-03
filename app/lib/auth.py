"""Authentication gate for the write page.

AUTH_MODE=oidc      Login through an OpenID Connect provider (EGI Check-in / EOSC AAI,
                    institutional Keycloak, ...) via Streamlit's native st.login.
                    Authorisation: ADMIN_EMAILS and/or ADMIN_ENTITLEMENTS allow-lists.
AUTH_MODE=password  Local accounts from ADMIN_USERS="user:bcrypt_hash,...".
"""
from __future__ import annotations

import os
import time

import streamlit as st

from lib.authz import admin_users, oidc_allowed, password_ok


def _oidc() -> str:
    if not st.user.is_logged_in:
        st.info("This page is restricted to data administrators. Please sign in.")
        st.button("Sign in", icon=":material/login:", on_click=st.login, type="primary")
        st.stop()

    email = (st.user.get("email") or "").lower()
    allowed = oidc_allowed(email, st.user.get("eduperson_entitlement"),
                           st.user.get("email_verified"))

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

    users = admin_users()
    with st.form("login"):
        st.subheader("Administrator sign-in")
        name = st.text_input("Username")
        pw = st.text_input("Password", type="password")
        if st.form_submit_button("Sign in", type="primary"):
            if password_ok(users, name, pw):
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
