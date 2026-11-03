"""Entry point: routes  /  -> public read page,  /write -> authenticated write page."""
import os

import streamlit as st

st.set_page_config(page_title=os.environ.get("APP_TITLE", "EOSC Data Portal"),
                   page_icon=":material/database:", layout="wide")

pages = [
    st.Page("views/read.py", title="Explore data", icon=":material/table_chart:",
            url_path="read", default=True),
    st.Page("views/write.py", title="Add data (admin)", icon=":material/lock:",
            url_path="write"),
]
st.navigation(pages).run()
