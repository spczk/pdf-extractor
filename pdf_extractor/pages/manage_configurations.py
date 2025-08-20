import streamlit as st
import pandas as pd

from common.models import ExtractionConfig
from common.utils import get_database
from validation import ConfigValidator, ValidationError

st.header("⚙️ Manage Extraction Configurations")

db = get_database()

tab1, tab2 = st.tabs(["View Configurations", "Create New Configuration"])

with tab1:
    st.subheader("Existing Configurations")
    configs = db.get_configs()

    if configs:
        for config in configs:
            with st.expander(f"{config.name} (Created: {config.created_at})"):
                st.write(f"**Description:** {config.description}")
                st.write("**Elements:**")

                df = pd.DataFrame(
                    list(config.elements.items()),
                    columns=["Element Name", "Regex Pattern"],
                )
                st.data_editor(
                    df, use_container_width=True, key=f"config_{config.id}"
                )

                st.button(
                    "Delete Configuration",
                    key=f"delete_{config.id}",
                    on_click=lambda c_id=config.id: db.delete_config(c_id),
                )
    else:
        st.info("No configurations found.")

with tab2:
    st.subheader("Create New Configuration")

    with st.form("new_config", clear_on_submit=True,):
        config_name = st.text_input(
            "Configuration Name*", placeholder="e.g., Custom Invoice Form"
        )
        config_description = st.text_area(
            "Description",
            placeholder="Describe what type of documents this configuration is for...",
        )

        st.write("**Define Extraction Elements:**")

        # Dynamic element creation
        if "num_elements" not in st.session_state:
            st.session_state.num_elements = 1

        elements = {}
        for i in range(st.session_state.num_elements):
            col1, col2 = st.columns(2)
            with col1:
                element_name = st.text_input(
                    f"Element Name {i+1}*",
                    key=f"element_name_{i}",
                    placeholder="e.g., customer_name",
                )
            with col2:
                element_pattern = st.text_input(
                    f"Regex Pattern {i+1}*",
                    key=f"element_pattern_{i}",
                    placeholder="e.g., Customer Name:\\s*([A-Za-z\\s]+)",
                )

            if element_name and element_pattern:
                elements[element_name] = element_pattern

        col1, col2, col3 = st.columns(3)
        with col1:
            if st.form_submit_button("➕ Add Element"):
                st.session_state.num_elements += 1
                st.rerun()

        with col2:
            if (
                st.form_submit_button("➖ Remove Element")
                and st.session_state.num_elements > 1
            ):
                st.session_state.num_elements -= 1
                st.rerun()

        with col3:
            submitted = st.form_submit_button(
                "💾 Save Configuration", type="primary"
            )

        if submitted:
            try:
                ConfigValidator().validate_config_name(config_name)
                ConfigValidator().validate_elements_dict(elements)
                config = ExtractionConfig(
                    id=None,
                    name=config_name,
                    description=config_description or "",
                    elements=elements,
                )
                db.save_config(config)
                st.success(f"Configuration '{config_name}' saved successfully!")
                st.session_state.num_elements = 1
                elements = {}
                st.rerun()
            except ValidationError as ve:
                st.error(f"Configuration Validation error: {str(ve)}")
            except Exception as e:
                st.error(f"Error saving configuration: {str(e)}")
