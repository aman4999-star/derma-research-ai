import streamlit as st
import pandas as pd
import json
from openai import OpenAI

# --------------------------------
# PAGE CONFIGURATION
# --------------------------------

st.set_page_config(
    page_title="DERMA-RESEARCH AI",
    page_icon="🔬",
    layout="wide"
)

# --------------------------------
# HEADER
# --------------------------------

st.title("🔬 DERMA-RESEARCH AI")

st.subheader(
    "AI-Powered Literature Screening Assistant"
)

st.markdown("""
An intelligent research assistant designed to support
systematic review abstract screening in dermatology.
""")

st.info(
    "Research decision-support tool. "
    "All AI recommendations require independent human verification."
)

st.divider()

# --------------------------------
# SESSION STATE
# --------------------------------

if "studies" not in st.session_state:
    st.session_state.studies = None

if "results" not in st.session_state:
    st.session_state.results = {}

# --------------------------------
# 1. UPLOAD ABSTRACTS
# --------------------------------

st.header("1. Upload Research Abstracts")

uploaded_file = st.file_uploader(
    "Upload CSV containing research abstracts",
    type=["csv"]
)

if uploaded_file is not None:

    try:
        df = pd.read_csv(uploaded_file)

        required_columns = ["Title", "Abstract"]

        if not all(col in df.columns for col in required_columns):
            st.error(
                "CSV must contain Title and Abstract columns."
            )

        else:
            if st.button("Load Studies"):

                if "Study_ID" not in df.columns:
                    df.insert(
                        0,
                        "Study_ID",
                        [f"S{i+1:03}" for i in range(len(df))]
                    )

                df["Decision"] = "Pending"
                df["Reason"] = ""

                st.session_state.studies = df
                st.session_state.results = {}

                st.success(
                    f"{len(df)} studies loaded successfully!"
                )

    except Exception as e:
        st.error(f"Unable to read CSV: {e}")

# --------------------------------
# 2. ELIGIBILITY CRITERIA
# --------------------------------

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
            "4. Published in English"
        )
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
        )
    )

# --------------------------------
# 3. API STATUS
# --------------------------------

st.divider()

st.header("3. AI Screening Engine")

api_ready = False

try:
    api_key = st.secrets["OPENAI_API_KEY"]

    if api_key:
        api_ready = True

except Exception:
    api_ready = False

if api_ready:

    st.success(
        "API key detected. AI connection is configured."
    )

    st.warning(
        "API billing has not yet been confirmed. "
        "Do not run AI screening until credits are available."
    )

else:

    st.warning(
        "OpenAI API key not detected. "
        "Manual screening remains available."
    )

# --------------------------------
# AI SCREENING FUNCTION
# --------------------------------

def screen_abstract(title, abstract, inclusion, exclusion):

    client = OpenAI(
        api_key=st.secrets["OPENAI_API_KEY"]
    )

    prompt = f"""
You are an academic research screening assistant
supporting systematic reviews in dermatology.

Your task is to assess the supplied study title and abstract
against the eligibility criteria.

IMPORTANT RULES:

1. Use only information supplied in the title and abstract.
2. Never invent missing study details.
3. If information is insufficient, choose MAYBE.
4. Do not make a final research inclusion decision.
5. Clearly explain the reason for your recommendation.
6. Flag uncertainty and missing information.

INCLUSION CRITERIA:
{inclusion}

EXCLUSION CRITERIA:
{exclusion}

STUDY TITLE:
{title}

STUDY ABSTRACT:
{abstract}

Return valid JSON in exactly this structure:

{{
    "decision": "Include, Exclude, or Maybe",
    "reason": "Brief explanation",
    "inclusion_assessment": "Assessment against inclusion criteria",
    "exclusion_assessment": "Assessment against exclusion criteria",
    "missing_information": "Information not available",
    "uncertainty": "Low, Moderate, or High"
}}

Do not include markdown formatting.
"""

    response = client.responses.create(
        model="gpt-6.3-astra",
        input=prompt,
        text={"format": {"type": "json_object"}}
    )

    return json.loads(response.output_text)


# --------------------------------
# 4. SCREENING WORKSPACE
# --------------------------------

st.divider()

st.header("4. Screening Workspace")

if st.session_state.studies is not None:

    studies = st.session_state.studies.copy()

    st.write(
        f"Total studies uploaded: **{len(studies)}**"
    )

    if st.button(
        "🧠 Run AI Screening",
        type="primary"
    ):

        if not api_ready:

            st.error(
                "Please configure your OpenAI API key first."
            )

        elif not inclusion.strip() or not exclusion.strip():

            st.error(
                "Please enter both inclusion and exclusion criteria."
            )

        else:

            st.warning(
                "This action makes paid API requests. "
                "Run only after activating API billing."
            )

            for index, row in studies.iterrows():

                try:

                    with st.spinner(
                        f"Screening study {index + 1}..."
                    ):

                        result = screen_abstract(
                            str(row["Title"]),
                            str(row["Abstract"]),
                            inclusion,
                            exclusion
                        )

                    st.session_state.results[index] = result

                except Exception as e:

                    st.error(
                        f"Error screening study {index + 1}: {e}"
                    )

                    break

            st.success("Screening process completed.")

    # Display AI recommendations

    if st.session_state.results:

        st.subheader("AI Screening Recommendations")

        for index, result in st.session_state.results.items():

            with st.expander(
                f"Study {index + 1}: "
                f"{studies.iloc[index]['Title']}"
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

    # --------------------------------
    # MANUAL REVIEW
    # --------------------------------

    st.subheader("Human Review and Final Decisions")

    for index, result in st.session_state.results.items():

        studies.loc[index, "AI Recommendation"] = (
            result.get("decision", "Maybe")
        )

        studies.loc[index, "AI Reason"] = (
            result.get("reason", "")
        )

    if "AI Recommendation" not in studies.columns:
        studies["AI Recommendation"] = "Not screened"

    if "AI Reason" not in studies.columns:
        studies["AI Reason"] = ""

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
                "Human Decision",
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

    st.session_state.studies = edited

    # --------------------------------
    # EXPORT RESULTS
    # --------------------------------

    st.divider()

    st.subheader("5. Export Screening Results")

    st.download_button(
        "⬇️ Download Screening Results",
        data=edited.to_csv(index=False),
        file_name="DERMA_RESEARCH_AI_results.csv",
        mime="text/csv"
    )

else:

    st.info(
        "Upload a CSV file and load studies to begin screening."
    )

# --------------------------------
# FOOTER
# --------------------------------

st.divider()

st.caption(
    "DERMA-RESEARCH AI | Research screening prototype | "
    "Human verification required"
)