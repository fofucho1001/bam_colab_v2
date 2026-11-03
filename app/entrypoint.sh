#!/bin/sh
# Builds .streamlit/secrets.toml (needed by st.login) from environment variables,
# so no secret is ever baked into the image.
set -e
python - <<'PY'
import json, os, pathlib
if os.environ.get("AUTH_MODE", "oidc") == "oidc":
    required = ["PUBLIC_URL", "OIDC_CLIENT_ID", "OIDC_CLIENT_SECRET",
                "OIDC_METADATA_URL", "OIDC_COOKIE_SECRET"]
    missing = [k for k in required if not os.environ.get(k)]
    if missing:
        print(f"WARNING: AUTH_MODE=oidc but {', '.join(missing)} not set; write page login will fail.")
    else:
        q = json.dumps  # JSON strings are valid TOML basic strings
        auth = {
            "redirect_uri": os.environ["PUBLIC_URL"].rstrip("/") + "/oauth2callback",
            "cookie_secret": os.environ["OIDC_COOKIE_SECRET"],
            "client_id": os.environ["OIDC_CLIENT_ID"],
            "client_secret": os.environ["OIDC_CLIENT_SECRET"],
            "server_metadata_url": os.environ["OIDC_METADATA_URL"],
        }
        body = "[auth]\n" + "".join(f"{k} = {q(v)}\n" for k, v in auth.items())
        p = pathlib.Path(".streamlit/secrets.toml")
        p.write_text(body)
        p.chmod(0o600)
PY
exec "$@"
