#!/usr/bin/env python
"""Bulk insert a CSV/Excel/JSON file into a table (validated, single transaction, audited).

  docker compose exec app python scripts/ingest.py measurements /tmp/data.csv --on-conflict skip
"""
import argparse
import getpass
import pathlib
import sys

import pandas as pd
import sqlalchemy as sa

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from lib.db import make_engine  # noqa: E402
from lib.ingest import ValidationError, insert_dataframe, read_csv_bytes  # noqa: E402


def load(path: pathlib.Path) -> pd.DataFrame:
    if path.suffix == ".xlsx":
        return pd.read_excel(path)
    if path.suffix == ".json":
        return pd.read_json(path)
    return read_csv_bytes(path.read_bytes())


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("table")
    p.add_argument("file", type=pathlib.Path)
    p.add_argument("--on-conflict", choices=["error", "skip"], default="error")
    p.add_argument("--actor", default=getpass.getuser(), help="name recorded in the audit log")
    p.add_argument("--host"), p.add_argument("--port", type=int)
    a = p.parse_args()

    df = load(a.file)
    try:
        n = insert_dataframe(make_engine("writer", a.host, a.port), a.table, df,
                             actor=a.actor, method="script", on_conflict=a.on_conflict)
    except ValidationError as e:
        sys.exit(f"Validation failed, nothing inserted:\n{e}")
    except sa.exc.DBAPIError as e:
        sys.exit(f"Database rejected the data, nothing inserted:\n{e.orig}")
    print(f"Inserted {n} of {len(df)} row(s) into {a.table}")


if __name__ == "__main__":
    main()
