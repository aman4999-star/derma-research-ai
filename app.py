import hashlib
import pandas as pd
import streamlit as st


# =====================================================
# CONFIGURATION
# =====================================================

APP_TITLE = "DERMA-RESEARCH AI"

DECISIONS = ["Include", "Exclude", "Maybe"]

ASSESSMENTS = ["Yes", "No", "Unclear"]


# =====================================================
# PAGE SETTINGS
# =====================================================

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🔬",
    layout="wide"
)


# =====================================================
# SESSION STATE
# =====================================================

if "studies" not in st.session_state:
    st.session_state.studies = None

if "review_data" not in st.session_state:
    st.session_state.review_data = {}

if "pico_data" not in st.session_state:
    st.session_state.pico_data = {}


# =====================================================
# HEADER
# =====================================================

st.title("🔬 DERMA-RESEARCH AI")

st.subheader(
    "Research Screening and Evidence Extraction Assistant"
)

st.markdown(
    """
    A structured research support platform for
    systematic reviews in dermatology.
    """
)

st.info(
    "Human verification is required for all screening "
    "and evidence extraction decisions."
)

st.divider()


# =====================================================
# 1. UPLOAD RESEARCH ABSTRACTS
# =====================================================

st.header("1. Upload Research Abstracts")

uploaded_file = st.file_uploader(
    "Upload a CSV containing research abstracts",
    type=["csv"]
)

if uploaded_file is not None:

    if st.button("Load Research Studies"):

        try:

            df = pd.read_csv(uploaded_file)

            df.columns = df.columns.str.strip()

            required = ["Title", "Abstract"]

            missing = [
                col for col in required
                if col not in df.columns
            ]

            if missing:

                st.error(
                    "Missing columns: " + ", ".join(missing)
                )

            elif df.empty:

                st.error("The uploaded CSV is empty.")

            else:

                df = df.fillna("")

                if "Study_ID" not in df.columns:

                    df.insert(
                        0,
                        "Study_ID",
                        [
                            f"S{i + 1:03d}"
                            for i in range(len(df))
                        ]
                    )

                df["Study_ID"] = (
                    df["Study_ID"].astype(str).str.strip()
                )

                if (df["Study_ID"] == "").any():

                    st.error("Empty Study_ID detected.")

                elif df["Study_ID"].duplicated().any():

                    st.error("Duplicate Study_ID detected.")

                else:

                    st.session_state.studies = df.copy()

                    st.session_state.review_data = {}

                    st.session_state.pico_data = {}

                    st.success(
                        f"{len(df)} studies loaded successfully."
                    )

        except Exception as error:

            st.error(f"Upload error: {error}")


# =====================================================
# 2. ELIGIBILITY CRITERIA
# =====================================================

st.divider()

st.header("2. Define Research Eligibility Criteria")

col1, col2 = st.columns(2)

with col1:

    inclusion = st.text_area(
        "Inclusion Criteria",
        placeholder=(
            "Example:\n"
            "Human studies\n"
            "Patients with vitiligo\n"
            "Original clinical research"
        )
    )

with col2:

    exclusion = st.text_area(
        "Exclusion Criteria",
        placeholder=(
            "Example:\n"
            "Animal studies\n"
            "Case reports\n"
            "Review articles"
        )
    )


# =====================================================
# 3. AI ENGINE STATUS
# =====================================================

st.divider()

st.header("3. AI Screening Engine")

st.warning(
    "Live AI screening is currently unavailable because "
    "API billing has not been activated. No paid API "
    "requests will be made."
)

st.caption(
    "PICO extraction and eligibility assessment below "
    "are human-assisted manual workflows in this version."
)


# =====================================================
# 4. DUPLICATE DETECTION
# =====================================================

def create_fingerprint(title, abstract):

    text = (
        str(title).strip().lower()
        + " "
        + str(abstract).strip().lower()
    )

    return hashlib.sha256(
        text.encode("utf-8")
    ).hexdigest()


# =====================================================
# 5. SCREENING WORKSPACE
# =====================================================

st.divider()

st.header("4. Human Screening Workspace")

if st.session_state.studies is None:

    st.info("Upload a CSV file to begin.")

else:

    studies = st.session_state.studies.copy()

    st.metric(
        "Total studies uploaded",
        len(studies)
    )

    fingerprints = studies.apply(
        lambda row: create_fingerprint(
            row["Title"],
            row["Abstract"]
        ),
        axis=1
    )

    duplicates = int(
        fingerprints.duplicated().sum()
    )

    if duplicates:

        st.warning(
            f"{duplicates} potential exact duplicates detected."
        )

    else:

        st.success("No exact duplicate records detected.")

    st.subheader("Human Review and Final Decisions")

    review_rows = []

    for _, row in studies.iterrows():

        study_id = str(row["Study_ID"])

        saved = st.session_state.review_data.get(
            study_id,
            {
                "Decision": "Pending",
                "Reason": ""
            }
        )

        review_rows.append({

            "Study_ID": study_id,

            "Title": row["Title"],

            "Abstract": row["Abstract"],

            "AI Recommendation": "Not available",

            "Human Decision": saved["Decision"],

            "Reviewer Reason": saved["Reason"]

        })

    review_df = pd.DataFrame(review_rows)

    edited_df = st.data_editor(
        review_df,
        use_container_width=True,
        num_rows="fixed",
        disabled=[
            "Study_ID",
            "Title",
            "Abstract",
            "AI Recommendation"
        ],
        column_config={

            "Human Decision": st.column_config.SelectboxColumn(
                "Human Decision",
                options=[
                    "Pending",
                    "Include",
                    "Exclude",
                    "Maybe"
                ]
            )

        }
    )

    for _, row in edited_df.iterrows():

        study_id = str(row["Study_ID"])

        st.session_state.review_data[study_id] = {

            "Decision": row["Human Decision"],

            "Reason": row["Reviewer Reason"]

        }

    completed = sum(
        1
        for item in st.session_state.review_data.values()
        if item["Decision"] != "Pending"
    )

    st.metric(
        "Studies reviewed",
        f"{completed}/{len(studies)}"
    )


# =====================================================
# 6. PICO EXTRACTION WORKSPACE
# =====================================================

st.divider()

st.header("5. PICO Extraction Workspace")

st.markdown(
    """
    Record the PICO components for each study.
    These fields are completed by the human reviewer
    in V0.6.
    """
)

if st.session_state.studies is None:

    st.info("Load studies to access PICO extraction.")

else:

    studies = st.session_state.studies

    for _, row in studies.iterrows():

        study_id = str(row["Study_ID"])

        saved = st.session_state.pico_data.get(
            study_id,
            {
                "Population": "",
                "Intervention": "",
                "Comparator": "",
                "Outcome": "",
                "Study Design": ""
            }
        )

        with st.expander(
            f"{study_id} — {row['Title']}"
        ):

            st.write("Abstract:")
            st.write(row["Abstract"])

            col1, col2 = st.columns(2)

            with col1:

                population = st.text_area(
                    "P — Population",
                    value=saved["Population"],
                    key=f"p_{study_id}"
                )

                intervention = st.text_area(
                    "I — Intervention",
                    value=saved["Intervention"],
                    key=f"i_{study_id}"
                )

            with col2:

                comparator = st.text_area(
                    "C — Comparator",
                    value=saved["Comparator"],
                    key=f"c_{study_id}"
                )

                outcome = st.text_area(
                    "O — Outcomes",
                    value=saved["Outcome"],
                    key=f"o_{study_id}"
                )

            design = st.text_input(
                "Study Design",
                value=saved["Study Design"],
                key=f"d_{study_id}"
            )

            st.session_state.pico_data[study_id] = {

                "Population": population,

                "Intervention": intervention,

                "Comparator": comparator,

                "Outcome": outcome,

                "Study Design": design

            }


# =====================================================
# 7. CRITERION-WISE ELIGIBILITY ASSESSMENT
# =====================================================

st.divider()

st.header("6. Criterion-wise Eligibility Assessment")

st.caption(
    "This is a manual reviewer assessment, not an "
    "automated AI assessment."
)

if st.session_state.studies is None:

    st.info("Load studies to begin eligibility assessment.")

else:

    studies = st.session_state.studies

    for _, row in studies.iterrows():

        study_id = str(row["Study_ID"])

        with st.expander(
            f"Eligibility assessment — {study_id}"
        ):

            existing = st.session_state.review_data.get(
                study_id,
                {}
            )

            human_study = st.selectbox(
                "Is this a human study?",
                ASSESSMENTS,
                key=f"human_{study_id}"
            )

            correct_condition = st.selectbox(
                "Does it address the target dermatological condition?",
                ASSESSMENTS,
                key=f"condition_{study_id}"
            )

            eligible_design = st.selectbox(
                "Is the study design eligible?",
                ASSESSMENTS,
                key=f"design_{study_id}"
            )

            meets_inclusion = st.selectbox(
                "Does it meet inclusion criteria?",
                ASSESSMENTS,
                key=f"inclusion_{study_id}"
            )

            meets_exclusion = st.selectbox(
                "Does it meet any exclusion criteria?",
                ASSESSMENTS,
                key=f"exclusion_{study_id}"
            )

            st.session_state.review_data.setdefault(
                study_id,
                {
                    "Decision": "Pending",
                    "Reason": ""
               