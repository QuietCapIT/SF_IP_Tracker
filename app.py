from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from src.ip_tracker.cache import SQLiteIPCache
from src.ip_tracker.config import Settings
from src.ip_tracker.geolocation import MaxMindCityClient
from src.ip_tracker.processor import (
    IP_COLUMN_NAME,
    build_output_filename,
    enrich_dataframe_with_cities,
    ProcessingError,
    validate_input_columns,
)


def main() -> None:
    settings = Settings.from_env()

    st.set_page_config(page_title="IP City Tracker", page_icon="🌎", layout="wide")
    st.title("IP City Tracker")
    st.write("Upload a CSV and this tool will add a `City` column based on the `IP address` column.")
    _initialize_session_state()

    with st.sidebar:
        st.subheader("Status")
        st.info("This app adds a `City` column and reuses any IPs already stored in the local cache.")
        st.write(f"Cache database: `{settings.cache_db_path}`")
        if settings.has_maxmind_credentials:
            st.success("MaxMind credentials detected")
        else:
            st.warning("MaxMind credentials not configured yet")

    uploaded_file = st.file_uploader("Upload CSV", type=["csv"])

    if not uploaded_file:
        st.stop()

    if st.session_state["uploaded_filename"] != uploaded_file.name:
        _clear_processed_state(uploaded_file.name)

    dataframe = pd.read_csv(uploaded_file)
    validation_error = validate_input_columns(dataframe.columns)

    if validation_error:
        st.error(validation_error)
        st.stop()

    st.subheader("Preview")
    left, right = st.columns(2)
    left.metric("Rows", len(dataframe))
    right.metric("Columns", len(dataframe.columns))
    st.dataframe(dataframe.head(20), use_container_width=True)

    output_name = build_output_filename(Path(uploaded_file.name))
    st.subheader("Planned output")
    st.write(f"Output filename: `{output_name}`")
    st.write(f"The app will append a `City` column using `{IP_COLUMN_NAME}` as the lookup source.")

    if not settings.has_maxmind_credentials:
        st.error("Add `MAXMIND_ACCOUNT_ID` and `MAXMIND_LICENSE_KEY` to your `.env` file before processing.")
        st.stop()

    if st.button("Add City Column", type="primary"):
        client = MaxMindCityClient(
            account_id=settings.maxmind_account_id or "",
            license_key=settings.maxmind_license_key or "",
        )
        cache = SQLiteIPCache(settings.cache_db_path)

        with st.spinner("Looking up cities and updating the cache..."):
            try:
                processed_dataframe, stats = enrich_dataframe_with_cities(dataframe, client, cache)
            except ProcessingError as error:
                st.error(str(error))
            else:
                st.session_state["processed_dataframe"] = processed_dataframe
                st.session_state["processing_stats"] = stats
                st.session_state["output_name"] = output_name

    processed_dataframe = st.session_state["processed_dataframe"]
    processing_stats = st.session_state["processing_stats"]

    if processed_dataframe is not None and processing_stats is not None:
        st.subheader("Processing results")
        metrics = st.columns(6)
        metrics[0].metric("Rows", processing_stats.total_rows)
        metrics[1].metric("Unique IPs", processing_stats.unique_ips)
        metrics[2].metric("Cache hits", processing_stats.cache_hits)
        metrics[3].metric("API calls", processing_stats.api_calls)
        metrics[4].metric("Invalid IPs", processing_stats.invalid_ips)
        metrics[5].metric("Blank IPs", processing_stats.blank_ips)

        st.dataframe(processed_dataframe.head(20), use_container_width=True)
        st.download_button(
            label="Download CSV with City column",
            data=processed_dataframe.to_csv(index=False).encode("utf-8"),
            file_name=st.session_state["output_name"],
            mime="text/csv",
        )


def _initialize_session_state() -> None:
    defaults: dict[str, Any] = {
        "uploaded_filename": None,
        "processed_dataframe": None,
        "processing_stats": None,
        "output_name": None,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def _clear_processed_state(uploaded_filename: str) -> None:
    st.session_state["uploaded_filename"] = uploaded_filename
    st.session_state["processed_dataframe"] = None
    st.session_state["processing_stats"] = None
    st.session_state["output_name"] = None


if __name__ == "__main__":
    main()
