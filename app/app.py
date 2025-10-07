import json
import streamlit as st
from extractor import extract_from_pdf_stream, DEFAULT_FIELDS_ORDER

st.set_page_config(page_title="Techpack → Form Autofill", page_icon="🧵", layout="centered")

st.title("🧵 Techpack Form Autofill (PDF → Fields)")
st.caption("Upload a techpack PDF, auto-fill the form, edit any field, and download JSON.")

uploaded = st.file_uploader("Upload techpack PDF", type=["pdf"])

# Default form values
form_data = {k: "" for k in DEFAULT_FIELDS_ORDER}

if uploaded:
    pdf_bytes = uploaded.read()
    try:
        parsed = extract_from_pdf_stream(pdf_bytes)
        form_data.update(parsed)
        st.success("✅ Data extracted successfully. You can now review & edit.")
    except Exception as e:
        st.error(f"❌ Failed to extract data: {e}")

# --- Form Section ---
with st.form("techpack_form", clear_on_submit=False):
    col1, col2 = st.columns(2)

    with col1:
        form_data["Nitex Design No."] = st.text_input("Nitex Design No.", form_data["Nitex Design No."])
        form_data["Buyer Design No."] = st.text_input("Buyer Design No.", form_data["Buyer Design No."])
        form_data["Market"] = st.text_input("Market", form_data["Market"])
        form_data["Category"] = st.text_input("Category", form_data["Category"])
        form_data["Fabric Type"] = st.text_input("Fabric Type", form_data["Fabric Type"])
        form_data["Brand"] = st.text_input("Brand", form_data["Brand"])

    with col2:
        form_data["NITEX Design"] = st.text_input("NITEX Design", form_data["NITEX Design"])
        form_data["Designed by"] = st.text_input("Designed by", form_data["Designed by"])
        form_data["Created by"] = st.text_input("Created by", form_data["Created by"])
        form_data["Collection"] = st.text_input("Collection", form_data["Collection"])
        form_data["Season"] = st.text_input("Season", form_data["Season"])
        form_data["Fitting Info"] = st.text_input("Fitting Info", form_data["Fitting Info"])

    submitted = st.form_submit_button("Save values")
    if submitted:
        st.success("✅ Values saved successfully!")

# --- Download Button Only (No Preview) ---
json_bytes = json.dumps(form_data, indent=2, ensure_ascii=False).encode("utf-8")
st.download_button(
    "⬇️ Download JSON",
    data=json_bytes,
    file_name="techpack_fields.json",
    mime="application/json",
)
