import hashlib
import pandas as pd
import streamlit as st

st.set_page_config(page_title="DERMA-RESEARCH AI", page_icon="🔬", layout="wide")

DECISIONS = ["Pending", "Include", "Exclude", "Maybe"]
ASSESSMENTS = ["Unassessed", "Yes", "No", "Unclear"]

if "studies" not in st.session_state:
    st.session_state["studies"] = None
if "review" not in st.session_state:
    st.session_state["review"] = {}
if "pico" not in st.session_state:
    st.session_state["pico"] = {}
if "eligibility" not in st.session_state:
    st.session_state["eligibility"] = {}

def digest(title, abstract):
    text = str(title).strip().lower() + " " + str(abstract).strip().lower()
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

st.title("🔬 DERMA-RESEARCH AI")
st.subheader("Research Screening and Evidence Extraction Assistant")
st.write("A structured research support prototype for systematic reviews in dermatology.")
st.info("Human verification is required. Live AI predictions are not enabled in this version.")
st.divider()

# 1. UPLOAD STUDIES

st.header("1. Upload Research Abstracts")
file = st.file_uploader("Upload a CSV with Title and Abstract columns", type=["csv"])

if file is not None and st.button("Load Research Studies"):
    try:
        data = pd.read_csv(file)
        data.columns = data.columns.astype(str).str.strip()
        missing = [c for c in ["Title", "Abstract"] if c not in data.columns]

        if missing:
            st.error("Missing columns: " + ", ".join(missing))
        elif data.empty:
            st.error("The CSV is empty.")
        else:
            data = data.fillna("")
            if "Study_ID" not in data.columns:
                data.insert(0, "Study_ID", [f"S{i+1:03d}" for i in range(len(data))])

            data["Study_ID"] = data["Study_ID"].astype(str).str.strip()

            if (data["Study_ID"] == "").any():
                st.error("Study_ID values cannot be blank.")
            elif data["Study_ID"].duplicated().any():
                st.error("Duplicate Study_ID values found. Make each ID unique.")
            else:
                st.session_state["studies"] = data.copy()
                st.session_state["review"] = {}
                st.session_state["pico"] = {}
                st.session_state["eligibility"] = {}
                st.success(f"Loaded {len(data)} studies.")

    except Exception as exc:
        st.error(f"Could not read the CSV: {exc}")

# 2. ELIGIBILITY CRITERIA

st.divider()
st.header("2. Define Eligibility Criteria")
left, right = st.columns(2)

with left:
    inclusion = st.text_area(
        "Inclusion criteria",
        placeholder="Example: Human studies; patients with vitiligo; original clinical research."
    )

with right:
    exclusion = st.text_area(
        "Exclusion criteria",
        placeholder="Example: Animal studies; case reports; review articles."
    )

# 3. AI STATUS

st.divider()
st.header("3. AI Screening Engine")
st.warning("Live AI screening is not active. No API calls or paid requests are made in this version.")

studies = st.session_state["studies"]

# 4. HUMAN SCREENING

st.divider()
st.header("4. Human Screening Workspace")

if studies is None:
    st.info("Upload and load a CSV file to begin.")
else:
    st.metric("Total studies uploaded", len(studies))

    hashes = studies.apply(lambda r: digest(r["Title"], r["Abstract"]), axis=1)
    dup_count = int(hashes.duplicated(keep="first").sum())

    if dup_count:
        st.warning(f"{dup_count} exact duplicate title/abstract records detected. Verify manually.")
    else:
        st.success("No exact duplicate title/abstract records detected.")

    rows = []
    for _, r in studies.iterrows():
        sid = str(r["Study_ID"])
        saved = st.session_state["review"].get(sid, {"decision": "Pending", "reason": ""})
        rows.append({
            "Study_ID": sid,
            "Title": r["Title"],
            "Abstract": r["Abstract"],
            "AI Recommendation": "Not available",
            "Human Decision": saved["decision"],
            "Reviewer Reason": saved["reason"]
        })

    edited = st.data_editor(
        pd.DataFrame(rows),
        use_container_width=True,
        hide_index=True,
        num_rows="fixed",
        disabled=["Study_ID", "Title", "Abstract", "AI Recommendation"],
        column_config={
            "Human Decision": st.column_config.SelectboxColumn(
                "Human Decision",
                options=DECISIONS,
                required=True
            ),
            "Reviewer Reason": st.column_config.TextColumn("Reviewer Reason")
        },
        key="review_editor"
    )

    for _, r in edited.iterrows():
        st.session_state["review"][str(r["Study_ID"])] = {
            "decision": r["Human Decision"],
            "reason": r["Reviewer Reason"]
        }

    count = sum(
        1 for v in st.session_state["review"].values()
        if v["decision"] != "Pending"
    )
    st.metric("Studies reviewed", f"{count}/{len(studies)}")

# 5. PICO EXTRACTION

st.divider()
st.header("5. PICO Extraction Workspace")
st.caption("Enter PICO information manually. Automated extraction will be added after a real AI model is connected.")

if studies is None:
    st.info("Load studies to use the PICO workspace.")
else:
    for _, r in studies.iterrows():
        sid = str(r["Study_ID"])
        old = st.session_state["pico"].get(sid, {
            "population": "", "intervention": "", "comparator": "",
            "outcome": "", "design": ""
        })

        with st.expander(f"{sid} — {r['Title']}"):
            st.write("Abstract:", r["Abstract"])
            a, b = st.columns(2)

            with a:
                population = st.text_area("P — Population", value=old["population"], key=f"p_{sid}")
                intervention = st.text_area("I — Intervention", value=old["intervention"], key=f"i_{sid}")
                design = st.text_input("Study design", value=old["design"], key=f"d_{sid}")

            with b:
                comparator = st.text_area("C — Comparator", value=old["comparator"], key=f"c_{sid}")
                outcome = st.text_area("O — Outcome", value=old["outcome"], key=f"o_{sid}")

            st.session_state["pico"][sid] = {
                "population": population,
                "intervention": intervention,
                "comparator": comparator,
                "outcome": outcome,
                "design": design
            }

# 6. ELIGIBILITY ASSESSMENT

st.divider()
st.header("6. Criterion-wise Eligibility Assessment")
st.caption("These are manual reviewer assessments, not automated AI assessments.")

if studies is None:
    st.info("Load studies to assess eligibility.")
else:
    for _, r in studies.iterrows():
        sid = str(r["Study_ID"])
        old = st.session_state["eligibility"].get(sid, {
            "human": "Unassessed", "condition": "Unassessed",
            "design": "Unassessed", "inclusion": "Unassessed",
            "exclusion": "Unassessed"
        })

        with st.expander(f"Eligibility — {sid}"):
            a, b = st.columns(2)

            with a:
                human = st.selectbox("Human study?", ASSESSMENTS, index=ASSESSMENTS.index(old["human"]), key=f"eh_{sid}")
                condition = st.selectbox("Target dermatological condition?", ASSESSMENTS, index=ASSESSMENTS.index(old["condition"]), key=f"ec_{sid}")
                design_ok = st.selectbox("Eligible study design?", ASSESSMENTS, index=ASSESSMENTS.index(old["design"]), key=f"ed_{sid}")

            with b:
                inclusion_ok = st.selectbox("Meets inclusion criteria?", ASSESSMENTS, index=ASSESSMENTS.index(old["inclusion"]), key=f"ei_{sid}")
                exclusion_hit = st.selectbox("Meets any exclusion criteria?", ASSESSMENTS, index=ASSESSMENTS.index(old["exclusion"]), key=f"ex_{sid}")

            st.session_state["eligibility"][sid] = {
                "human": human,
                "condition": condition,
                "design": design_ok,
                "inclusion": inclusion_ok,
                "exclusion": exclusion_hit
            }

# 7. EXPORT

st.divider()
st.header("7. Export Research Data")

if studies is None:
    st.info("Load studies to enable export.")
else:
    export_rows = []

    for _, r in studies.iterrows():
        sid = str(r["Study_ID"])
        review = st.session_state["review"].get(sid, {"decision": "Pending", "reason": ""})
        pico = st.session_state["pico"].get(sid, {
            "population": "", "intervention": "", "comparator": "",
            "outcome": "", "design": ""
        })
        elig = st.session_state["eligibility"].get(sid, {
            "human": "Unassessed", "condition": "Unassessed",
            "design": "Unassessed", "inclusion": "Unassessed",
            "exclusion": "Unassessed"
        })

        export_rows.append({
            "Study_ID": sid,
            "Title": r["Title"],
            "Abstract": r["Abstract"],
            "AI_Recommendation": "Not available",
            "Human_Decision": review["decision"],
            "Reviewer_Reason": review["reason"],
            "Population": pico["population"],
            "Intervention": pico["intervention"],
            "Comparator": pico["comparator"],
            "Outcome": pico["outcome"],
            "Study_Design": pico["design"],
            "Human_Study": elig["human"],
            "Target_Condition": elig["condition"],
            "Eligible_Design": elig["design"],
            "Meets_Inclusion": elig["inclusion"],
            "Meets_Exclusion": elig["exclusion"]
        })

    result = pd.DataFrame(export_rows)

    st.download_button(
        "Download Complete Research Dataset",
        data=result.to_csv(index=False).encode("utf-8"),
        file_name="derma_research_complete.csv",
        mime="text/csv"
    )

# FOOTER

st.divider()
st.caption("DERMA-RESEARCH AI | V0.6 | Manual PICO and eligibility workflow | Human verification required")