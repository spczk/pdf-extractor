import streamlit as st
import pandas as pd

from common.models import ExtractionResult
from common.utils import get_database, get_pdf_processor
from validation import FileValidator, ValidationError


st.header("📤 Extract Data from PDF")

db = get_database()
processor = get_pdf_processor()

# Configuration selection
configs = db.get_configs()
if not configs:
    st.warning(
        "No extraction configurations found. Please create one in the 'Manage Configurations' page."
    )

config_names = [f"{config.name} (ID: {config.id})" for config in configs]
selected_config_idx = st.selectbox(
    "Select Extraction Configuration",
    range(len(config_names)),
    format_func=lambda x: config_names[x],
)
selected_config = configs[selected_config_idx]

# Display selected configuration details
with st.expander("Configuration Details", expanded=False):
    st.write(f"**Name:** {selected_config.name}")
    st.write(f"**Description:** {selected_config.description}")
    st.write("**Extraction Elements:**")
    
    # Display elements based on their format (regex or field-based)
    for element_name, element_config in selected_config.elements.items():
        if isinstance(element_config, str):
            # Old regex format
            st.code(f"🔍 {element_name}: {element_config}")
        else:
            # New field format
            keywords = ", ".join(element_config.get('keywords', []))
            data_type = element_config.get('data_type', 'text')
            position = element_config.get('position_hint', 'right')
            config_text = f"📍 {element_name}:\n  Keywords: {keywords}\n  Type: {data_type}\n  Position: {position}"
            
            if element_config.get('form_field_names'):
                form_fields = ", ".join(element_config['form_field_names'])
                config_text += f"\n  Form Fields: {form_fields}"
            
            st.code(config_text)

# File upload
uploaded_file = st.file_uploader("Upload PDF file", type=["pdf"])

if uploaded_file is not None:
    # Read PDF content
    pdf_content = uploaded_file.read()
    validator = FileValidator().validate_pdf_file(pdf_content)
    st.success(f"File uploaded: {uploaded_file.name}")
    

    if st.button("Extract Data", type="primary"):
        with st.spinner("Processing PDF..."):
            try:
                # Process PDF
                extracted_data, extracted_text, errors = processor.process_pdf(
                    pdf_content, selected_config.elements
                )

                # Determine extraction status
                if not errors and any(extracted_data.values()):
                    status = "success"
                elif errors and any(extracted_data.values()):
                    status = "partial"
                else:
                    status = "failed"

                # Save results to database
                result = ExtractionResult(
                    id=None,
                    config_id=selected_config.id,
                    filename=uploaded_file.name,
                    extracted_data=extracted_data,
                    extraction_status=status,
                    error_message="; ".join(errors) if errors else None,
                )
                result_id = db.save_result(result)

                # Display results
                st.subheader("📊 Extraction Results")

                # Status indicator
                if status == "success":
                    st.success("✅ Extraction completed successfully")
                elif status == "partial":
                    st.warning("⚠️ Extraction partially successful")
                else:
                    st.error("❌ Extraction failed")

                # Results table
                if extracted_data:
                    df = pd.DataFrame(
                        list(extracted_data.items()),
                        columns=["Element", "Extracted Value"],
                    )
                    st.dataframe(df, use_container_width=True)

                    # Download results as CSV
                    csv = df.to_csv(index=False)
                    st.download_button(
                        "💾 Download Results as CSV",
                        csv,
                        file_name=f"extraction_results_{uploaded_file.name}.csv",
                        mime="text/csv",
                    )

                # Show errors if any
                if errors:
                    st.subheader("⚠️ Extraction Issues")
                    for error in errors:
                        st.warning(error)

                # Show extracted text (collapsible)
                with st.expander("📄 Extracted Text Preview", expanded=False):
                    st.text_area("Full extracted text:", extracted_text, height=300)

            except ValidationError as ve:
                st.error(f"File Validation error: {str(ve)}")
            except Exception as e:
                st.error(f"Error processing PDF: {str(e)}")
