import json
import hashlib
import pandas as pd
import streamlit as st
from openai import OpenAI


# =====================================================
# CONFIGURATION
# =====================================================

APP_TITLE = "DERMA-RESEARCH AI"

# KEEP FALSE UNTIL API BILLING IS ACTIVATED
AI_BILLING_ENABLED = False

# Current model name shown in OpenAI Python API reference
OPENAI_MODEL = "gpt-6.2-sol"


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

if "ai_results" not in st.session_state:
    st.session_state.ai_results = {}

if "review_data" not in st.session_state:
    st.session_state.review_data = {}


# =====================================================
# HEADER
# =====================================================

st.title("🔬 DERMA-RESEARCH AI")

st.subheader(
    "AI-Powered Literature Screening Assistant"
)

st.markdown(
    """
    A research decision-support tool designed to assist
    systematic review abstract screening in dermatology.
    """
)

st.info(
    "AI recommendations are preliminary. "
    "All final screening decisions require human verification."
)

st.divider()


# =====================================================
# 1. UPLOAD RESEARCH ABSTRACTS
# =====================================================

st.header("1. Upload Research Abstracts")

uploaded_file = st.file_uploader(
    "Upload a CSV file containing research abstracts",
    type=["csv"]
)

if uploaded_file is not None:

    if st.button("Load Research Studies"):

        try:

            df = pd.read_csv(uploaded_file)

            df.columns = df.columns.str.strip()

            required_columns = ["Title", "Abstract"]

            missing_columns = [
                col for col in required_columns
                if col not in df.columns
            ]

            if missing_columns:

                st.error(
                    "Missing columns: "
                    + ", ".join(missing_columns)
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

                df["Study_ID"] = df["Study_ID"].astype(str)

                df["Decision"] = "Pending"
                df["Reason"] = ""

                st.session_state.studies = df

                st.session_state.ai_results = {}

                st.session_state.review_data = {}

                st.success(
                    f"{len(df)} studies loaded successfully!"
                )

        except Exception as error:

            st.error(
                f"Unable to process CSV: {error}"
            )


# =====================================================
# 2. ELIGIBILITY CRITERIA
# =====================================================

st.divider()

st.header("2. Define Eligibility Criteria")

col1, col2 = st.columns(2)

with col1:

    inclusion = st.text_area(
        "Inclusion Criteria",
        placeholder=(
            "Example:\n"
            "1. Human studies\n"
            "2. Patients with vitiligo\n"
            "3. Clinical studies\n"
            "4. Original research"
        ),
        height=180
    )

with col2:

    exclusion = st.text_area(
        "Exclusion Criteria",
        placeholder=(
            "Example:\n"
            "1. Animal studies\n"
            "2. Case reports\n"
            "3. Review articles\n"
            "4. Conference abstracts"
        ),
        height=180
    )


# =====================================================
# 3. API STATUS
# =====================================================

st.divider()

st.header("3. AI Screening Engine")

api_ready = False

try:

    api_key = st.secrets.get("OPENAI_API_KEY")

    if api_key:
        api_ready = True

except Exception:

    api_ready = False


if api_ready:

    st.success("OpenAI API key detected.")

else:

    st.warning("OpenAI API key not detected.")


if AI_BILLING_ENABLED:

    st.warning(
        "AI screening is enabled. Confirm API billing "
        "and model access before making requests."
    )

else:

    st.warning(
        "AI SCREENING LOCKED. No paid API requests "
        "can be made in this version."
    )


# =====================================================
# 4. DUPLICATE DETECTION
# =====================================================

def get_fingerprint(title, abstract):

    text = (
        str(title).strip().lower()
        + " "
        + str(abstract).strip().lower()
    )

    return hashlib.sha256(
        text.encode("utf-8")
    ).hexdigest()


# =====================================================
# 5. AI SCREENING FUNCTION
# =====================================================

def screen_abstract(
    title,
    abstract,
    inclusion,
    exclusion
):

    if not AI_BILLING_ENABLED:
        raise RuntimeError("AI screening is locked.")

    if not api_ready:
        raise RuntimeError("API key is unavailable.")

    client = OpenAI(
        api_key=st.secrets["OPENAI_API_KEY"]
    )

    prompt = f"""
You are a systematic review screening assistant
specialising in dermatology research.

Assess the study using ONLY the supplied information.

INCLUSION CRITERIA:
{inclusion}

EXCLUSION CRITERIA:
{exclusion}

TITLE:
{title}

ABSTRACT:
{abstract}

RULES:

1. Never invent study information.
2. Recommend Include, Exclude, or Maybe.
3. Use Maybe if eligibility is uncertain.
4. Explain the inclusion criteria assessment.
5. Explain the exclusion criteria assessment.
6. Quote relevant evidence from the abstract.
7. Identify missing information.
8. Human reviewers make final decisions.

Return valid JSON with these fields:

{{
    "decision": "Include, Exclude, or Maybe",
    "reason": "Explanation",
    "inclusion_assessment": "Assessment",
    "exclusion_assessment": "Assessment",
    "evidence": "Supporting abstract text",
    "missing_information": "Missing details",
    "uncertainty": "Low, Moderate, or High"
}}
"""

    response = client.responses.create(
        model=OPENAI_MODEL,
        input=prompt,
        text={
            "format": {
                "type": "json_object"
            }
        },
        max_output_tokens=900,
        store=False
    )

    result = json.loads(response.output_text)

    valid_decisions = [
        "Include",
        "Exclude",
        "Maybe"
    ]

    if result.get("decision") not in valid_decisions:

        result["decision"] = "Maybe"

    return result


# =====================================================
# 6. SCREENING WORKSPACE
# =====================================================

st.divider()

st.header("4. Screening Workspace")

if st.session_state.studies is None:

    st.info(
        "Upload a CSV file and load studies to begin."
    )

else:

    studies = st.session_state.studies.copy()

    total_studies = len(studies)

    st.metric(
        "Total studies uploaded",
        total_studies
    )

    # -----------------------------------------------
    # DUPLICATE DETECTION
    # -----------------------------------------------

    fingerprints = studies.apply(
        lambda row: get_fingerprint(
            row["Title"],
            row["Abstract"]
        ),
        axis=1
    )

    duplicate_count = int(
        fingerprints.duplicated(keep="first").sum()
    )

    if duplicate_count > 0:

        st.warning(
            f"{duplicate_count} potential duplicate records found. "
            "Please verify manually."
        )

    else:

        st.success("No exact duplicate records detected.")

    # -----------------------------------------------
    # AI SCREENING BUTTON
    # -----------------------------------------------

    st.subheader("AI Screening Controls")

    can_run = (
        AI_BILLING_ENABLED
        and api_ready
        and bool(inclusion.strip())
        and bool(exclusion.strip())
    )

    if st.button(
        "🧠 Run AI Screening",
        type="primary",
        disabled=not can_run
    ):

        progress = st.progress(0)

        status = st.empty()

        for index, row in studies.iterrows():

            study_id = str(row["Study_ID"])

            status.write(
                f"Screening study {index + 1} "
                f"of {total_studies}"
            )

            try:

                result = screen_abstract(
                    str(row["Title"]),
                    str(row["Abstract"]),
                    inclusion,
                    exclusion
                )

                st.session_state.ai_results[
                    study_id
                ] = result

            except Exception as error:

                st.error(
                    f"Error screening {study_id}: {error}"
                )

                break

            progress.progress(
                (index + 1) / total_studies
            )

        status.success("Screening process finished.")

    # -----------------------------------------------
    # AI RESULTS
    # -----------------------------------------------

    if st.session_state.ai_results:

        st.subheader("AI Screening Recommendations")

        for study_id, result in (
            st.session_state.ai_results.items()
        ):

            matching = studies[
                studies["Study_ID"] == study_id
            ]

            if matching.empty:
                continue

            title = matching.iloc[0]["Title"]

            with st.expander(
                f"{study_id} - {title}"
            ):

                st.write(
                    "**AI Recommendation:**",
                    result.get("decision", "Maybe")
                )

                st.write(
                    "**Reason:**",
                    result.get("reason", "")
                )

                st.write(
                    "**Inclusion Assessment:**",
                    result.get("inclusion_assessment", "")
                )

                st.write(
                    "**Exclusion Assessment:**",
                    result.get("exclusion_assessment", "")
                )

                st.write(
                    "**Evidence:**",
                    result.get("evidence", "")
                )

                st.write(
                    "**Missing Information:**",
                    result.get("missing_information", "")
                )

                st.write(
                    "**Uncertainty:**",
                    result.get("uncertainty", "High")
                )

                st.caption(
                    "AI recommendation only. "
                    "Human verification is mandatory."
                )

    # =================================================
    # 7. HUMAN REVIEW
    # =================================================

    st.divider()

    st.header("5. Human Review and Final Decisions")

    review_rows = []

    for _, row in studies.iterrows():

        study_id = str(row["Study_ID"])

        result = st.session_state.ai_results.get(
            study_id,
            {}
        )

        saved_review = st.session_state.review_data.get(
            study_id,
            {
                "Decision": row.get("Decision", "Pending"),
                "Reason": row.get("Reason", "")
            }
        )

        review_rows.append({

            "Study_ID": study_id,

            "Title": row["Title"],

            "Abstract": row["Abstract"],

            "AI Recommendation": result.get(
                "decision",
                "Not screened"
            ),

            "AI Reason": result.get(
                "reason",
                ""
            ),

            "Uncertainty": result.get(
                "uncertainty",
                ""
            ),

            "Decision": saved_review["Decision"],

            "Reason": saved_review["Reason"]

        })

    review_df = pd.DataFrame(review_rows)

    edited = st.data_editor(
        review_df,
        use_container_width=True,
        num_rows="fixed",
        disabled=[
            "Study_ID",
            "Title",
            "Abstract",
            "AI Recommendation",
            "AI Reason",
            "Uncertainty"
        ],
        column_config={

            "Decision": st.column_config.SelectboxColumn(
                "Human Final Decision",
                options=[
                    "Pending",
                    "Include",
                    "Exclude",
                    "Maybe"
                ],
                required=True
            ),

            "Reason": st.column_config.TextColumn(
                "Reviewer Reason"
            )

        }
    )

    # Save reviewer decisions in session state

    for _, row in edited.iterrows():

        study_id = str(row["Study_ID"])

        st.session_state.review_data[study_id] = {

            "Decision": row["Decision"],

            "Reason": row["Reason"]

        }

    # =================================================
    # 8. EXPORT RESULTS
    # =================================================

    st.divider()

    st.header("6. Export Screening Results")

    csv_data = edited.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        label="⬇️ Download Screening Results",
        data=csv_data,
        file_name="DERMA_RESEARCH_AI_results.csv",
        mime="text/csv"
    )


# =====================================================
# FOOTER
# =====================================================

st.divider()

st.caption(
    "DERMA-RESEARCH AI | Version 0.4 | "
    "Research decision-support prototype | "
    "Human verification required"
)