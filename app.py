import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="DERMA-RESEARCH AI",
    page_icon="🔬",
    layout="wide"
)

st.title("🔬 DERMA-RESEARCH AI")

st.subheader(
    "AI-Powered Literature Screening Assistant"
)

st.markdown("""
Your research companion for systematic reviews
and evidence synthesis in dermatology.
""")

st.divider()

st.header("1. Upload Research Abstracts")

uploaded_file = st.file_uploader(
    "Upload a CSV file containing research abstracts",
    type=["csv"]
)

st.header("2. Define Eligibility Criteria")

col1, col2 = st.columns(2)

with col1:
    inclusion = st.text_area(
        "Inclusion Criteria",
        placeholder="Example: Human studies, vitiligo patients..."
    )

with col2:
    exclusion = st.text_area(
        "Exclusion Criteria",
        placeholder="Example: Animal studies, case reports..."
    )

st.divider()

if uploaded_file is not None:

    try:
        df = pd.read_csv(uploaded_file)

        st.success("Research file uploaded successfully!")

        st.write("Preview of uploaded studies:")

        st.dataframe(df, use_container_width=True)

        if st.button("Prepare Studies for Screening"):

            st.session_state["studies"] = df.copy()

            st.success(
                f"{len(df)} studies ready for screening."
            )

    except Exception as e:
        st.error(f"Unable to read CSV: {e}")

st.header("3. Screening Workspace")

if "studies" in st.session_state:

    studies = st.session_state["studies"].copy()

    if "Decision" not in studies.columns:
        studies["Decision"] = "Pending"

    if "Reason" not in studies.columns:
        studies["Reason"] = ""

    edited = st.data_editor(
        studies,
        use_container_width=True,
        num_rows="fixed",
        disabled=[
            col for col in studies.columns
            if col not in ["Decision", "Reason"]
        ],
        column_config={
            "Decision": st.column_config.SelectboxColumn(
                "Decision",
                options=["Pending", "Include", "Exclude", "Maybe"],
                required=True
            )
        }
    )

    st.session_state["studies"] = edited

    st.download_button(
        "Download Screening Results",
        data=edited.to_csv(index=False),
        file_name="derma_screening_results.csv",
        mime="text/csv"
    )

st.divider()

st.caption(
    "DERMA-RESEARCH AI | Research screening prototype"
)
