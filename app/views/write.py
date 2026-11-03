"""Authenticated write page: spreadsheet-style manual entry, file upload, script docs, audit log."""
from __future__ import annotations

import io

import pandas as pd
import sqlalchemy as sa
import streamlit as st

from lib.auth import require_admin
from lib.db import column_kind, has_default, is_required, list_relations, make_engine, reflect
from lib.ingest import ValidationError, insert_dataframe, validate

st.title("Add data")
actor = require_admin()          # everything below is only reached by admins


@st.cache_resource
def engine():
    return make_engine("writer")


def editor_config(t: sa.Table):
    """Empty typed DataFrame + column config for st.data_editor."""
    dtypes = {"integer": "Int64", "number": "float", "boolean": "boolean",
              "datetime": "datetime64[ns]", "date": "datetime64[ns]", "text": "string"}
    cols = [c for c in t.c if not (c.primary_key and has_default(c))]
    empty = pd.DataFrame({c.name: pd.Series(dtype=dtypes[column_kind(c)]) for c in cols})
    cfg = {}
    with engine().connect() as conn:
        for c in cols:
            help_ = (c.comment or "") + (" (optional, database default)" if has_default(c) else "")
            if c.foreign_keys:
                ref = next(iter(c.foreign_keys)).column
                opts = conn.execute(sa.select(ref).order_by(ref).limit(1000)).scalars().all()
                cfg[c.name] = st.column_config.SelectboxColumn(
                    c.name, options=opts, required=is_required(c), help=help_)
            elif column_kind(c) == "date":
                cfg[c.name] = st.column_config.DateColumn(c.name, required=is_required(c), help=help_)
            else:
                cfg[c.name] = st.column_config.Column(c.name, required=is_required(c), help=help_)
    return empty, cfg


def do_insert(name, df, method, on_conflict):
    try:
        n = insert_dataframe(engine(), name, df, actor=actor, method=method,
                             on_conflict=on_conflict)
    except ValidationError as e:
        st.error(f"Nothing was inserted:\n\n{e}")
    except sa.exc.DBAPIError as e:
        st.error(f"The database rejected the data; nothing was inserted.\n\n"
                 f"`{getattr(e.orig, 'diag', None) and e.orig.diag.message_primary or e.orig}`")
    else:
        st.cache_data.clear()    # make the read page show new rows immediately
        skipped = len(df.dropna(how="all")) - n
        st.success(f"Inserted {n} row(s) into `{name}`"
                   + (f"; skipped {skipped} duplicate(s)." if skipped else "."))


tables = [r for r in list_relations(engine(), include_views=False)]
with st.sidebar:
    name = st.selectbox("Target table", [r.name for r in tables])
t = reflect(engine(), name)
req = [c.name for c in t.c if is_required(c)]
st.caption(f"Table `{name}` — required columns: {', '.join(f'`{c}`' for c in req) or 'none'}")

tab_manual, tab_upload, tab_script, tab_log = st.tabs(
    ["Manual entry", "Upload file", "Python script", "Activity log"])

with tab_manual:
    st.write("Type or paste rows (Ctrl+V from a spreadsheet works). Add rows with **+**.")
    empty, cfg = editor_config(t)
    edited = st.data_editor(empty, column_config=cfg, num_rows="dynamic",
                            use_container_width=True, key=f"editor_{name}", hide_index=True)
    skip = st.checkbox("Skip rows that already exist (unique constraint)", key="skip_manual")
    if st.button("Insert rows", type="primary", key="ins_manual"):
        do_insert(name, edited, "form", "skip" if skip else "error")

with tab_upload:
    f = st.file_uploader("CSV, Excel or JSON file whose column names match the table",
                         type=["csv", "xlsx", "json"])
    if f:
        raw = f.getvalue()
        if f.name.endswith(".xlsx"):
            df = pd.read_excel(io.BytesIO(raw))
        elif f.name.endswith(".json"):
            df = pd.read_json(io.BytesIO(raw))
        else:
            df = pd.read_csv(io.BytesIO(raw), sep=None, engine="python")  # sniff delimiter
        st.write(f"Preview ({len(df):,} rows):")
        st.dataframe(df.head(50), use_container_width=True, hide_index=True)
        problems = validate(t, df)
        for p in problems:
            st.error(p)
        skip = st.checkbox("Skip rows that already exist (unique constraint)", key="skip_up")
        if st.button("Insert file", type="primary", disabled=bool(problems)):
            do_insert(name, df, "upload", "skip" if skip else "error")

with tab_script:
    st.markdown(f"""
Scripts write through the same validated, audited code path as this page.

**On the VM** (recommended – credentials never leave the server):
```bash
docker compose cp mydata.csv app:/tmp/mydata.csv
docker compose exec app python scripts/ingest.py {name} /tmp/mydata.csv --actor "$USER"
```

**From your own Python code**, either inside the container (`docker compose exec app python`)
or on your laptop through an SSH tunnel (`ssh -L 5432:127.0.0.1:5432 user@vm`, after enabling
the commented `ports:` entry for `db` in `docker-compose.yml`):
```python
import pandas as pd
from lib.db import make_engine          # export APP_WRITER_PASSWORD, DB_HOST, DB_NAME
from lib.ingest import insert_dataframe

df = pd.DataFrame(...)                   # columns = table columns
insert_dataframe(make_engine("writer"), "{name}", df,
                 actor="my-pipeline", method="script", on_conflict="skip")
```
""")

with tab_log:
    with engine().connect() as conn:
        log = pd.read_sql(sa.text("SELECT at, actor, method, table_name, n_rows, details "
                                  "FROM audit.write_log ORDER BY at DESC LIMIT 100"), conn)
    st.dataframe(log, use_container_width=True, hide_index=True)
