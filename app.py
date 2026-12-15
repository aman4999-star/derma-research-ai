import hashlib
import pandas as pd
import streamlit as st


# =====================================================
# CONFIGURATION
# =====================================================

APP_TITLE = "DERMA-RESEARCH AI"

DECISIONS = ["Include", "Exclude", "Maybe"]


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


# =====================================================
# HEADER
# =====================================================

st.title("🔬 DERMA-RESEARCH AI")

st.subheader(
    "AI-Powered Literature Screening Assistant"
)

st.markdown(
    """
    A research decision-support prototype designed
    for systematic review screening in dermatology.
    """
)

st.info(
    "This prototype supports human reviewers. "
    "It does not make final eligibility decisions."
)

st.divider()


# =====================================================
# 1. UPLOAD RESEARCH ABSTRACTS
# =====================================================

st.header("1. Upload Research Abstracts")

uploaded_file = st.file_uploader(
    "Upload a CSV file containing research abstracts",
    type=["csv"],
    key="study_upload"
)

if uploaded_file is not None:

    if st.button("Load Research Studies"):

        try:

            df = pd.read_csv(uploaded_file)

            df.columns = df.columns.str.strip()

            required_columns = ["Title", "Abstract"]

            missing_columns = [
                column
                for column in required_columns
                if column not in df.columns
            ]

            if missing_columns:

                st.error(
                    "Missing required columns: "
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

                df["Study_ID"] = (
                    df["Study_ID"].astype(str).str.strip()
                )

                if (df["Study_ID"] == "").any():

                    st.error(
                        "Some Study_ID values are empty. "
                        "Please correct the CSV."
                    )

                elif df["Study_ID"].duplicated().any():

                    st.error(
                        "Duplicate Study_ID values detected. "
                        "Please make every Study_ID unique."
                    )

                else:

                    st.session_state.studies = df.copy()

                    st.session_state.review_data = {}

                    st.success(
                        f"{len(df)} studies loaded successfully!"
                    )

        except Exception as error:

            st.error(
                f"Unable to read CSV: {error}"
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
        height=160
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
        height=160
    )


# =====================================================
# 3. AI SCREENING STATUS
# =====================================================

st.divider()

st.header("3. AI Screening Engine")

st.warning(
    "AI screening is currently locked. "
    "OpenAI API billing has not been activated. "
    "No paid API requests will be made."
)

st.caption(
    "The research validation module can be developed "
    "without API credits."
)


# =====================================================
# 4. DUPLICATE DETECTION FUNCTION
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
        lambda row: create_fingerprint(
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
            f"{duplicate_count} potential exact duplicate "
            "records detected. Verify them manually."
        )

    else:

        st.success(
            "No exact duplicate records detected."
        )

    # -----------------------------------------------
    # HUMAN REVIEW TABLE
    # -----------------------------------------------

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
                ],
                required=True
            ),

            "Reviewer Reason": st.column_config.TextColumn(
                "Reviewer Reason"
            )

        }
    )

    # -----------------------------------------------
    # SAVE HUMAN REVIEW DECISIONS
    # -----------------------------------------------

    for _, row in edited_df.iterrows():

        study_id = str(row["Study_ID"])

        st.session_state.review_data[study_id] = {

            "Decision": row["Human Decision"],

            "Reason": row["Reviewer Reason"]

        }

    # -----------------------------------------------
    # REVIEW PROGRESS
    # -----------------------------------------------

    completed = sum(
        1
        for value in st.session_state.review_data.values()
        if value["Decision"] != "Pending"
    )

    st.metric(
        "Studies reviewed",
        f"{completed}/{total_studies}"
    )


# =====================================================
# 6. VALIDATION MODULE
# =====================================================

st.divider()

st.header("5. Research Validation Module")

st.markdown(
    """
    Compare independently adjudicated human decisions
    against actual AI screening recommendations.
    
    Required CSV columns:

    - Study_ID
    - Human_Decision
    - AI_Decision
    """
)

st.warning(
    "Use genuine, independently labelled validation data. "
    "Do not enter invented AI predictions as research results."
)


# =====================================================
# VALIDATION TEMPLATE DOWNLOAD
# =====================================================

template_df = pd.DataFrame({

    "Study_ID": ["S001", "S002", "S003"],

    "Human_Decision": [
        "Include",
        "Exclude",
        "Maybe"
    ],

    "AI_Decision": [
        "Include",
        "Exclude",
        "Maybe"
    ]

})

template_csv = template_df.to_csv(
    index=False
).encode("utf-8")

st.download_button(
    "Download Validation CSV Template",
    data=template_csv,
    file_name="validation_template.csv",
    mime="text/csv"
)


# =====================================================
# VALIDATION DATA UPLOAD
# =====================================================

validation_file = st.file_uploader(
    "Upload your validation dataset",
    type=["csv"],
    key="validation_upload"
)

if validation_file is not None:

    try:

        validation_df = pd.read_csv(validation_file)

        validation_df.columns = (
            validation_df.columns.str.strip()
        )

        required_columns = [
            "Study_ID",
            "Human_Decision",
            "AI_Decision"
        ]

        missing_columns = [
            column
            for column in required_columns
            if column not in validation_df.columns
        ]

        if missing_columns:

            st.error(
                "Missing columns: "
                + ", ".join(missing_columns)
            )

        elif validation_df.empty:

            st.error("The validation file is empty.")

        else:

            validation_df = validation_df[
                required_columns
            ].copy()

            # ---------------------------------------
            # VALIDATE ROWS
            # ---------------------------------------

            validation_df = validation_df.dropna()

            for column in [
                "Study_ID",
                "Human_Decision",
                "AI_Decision"
            ]:

                validation_df[column] = (
                    validation_df[column]
                    .astype(str)
                    .str.strip()
                )

            validation_df["Human_Decision"] = (
                validation_df["Human_Decision"].str.title()
            )

            validation_df["AI_Decision"] = (
                validation_df["AI_Decision"].str.title()
            )

            valid_rows = (

                validation_df["Human_Decision"].isin(DECISIONS)

                & validation_df["AI_Decision"].isin(DECISIONS)

                & (validation_df["Study_ID"] != "")

            )

            invalid_count = int(
                (~valid_rows).sum()
            )

            validation_df = validation_df[
                valid_rows
            ].copy()

            if invalid_count > 0:

                st.warning(
                    f"{invalid_count} invalid rows were excluded."
                )

            # ---------------------------------------
            # DUPLICATE ID CHECK
            # ---------------------------------------

            if validation_df["Study_ID"].duplicated().any():

                st.error(
                    "Duplicate Study_ID values found. "
                    "Please correct your validation CSV."
                )

            elif validation_df.empty:

                st.error(
                    "No valid validation records available."
                )

            else:

                st.success(
                    f"{len(validation_df)} valid records loaded."
                )

                st.subheader("Validation Dataset")

                st.dataframe(
                    validation_df,
                    use_container_width=True
                )

                # ===================================
                # CONFUSION MATRIX
                # ===================================

                st.subheader("Confusion Matrix")

                matrix = pd.crosstab(
                    validation_df["Human_Decision"],
                    validation_df["AI_Decision"],
                    rownames=["Human Reference"],
                    colnames=["AI Prediction"]
                ).reindex(
                    index=DECISIONS,
                    columns=DECISIONS,
                    fill_value=0
                )

                st.dataframe(
                    matrix,
                    use_container_width=True
                )

                # ===================================
                # ACCURACY AND COHEN'S KAPPA
                # ===================================

                st.subheader("Agreement Metrics")

                total = len(validation_df)

                agreement = int(
                    (
                        validation_df["Human_Decision"]
                        == validation_df["AI_Decision"]
                    ).sum()
                )

                accuracy = agreement / total

                observed_agreement = accuracy

                human_counts = (
                    validation_df["Human_Decision"]
                    .value_counts()
                )

                ai_counts = (
                    validation_df["AI_Decision"]
                    .value_counts()
                )

                expected_agreement = sum(

                    (
                        human_counts.get(label, 0)
                        / total
                    )
                    *
                    (
                        ai_counts.get(label, 0)
                        / total
                    )

                    for label in DECISIONS

                )

                if expected_agreement == 1:

                    kappa = None

                else:

                    kappa = (
                        observed_agreement
                        - expected_agreement
                    ) / (
                        1 - expected_agreement
                    )

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Overall Accuracy",
                    f"{accuracy * 100:.1f}%"
                )

                col2.metric(
                    "Exact Agreement",
                    f"{agreement}/{total}"
                )

                col3.metric(
                    "Cohen's Kappa",
                    (
                        "Not estimable"
                        if kappa is None
                        else f"{kappa:.3f}"
                    )
                )

                # ===================================
                # BINARY SCREENING METRICS
                # ===================================

                st.divider()

                st.subheader(
                    "Binary Screening Performance"
                )

                st.caption(
                    "Include is treated as positive and Exclude "
                    "as negative. Records containing Maybe in "
                    "either decision are excluded from these "
                    "binary calculations and counted separately."
                )

                binary_df = validation_df[

                    validation_df["Human_Decision"].isin(
                        ["Include", "Exclude"]
                    )

                    &

                    validation_df["AI_Decision"].isin(
                        ["Include", "Exclude"]
                    )

                ].copy()

                excluded_maybe = (
                    total - len(binary_df)
                )

                if binary_df.empty:

                    st.info(
                        "No definite Include/Exclude pairs "
                        "available for binary analysis."
                    )

                else:

                    tp = int(
                        (
                            (binary_df["Human_Decision"] == "Include")
                            &
                            (binary_df["AI_Decision"] == "Include")
                        ).sum()
                    )

                    tn = int(
                        (
                            (binary_df["Human_Decision"] == "Exclude")
                            &
                            (binary_df["AI_Decision"] == "Exclude")
                        ).sum()
                    )

                    fp = int(
                        (
                            (binary_df["Human_Decision"] == "Exclude")
                            &
                            (binary_df["AI_Decision"] == "Include")
                        ).sum()
                    )

                    fn = int(
                        (
                            (binary_df["Human_Decision"] == "Include")
                            &
                            (binary_df["AI_Decision"] == "Exclude")
                        ).sum()
                    )

                    sensitivity = (
                        tp / (tp + fn)
                        if (tp + fn) > 0
                        else None
                    )

                    specificity = (
                        tn / (tn + fp)
                        if (tn + fp) > 0
                        else None
                    )

                    precision = (
                        tp / (tp + fp)
                        if (tp + fp) > 0
                        else None
                    )

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Sensitivity",
                        (
                            "Not estimable"
                            if sensitivity is None
                            else f"{sensitivity * 100:.1f}%"
                        )
                    )

                    col2.metric(
                        "Specificity",
                        (
                            "Not estimable"
                            if specificity is None
                            else f"{specificity * 100:.1f}%"
                        )
                    )

                    col3.metric(
                        "Precision",
                        (
                            "Not estimable"
                            if precision is None
                            else f"{precision * 100:.1f}%"
                        )
                    )

                    st.write(
                        f"True Positives: {tp} | "
                        f"True Negatives: {tn} | "
                        f"False Positives: {fp} | "
                        f"False Negatives: {fn}"
                    )

                    st.write(
                        f"Records excluded from binary "
                        f"analysis due to Maybe decisions: "
                        f"{excluded_maybe}"
                    )

                # ===================================
                # EXPORT VALIDATION DATA
                # ===================================

                st.divider()

                st.subheader("Export Validation Results")

                output_csv = validation_df.to_csv(
                    index=False
                ).encode("utf-8")

                st.download_button(
                    "Download Validation Results",
                    data=output_csv,
                    file_name="derma_validation_results.csv",
                    mime="text/csv"
                )

    except Exception as error:

        st.error(
            f"Validation analysis failed: {error}"
        )


# =====================================================
# FOOTER
# =====================================================

st.divider()

st.caption(
    "DERMA-RESEARCH AI | V0.5 | "
    "Research validation prototype | "
    "Human verification required"
)