import json
import hashlib

import pandas as pd
import streamlit as st
from openai import OpenAI

=====================================================

CONFIGURATION

=====================================================

APP_TITLE = "DERMA-RESEARCH AI"

SAFETY: Keep False until API billing is activated

AI_BILLING_ENABLED = False

Model documented in the current OpenAI API reference.

Verify model access before enabling paid requests.

OPENAI_MODEL = "gpt-6.2-sol"

st.set_page_config(
page_title=APP_TITLE,
page_icon="🔬",
layout="wide"
)

=====================================================

SESSION STATE

=====================================================

if "studies" not in st.session_state:
st.session_state.studies = None

if "ai_results" not in st.session_state:
st.session_state.ai_results = {}

if "review_decisions" not in st.session_state:
st.session_state.review_decisions = {}

=====================================================

HEADER

=====================================================

st.title("🔬 DERMA-RESEARCH AI")

st.subheader(
"AI-Powered Literature Screening Assistant"
)

st.markdown(
"""
A research decision-support prototype designed to
assist systematic review abstract screening in dermatology.
"""
)

st.info(
"AI recommendations are preliminary. "
"Final eligibility decisions must be made by human reviewers."
)

st.divider()

=====================================================

1. UPLOAD RESEARCH ABSTRACTS

=====================================================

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

        required_columns = ["Title", "Abstract"]

        missing = [
            col for col in required_columns
            if col not in df.columns
        ]

        if missing:

            st.error(
                "Missing required columns: "
                + ", ".join(missing)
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
                        f"S{i+1:03d}"
                        for i in range(len(df))
                    ]
                )

            df["Study_ID"] = (
                df["Study_ID"].astype(str)
            )

            df["Decision"] = "Pending"
            df["Reason"] = ""

            df["AI Recommendation"] = "Not screened"
            df["AI Reason"] = ""
            df["Uncertainty"] = ""

            st.session_state.studies = df

            st.session_state.ai_results = {}

            st.session_state.review_decisions = {}

            st.success(
                f"{len(df)} studies loaded successfully."
            )

    except Exception as e:

        st.error(
            f"Unable to process CSV: {str(e)}"
        )

=====================================================

2. ELIGIBILITY CRITERIA

=====================================================

st.divider()

st.header("2. Define Eligibility Criteria")

col1, col2 = st.columns(2)

with col1:

inclusion = st.text_area(
    "Inclusion Criteria",
    placeholder=(
        "Example:\n"
        "1. Human participants\n"
        "2. Patients with vitiligo\n"
        "3. Clinical studies\n"
        "4. Original research"
    ),
    height=180,
    key="inclusion_criteria"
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
    height=180,
    key="exclusion_criteria"
)

=====================================================

3. API STATUS AND BILLING SAFETY

=====================================================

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

st.warning(
    "OpenAI API key not detected. "
    "Manual screening is still available."
)

if not AI_BILLING_ENABLED:

st.warning(
    "AI SCREENING LOCKED: API billing has not "
    "been activated. No paid AI requests will run."
)

else:

st.success(
    "AI screening switch is enabled. "
    "Confirm billing and model access before use."
)

=====================================================

4. DUPLICATE DETECTION

=====================================================

def create_fingerprint(title, abstract):

text = (
    str(title).strip().lower()
    + " "
    + str(abstract).strip().lower()
)

return hashlib.sha256(
    text.encode("utf-8")
).hexdigest()

=====================================================

5. AI SCREENING FUNCTION

=====================================================

def screen_abstract(
title,
abstract,
inclusion,
exclusion
):

if not AI_BILLING_ENABLED:
    raise RuntimeError(
        "AI screening is locked."
    )

if not api_ready:
    raise RuntimeError(
        "OpenAI API key is unavailable."
    )

client = OpenAI(
    api_key=st.secrets["OPENAI_API_KEY"]
)

prompt = f"""

You are a research screening assistant
supporting systematic reviews in dermatology.

Assess the supplied study against the eligibility criteria.

INCLUSION CRITERIA:
{inclusion}

EXCLUSION CRITERIA:
{exclusion}

TITLE:
{title}

ABSTRACT:
{abstract}

RULES:

1. Use only information present in the title and abstract.
2. Never invent missing study details.
3. Recommend Include, Exclude, or Maybe.
4. Choose Maybe when eligibility cannot be determined.
5. Explain the evidence supporting your recommendation.
6. Identify missing information.
7. Do not make a final human eligibility decision.
8. Distinguish an explicit exclusion criterion from
   information that is simply not reported.

Return valid JSON with these fields:

{{
"decision": "Include, Exclude, or Maybe",
"reason": "Brief explanation",
"inclusion_assessment": "Criterion-wise assessment",
"exclusion_assessment": "Criterion-wise assessment",
"evidence_from_abstract": "Supporting text",
"missing_information": "Information not reported",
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

allowed_decisions = [
    "Include",
    "Exclude",
    "Maybe"
]

if result.get("decision") not in allowed_decisions:

    result["decision"] = "Maybe"

return result

=====================================================

6. SCREENING WORKSPACE

=====================================================

st.divider()

st.header("4. Screening Workspace")

if st.session_state.studies is None:

st.info(
    "Upload a CSV file and load studies to begin."
)

else:

studies = st.session_state.studies.copy()

total = len(studies)

st.metric(
    "Total studies uploaded",
    total
)

# -----------------------------------------------
# DUPLICATE DETECTION
# -----------------------------------------------

studies["Fingerprint"] = studies.apply(
    lambda row: create_fingerprint(
        row["Title"],
        row["Abstract"]
    ),
    axis=1
)

duplicate_count = int(
    studies["Fingerprint"].duplicated(
        keep="first"
    ).sum()
)

if duplicate_count:

    st.warning(
        f"{duplicate_count} potential duplicate "
        "record(s) detected. Verify before exclusion."
    )

else:

    st.success("No exact duplicate records detected.")

# -----------------------------------------------
# AI SCREENING CONTROL
# -----------------------------------------------

st.subheader("AI Screening Controls")

can_run = (
    api_ready
    and AI_BILLING_ENABLED
    and bool(inclusion.strip())
    and bool(exclusion.strip())
)

if not inclusion.strip() or not exclusion.strip():

    st.info(
        "Enter both inclusion and exclusion criteria "
        "before screening."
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
            f"Screening {study_id}: "
            f"{index + 1} of {total}"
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

        except Exception as e:

            st.error(
                f"Screening failed for {study_id}: {str(e)}"
            )

            break

        progress.progress(
            (index + 1) / total
        )

    status.success(
        "Screening process finished."
    )

# -----------------------------------------------
# DISPLAY AI RESULTS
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
            f"{study_id} — {title}"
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
                "**Inclusion assessment:**",
                result.get("inclusion_assessment", "")
            )

            st.write(
                "**Exclusion assessment:**",
                result.get("exclusion_assessment", "")
            )

            st.write(
                "**Evidence from abstract:**",
                result.get("evidence_from_abstract", "")
            )

            st.write(
                "**Missing information:**",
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

# -----------------------------------------------
# HUMAN REVIEW
# -----------------------------------------------

st.divider()

st.subheader("5. Human Review and Final Decisions")

for index, row in studies.iterrows():

    study_id = str(row["Study_ID"])

    result = st.session_state.ai_results.get(
        study_id,
        {}
    )

    studies.loc[index, "AI Recommendation"] = (
        result.get("decision", "Not screened")
    )

    studies.loc[index, "AI Reason"] = (
        result.get("reason", "")
    )

    studies.loc[index, "Uncertainty"] = (
        result.get("uncertainty", "")
    )

    saved = st.session_state.review_decisions.get(
        study_id,
        {
            "Decision": row["Decision"],
            "Reason": row["Reason"]
        }
    )

    studies.loc[index, "Decision"] = (
        saved["Decision"]
    )

    studies.loc[index, "Reason"] = (
        saved["Reason"]
    )

editable_columns = [
    "Decision",
    "Reason"
]

edited = st.data_editor(
    studies.drop(columns=["Fingerprint"]),
    use_container_width=True,
    num_rows="fixed",
    disabled=[
        col for col in studies.columns
        if col not in editable_columns
        and col != "Fingerprint"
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
        )

    }
)

# Save reviewer choices in session state

for _, row in edited.iterrows():

    study_id = str(row["Study_ID"])

    st.session_state.review_decisions[
        study_id
    ] = {
        "Decision": row["Decision"],
        "Reason": row["Reason"]
    }

st.session_state.studies = edited

# -----------------------------------------------
# EXPORT
# -----------------------------------------------

st.divider()

st.header("6. Export Screening Results")

csv_data = edited.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    "⬇️ Download Screening Results",
    data=csv_data,
    file_name="DERMA_RESEARCH_AI_results.csv",
    mime="text/csv"
)

=====================================================

FOOTER

=====================================================

st.divider()

st.caption(
"DERMA-RESEARCH AI | V0.3 Prototype | "
"Human verification required"
)