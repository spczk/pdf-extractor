import streamlit as st
import pandas as pd

from common.utils import get_database

st.header("📈 View Extraction Results")

db = get_database()
results = db.get_results()

if not results:
    st.info("No extraction results found. Process some PDFs first!")

# Filter options
col1, col2 = st.columns(2)
with col1:
    status_filter = st.selectbox(
        "Filter by Status", ["All", "success", "partial", "failed"]
    )
with col2:
    configs = db.get_configs()
    config_names = ["All"] + [
        f"{config.name} (ID: {config.id})" for config in configs
    ]
    config_filter = st.selectbox("Filter by Configuration", config_names)

# Apply filters
filtered_results = results
if status_filter != "All":
    filtered_results = [
        r for r in filtered_results if r.extraction_status == status_filter
    ]

if config_filter != "All":
    config_id = int(config_filter.split("ID: ")[1].split(")")[0])
    filtered_results = [r for r in filtered_results if r.config_id == config_id]

# Display results
if filtered_results:
    st.write(f"Showing {len(filtered_results)} results")

    for result in filtered_results:
        with st.expander(
            f"📄 {result.filename} - {result.extraction_status.upper()} ({result.created_at})"
        ):
            col1, col2 = st.columns(2)

            with col1:
                st.write(f"**Status:** {result.extraction_status}")
                st.write(f"**Configuration ID:** {result.config_id}")
                if result.error_message:
                    st.error(f"Errors: {result.error_message}")

            with col2:
                if result.extracted_data:
                    df = pd.DataFrame(
                        list(result.extracted_data.items()),
                        columns=["Element", "Value"],
                    )
                    st.dataframe(df, use_container_width=True)
else:
    st.info("No results match the selected filters.")
