import re
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Investor Finder", layout="wide")
st.title("Investor Finder")
st.caption("Filter investors by column keywords (case-insensitive, literal substring) and stage tags.")

def safe_read_csv(source: str) -> pd.DataFrame:
    """
    Robust CSV reader for Google Sheets export URLs and local CSVs.
    Uses python engine and skips malformed lines rather than crashing.
    """
    try:
        df = pd.read_csv(
            source,
            engine="python",
            dtype=str,
            keep_default_na=False,
            on_bad_lines="skip"
        )
        df.columns = [str(c).strip() for c in df.columns]
        for c in df.columns:
            df[c] = df[c].astype(str)
        return df
    except Exception as e:
        raise RuntimeError(f"CSV read failed: {e}")

def split_list_cell(s: str):
    s = (s or "").strip()
    if not s:
        return []
    parts = re.split(r"[;,/|]+", s)
    return [p.strip() for p in parts if p and p.strip()]

def contains_literal(series: pd.Series, needle: str) -> pd.Series:
    needle = (needle or "").strip()
    if not needle:
        return pd.Series([True] * len(series), index=series.index)
    return series.str.contains(needle, case=False, regex=False, na=False)

def cell_has_any_stage(cell: str, selected):
    if not selected:
        return True
    cell_items = [x.lower() for x in split_list_cell(cell)]
    selected_l = [x.lower() for x in selected]
    return any(sel in cell_items for sel in selected_l)

with st.sidebar:
    st.header("Data source")
    source_mode = st.radio("Load from", ["Google Sheets CSV URL", "Local CSV file"], index=0)

    source = ""
    if source_mode == "Google Sheets CSV URL":
        st.write("Use a CSV export URL like:")
        st.code("https://docs.google.com/spreadsheets/d/SPREADSHEET_ID/export?format=csv&gid=GID")
        source = st.text_input("CSV URL", value="")
    else:
        up = st.file_uploader("Upload CSV", type=["csv"])
        if up is not None:
            source = up

    st.divider()
    st.header("Filters")

try:
    if not source:
        st.info("Choose a data source in the sidebar.")
        st.stop()

    # Cache based on source string; for uploaded file, pandas can read file-like object directly.
    @st.cache_data(ttl=60)
    def load(source_obj):
        return safe_read_csv(source_obj)

    df = load(source)

    # Stage tag filter (optional)
    stage_col_default = "Stage(s)"
    stage_col = st.sidebar.selectbox("Stage column (optional)", ["(none)"] + list(df.columns),
                                     index=(1 + list(df.columns).index(stage_col_default)) if stage_col_default in df.columns else 0)

    selected_stages = []
    if stage_col != "(none)":
        stage_options = sorted({item for v in df[stage_col].tolist() for item in split_list_cell(v)})
        selected_stages = st.sidebar.multiselect("Select stage tag(s)", options=stage_options, default=[])

    # Global search
    global_q = st.sidebar.text_input("Search ALL columns (optional)", value="").strip()

    # Column-specific filters
    cols = list(df.columns)
    selected_cols = st.sidebar.multiselect("Choose columns to filter", options=cols, default=[])

    col_queries = {}
    for c in selected_cols:
        col_queries[c] = st.sidebar.text_input(f'Filter "{c}" contains', value="").strip()

    filtered = df.copy()

    if stage_col != "(none)" and selected_stages:
        filtered = filtered[filtered[stage_col].apply(lambda x: cell_has_any_stage(x, selected_stages))]

    if global_q:
        mask_any = pd.Series(False, index=filtered.index)
        for c in cols:
            mask_any = mask_any | contains_literal(filtered[c], global_q)
        filtered = filtered[mask_any]

    for c, q in col_queries.items():
        if q:
            filtered = filtered[contains_literal(filtered[c], q)]

    st.subheader("Filtered results")
    st.write(f"Showing **{len(filtered):,}** of **{len(df):,}** rows")
    st.dataframe(filtered, use_container_width=True, height=620)

    st.download_button(
        "Download filtered results (CSV)",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="filtered_investors.csv",
        mime="text/csv"
    )

    with st.expander("Troubleshooting"):
        st.markdown(
            """
- If you see *“CSV read failed / tokenizing data”*, your CSV has inconsistent quoting or stray line breaks.
  This app uses the slower but more tolerant **python** CSV engine and **skips malformed lines**.
- For Google Sheets, ensure you are using the **export CSV** link (not the normal edit link) and that the sheet is shared appropriately.
            """.strip()
        )

except Exception as e:
    st.error("Failed to load data.")
    st.code(str(e))
