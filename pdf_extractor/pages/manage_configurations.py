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

                # Display elements based on their format (regex or field-based)
                elements_data = []
                for element_name, element_config in config.elements.items():
                    if isinstance(element_config, str):
                        # Old regex format
                        elements_data.append({
                            "Element Name": element_name,
                            "Type": "Regex Pattern",
                            "Configuration": element_config
                        })
                    else:
                        # New field format
                        keywords = ", ".join(element_config.get('keywords', []))
                        data_type = element_config.get('data_type', 'text')
                        position = element_config.get('position_hint', 'right')
                        config_str = f"Keywords: {keywords} | Type: {data_type} | Position: {position}"
                        
                        if element_config.get('form_field_names'):
                            form_fields = ", ".join(element_config['form_field_names'])
                            config_str += f" | Form Fields: {form_fields}"
                        elements_data.append({
                            "Element Name": element_name,
                            "Type": "Field Definition",
                            "Configuration": config_str
                        })

                if elements_data:
                    df = pd.DataFrame(elements_data)
                    st.dataframe(df, use_container_width=True)

                st.button(
                    "Delete Configuration",
                    key=f"delete_{config.id}",
                    on_click=lambda c_id=config.id: db.delete_config(c_id),
                )
    else:
        st.info("No configurations found.")

with tab2:
    st.subheader("Create New Configuration")

    # Configuration format selection
    config_format = st.radio(
        "Configuration Format",
        ["Field-based (Recommended)", "Regex-based (Legacy)"],
        help="Field-based uses document layout analysis, while regex-based uses pattern matching"
    )
    
    use_field_format = config_format.startswith("Field-based")

    with st.form("new_config", clear_on_submit=True):
        config_name = st.text_input(
            "Configuration Name*", placeholder="e.g., Custom Invoice Form"
        )
        config_description = st.text_area(
            "Description",
            placeholder="Describe what type of documents this configuration is for...",
        )

        st.write("**Define Extraction Elements:**")
        
        if use_field_format:
            st.info("💡 Field-based extraction uses keywords and layout analysis to find values near labels in the document.")

        # Dynamic element creation
        if "num_elements" not in st.session_state:
            st.session_state.num_elements = 1

        elements = {}
        for i in range(st.session_state.num_elements):
            st.write(f"**Element {i+1}:**")
            
            element_name = st.text_input(
                f"Element Name {i+1}*",
                key=f"element_name_{i}",
                placeholder="e.g., customer_name",
            )

            if use_field_format:
                # Field-based configuration
                col1, col2 = st.columns(2)
                with col1:
                    keywords_input = st.text_input(
                        f"Label Keywords {i+1}",
                        key=f"element_keywords_{i}",
                        placeholder="Customer Name, Name, Client",
                        help="Comma-separated keywords to look for as labels in text content"
                    )
                    form_fields_input = st.text_input(
                        f"Form Field Names {i+1}",
                        key=f"element_form_fields_{i}",
                        placeholder="customer_name, client_name",
                        help="Comma-separated form field names (for fillable PDFs)"
                    )
                
                with col2:
                    data_type = st.selectbox(
                        f"Data Type {i+1}",
                        ["text", "number", "date"],
                        key=f"element_type_{i}",
                        help="How to format the extracted value"
                    )
                    position_hint = st.selectbox(
                        f"Value Position {i+1}",
                        ["right", "below"],
                        key=f"element_position_{i}",
                        help="Where to look for the value relative to the label (for text content)"
                    )

                if element_name and (keywords_input or form_fields_input):
                    element_config = {
                        "data_type": data_type,
                        "position_hint": position_hint
                    }
                    
                    if keywords_input:
                        keywords = [k.strip() for k in keywords_input.split(',') if k.strip()]
                        element_config["keywords"] = keywords
                    else:
                        element_config["keywords"] = [element_name.replace('_', ' ')]
                    
                    if form_fields_input:
                        form_fields = [f.strip() for f in form_fields_input.split(',') if f.strip()]
                        element_config["form_field_names"] = form_fields
                    
                    elements[element_name] = element_config
            else:
                # Regex-based configuration
                element_pattern = st.text_input(
                    f"Regex Pattern {i+1}*",
                    key=f"element_pattern_{i}",
                    placeholder="e.g., Customer Name:\\s*([A-Za-z\\s]+)",
                    help="Regular expression pattern to match and extract the value"
                )

                if element_name and element_pattern:
                    elements[element_name] = element_pattern

            st.divider()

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
                if not use_field_format:
                    # For regex format, validate as before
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
