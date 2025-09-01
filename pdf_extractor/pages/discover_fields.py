import streamlit as st
import pandas as pd
import json

from common.utils import get_database
from common.models import ExtractionConfig
from validation import FileValidator, ValidationError
import fitz

st.header("🔍 Discover Form Fields")

st.markdown("""
This tool helps you discover form fields in PDF files, making it easier to create 
extraction configurations for fillable forms.

**How to use:**
1. Upload a PDF file (preferably a filled form)
2. View all discovered form fields
3. Generate a configuration template
4. Save the configuration directly or copy it for manual editing
""")

# File upload
uploaded_file = st.file_uploader(
    "Upload PDF file to analyze", 
    type=["pdf"],
    help="Upload a PDF form to discover all form field names and values"
)

if uploaded_file is not None:
    try:
        # Validate file
        pdf_content = uploaded_file.read()
        validator = FileValidator().validate_pdf_file(pdf_content)
        
        st.success(f"File uploaded: {uploaded_file.name}")
        
        with st.spinner("Analyzing PDF form fields..."):
            # Open PDF and extract form fields
            pdf_document = fitz.open(stream=pdf_content, filetype="pdf")
            
            all_fields = {}
            total_pages = pdf_document.page_count
            
            # Collect form fields from all pages
            for page_num in range(total_pages):
                page = pdf_document[page_num]
                widgets = page.widgets()
                
                for i, widget in enumerate(widgets):
                    field_name = widget.field_name or f"unnamed_field_{i}"
                    field_value = widget.field_value or ""
                    field_type = widget.field_type
                    
                    if field_name not in all_fields:
                        all_fields[field_name] = {
                            'value': field_value,
                            'type': field_type,
                            'pages': []
                        }
                    all_fields[field_name]['pages'].append(page_num + 1)
                    
                    # Update value if current one is filled and stored one is empty
                    if field_value and not all_fields[field_name]['value']:
                        all_fields[field_name]['value'] = field_value
            
            pdf_document.close()
        
        # Display results
        st.subheader("📊 Analysis Results")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Pages", total_pages)
        with col2:
            st.metric("Form Fields Found", len(all_fields))
        with col3:
            filled_fields = sum(1 for field in all_fields.values() if field['value'])
            st.metric("Filled Fields", filled_fields)
        
        if all_fields:
            st.subheader("🗂️ Form Fields Details")
            
            # Create a dataframe for better display
            fields_data = []
            for field_name, info in all_fields.items():
                fields_data.append({
                    "Field Name": field_name,
                    "Value": info['value'] if info['value'] else "(empty)",
                    "Type": info['type'],
                    "Pages": ", ".join(map(str, info['pages'])),
                    "Include in Config": info['value'] != ""  # Default to include filled fields
                })
            
            df = pd.DataFrame(fields_data)
            
            # Allow users to select which fields to include in configuration
            edited_df = st.data_editor(
                df,
                column_config={
                    "Field Name": st.column_config.TextColumn("Field Name", disabled=True),
                    "Value": st.column_config.TextColumn("Current Value", disabled=True),
                    "Type": st.column_config.NumberColumn("Field Type", disabled=True),
                    "Pages": st.column_config.TextColumn("Found on Pages", disabled=True),
                    "Include in Config": st.column_config.CheckboxColumn(
                        "Include in Configuration",
                        help="Check to include this field in the generated configuration"
                    )
                },
                use_container_width=True,
                key="fields_editor"
            )
            
            # Generate configuration template
            st.subheader("⚙️ Generate Configuration")
            
            # Configuration settings
            col1, col2 = st.columns(2)
            with col1:
                config_name = st.text_input(
                    "Configuration Name",
                    value=f"Auto-generated from {uploaded_file.name}",
                    help="Name for the new configuration"
                )
            with col2:
                config_description = st.text_input(
                    "Description",
                    value=f"Auto-generated configuration for {uploaded_file.name}",
                    help="Description of what this configuration does"
                )
            
            # Filter selected fields
            selected_fields = edited_df[edited_df['Include in Config']]
            
            if len(selected_fields) > 0:
                st.write(f"**Configuration will include {len(selected_fields)} fields:**")
                
                # Generate the configuration dictionary
                config_elements = {}
                for _, row in selected_fields.iterrows():
                    field_name = row['Field Name']
                    # Create element name from field name
                    element_name = field_name.lower().replace(' ', '_').replace('-', '_')
                    
                    config_elements[element_name] = {
                        "form_field_names": [field_name],
                        "keywords": [field_name.replace('_', ' ').replace('-', ' ').title()],
                        "data_type": "text",  # Default to text, user can change later
                        "position_hint": "right"
                    }
                
                # Display the configuration as JSON
                st.subheader("📝 Generated Configuration")
                config_json = json.dumps(config_elements, indent=2)
                st.code(config_json, language="json")
                
                # Option to save directly to database
                col1, col2 = st.columns(2)
                
                with col1:
                    if st.button("💾 Save Configuration", type="primary"):
                        try:
                            # Save to database
                            db = get_database()
                            new_config = ExtractionConfig(
                                id=None,
                                name=config_name,
                                description=config_description,
                                elements=config_elements
                            )
                            config_id = db.save_config(new_config)
                            st.success(f"✅ Configuration saved successfully! (ID: {config_id})")
                            st.info("You can now use this configuration in the 'Extract Data' page.")
                            
                        except Exception as e:
                            st.error(f"Error saving configuration: {str(e)}")
                
                with col2:
                    # Copy to clipboard functionality
                    st.download_button(
                        label="📋 Download Configuration JSON",
                        data=config_json,
                        file_name=f"{config_name.replace(' ', '_')}_config.json",
                        mime="application/json",
                        help="Download the configuration as a JSON file"
                    )
            else:
                st.warning("Please select at least one field to include in the configuration.")
                
        else:
            st.info("No form fields found in this PDF. This appears to be a regular PDF with text content only.")
            st.markdown("""
            **Suggestions:**
            - Use the text-based field extraction with keywords instead
            - Go to 'Manage Configurations' to create a configuration with label keywords
            - Make sure the uploaded file is a fillable PDF form
            """)
            
    except ValidationError as ve:
        st.error(f"File validation error: {str(ve)}")
    except Exception as e:
        st.error(f"Error analyzing PDF: {str(e)}")
        st.info("Make sure the uploaded file is a valid PDF.")

# Help section
with st.expander("💡 Tips for Better Results"):
    st.markdown("""
    **For best results:**
    - Upload a filled PDF form (forms with data already entered)
    - Empty form fields might not be detected properly
    - Some PDF forms use different field naming conventions
    - You can manually edit field names in the generated configuration
    
    **If no form fields are found:**
    - The PDF might not be a fillable form
    - Use text-based extraction with keywords instead
    - Check if the PDF has interactive elements
    """)