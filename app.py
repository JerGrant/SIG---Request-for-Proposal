import streamlit as st

from utils.llm import (
    generate_business_summary,
    generate_first_pass_draft,
    generate_risk_review,
    generate_safer_client_ready_draft,
    get_api_key,
    get_model,
)
from utils.retrieval import build_sources_text, get_top_matches, load_json
from utils.scoring import confidence_label

st.set_page_config(page_title="SIG RFP Copilot", page_icon="📄", layout="wide")


@st.cache_data
def load_data():
    capabilities = load_json("data/capabilities.json")
    case_studies = load_json("data/case_studies.json")
    governance_rules = load_json("data/governance_rules.json")
    sample_rfps = load_json("data/sample_rfps.json")
    return capabilities, case_studies, governance_rules, sample_rfps


def build_top_recommendation(safer_client_ready_draft: str, risk_review: str) -> list[str]:
    recommendations: list[str] = []

    if safer_client_ready_draft:
        recommendations.append("Use the recommended client-ready draft for external review.")

    risk_text = (risk_review or "").lower()

    if "implementation" in risk_text:
        recommendations.append("Verify implementation-related wording before external use.")

    if "public university" in risk_text:
        recommendations.append('Confirm whether "public university" is approved external language.')

    if not recommendations:
        recommendations.append("Use the revised draft and complete final human review before external use.")

    return recommendations


def build_headline_risk_summary(
    risk_review: str,
    deterministic_risk_flags: list[str],
    safer_client_ready_draft: str,
) -> tuple[str, str, str]:
    risk_text = (risk_review or "").lower()

    if deterministic_risk_flags:
        top_risk = deterministic_risk_flags[0]
    elif "plural" in risk_text or "breadth" in risk_text or "overgeneral" in risk_text:
        top_risk = "The draft may overstate breadth beyond the approved evidence."
    elif "implementation" in risk_text:
        top_risk = "Implementation-related language may be broader than the approved materials support."
    elif "public university" in risk_text:
        top_risk = 'The phrase "public university" should be confirmed as approved external wording.'
    elif risk_review:
        top_risk = "Some client-facing wording should be narrowed before external use."
    else:
        top_risk = "No major headline risk detected."

    if safer_client_ready_draft:
        recommended_fix = "Use the recommended client-ready draft instead of the raw first-pass draft."
    elif "implementation" in risk_text:
        recommended_fix = "Narrow implementation claims and keep language tied to approved evidence."
    else:
        recommended_fix = "Tighten broad claims and verify wording against approved materials."

    if "public university" in risk_text and "implementation" in risk_text:
        reviewer_action = 'Confirm both implementation wording and whether "public university" is approved.'
    elif "public university" in risk_text:
        reviewer_action = 'Confirm whether "public university" is permitted for external proposal language.'
    elif "implementation" in risk_text:
        reviewer_action = "Verify whether implementation support/planning is explicitly documented."
    else:
        reviewer_action = "Do a final check that all claims map directly to approved source content."

    return top_risk, recommended_fix, reviewer_action


capabilities_data, case_studies_data, governance_rules_data, sample_rfps_data = load_data()

st.title("SIG RFP Copilot")
st.caption("AI-assisted proposal drafting for higher-ed consulting")

st.markdown(
    """
    **Purpose:** Help proposal teams draft first-pass RFP responses faster using approved
    capability content, case studies, and governance guardrails.
    """
)

with st.container():
    st.markdown("### Executive Summary")
    col_exec_1, col_exec_2, col_exec_3 = st.columns(3)
    with col_exec_1:
        st.metric("Use Case", "RFP Proposal Support")
    with col_exec_2:
        st.metric("Target Users", "Sales / Delivery")
    with col_exec_3:
        st.metric("Estimated Time Saved", "30–45 mins")

api_key_present = bool(get_api_key())
model_name = get_model()

if api_key_present:
    st.success(f"OpenAI connected. Model: {model_name}")
else:
    st.warning(
        "OpenAI API key not detected. Add OPENAI_API_KEY to your .env file to enable AI draft generation."
    )

tab1, tab2, tab3 = st.tabs(["RFP Intake", "Draft Response", "Review & Risk"])

with tab1:
    st.subheader("RFP Intake")

    selected_sample = st.selectbox(
        "Optional: Load a sample RFP question",
        ["-- Select a sample --"] + sample_rfps_data,
    )

    default_question = ""
    if selected_sample != "-- Select a sample --":
        default_question = selected_sample

    question = st.text_area(
        "RFP Question",
        value=default_question,
        height=180,
        placeholder="Paste an RFP question here...",
    )

    col1, col2 = st.columns(2)

    with col1:
        service_area = st.selectbox(
            "Service Area",
            [
                "ERP Modernization",
                "SIS Transformation",
                "CRM",
                "Cybersecurity",
                "Managed Services",
                "Digital Transformation",
            ],
        )

    with col2:
        institution_type = st.selectbox(
            "Institution Type",
            [
                "University",
                "Community College",
                "Private College",
                "Public University",
                "Other",
            ],
        )

    contains_sensitive = st.checkbox("Contains sensitive or confidential information")

    generate_clicked = st.button("Generate Draft")

    if generate_clicked:
        trimmed_question = question.strip()

        if not trimmed_question:
            st.error("Please enter an RFP question before generating a draft.")
        else:
            capability_matches = get_top_matches(
                query=trimmed_question,
                items=capabilities_data,
                top_n=3,
                service_area=service_area,
            )

            case_study_matches = get_top_matches(
                query=trimmed_question,
                items=case_studies_data,
                top_n=3,
                service_area=service_area,
            )

            total_matches = len(capability_matches) + len(case_study_matches)

            missing_info: list[str] = []
            if len(capability_matches) == 0:
                missing_info.append("No closely matched approved capability content was found.")
            if len(case_study_matches) == 0:
                missing_info.append("No closely matched case study content was found.")
            if total_matches < 2:
                missing_info.append("More approved source content may be needed before drafting externally.")

            confidence = confidence_label(total_matches)
            sources_text = build_sources_text(capability_matches, case_study_matches)

            draft_response = ""
            risk_review = ""
            safer_client_ready_draft = ""
            business_summary = ""
            llm_error = ""

            if sources_text and api_key_present:
                try:
                    with st.spinner("Generating AI-assisted draft response..."):
                        draft_response = generate_first_pass_draft(
                            question=trimmed_question,
                            service_area=service_area,
                            institution_type=institution_type,
                            sources_text=sources_text,
                        )

                    with st.spinner("Reviewing draft for risk and governance concerns..."):
                        risk_review = generate_risk_review(draft_response)

                    with st.spinner("Generating safer client-ready draft..."):
                        safer_client_ready_draft = generate_safer_client_ready_draft(
                            question=trimmed_question,
                            service_area=service_area,
                            institution_type=institution_type,
                            sources_text=sources_text,
                            draft=draft_response,
                            risk_review=risk_review,
                        )

                    with st.spinner("Preparing executive-ready summary..."):
                        summary_source_text = safer_client_ready_draft or draft_response
                        business_summary = generate_business_summary(
                            question=trimmed_question,
                            sources_text=sources_text,
                            draft=summary_source_text,
                            confidence=confidence,
                        )
                except Exception as ex:
                    llm_error = str(ex)
            elif not api_key_present:
                llm_error = "OpenAI API key missing. Retrieval worked, but AI draft generation is disabled."
            elif not sources_text:
                llm_error = "No source text available to send to the model."

            st.session_state["question"] = trimmed_question
            st.session_state["service_area"] = service_area
            st.session_state["institution_type"] = institution_type
            st.session_state["contains_sensitive"] = contains_sensitive
            st.session_state["capability_matches"] = capability_matches
            st.session_state["case_study_matches"] = case_study_matches
            st.session_state["total_matches"] = total_matches
            st.session_state["missing_info"] = missing_info
            st.session_state["confidence"] = confidence
            st.session_state["sources_text"] = sources_text
            st.session_state["draft_response"] = draft_response
            st.session_state["risk_review"] = risk_review
            st.session_state["safer_client_ready_draft"] = safer_client_ready_draft
            st.session_state["business_summary"] = business_summary
            st.session_state["llm_error"] = llm_error

            if draft_response:
                st.success("AI draft generation complete. Review the Draft Response and Review & Risk tabs.")
            else:
                st.warning("Retrieval completed, but AI draft generation did not finish.")
                if llm_error:
                    st.info(llm_error)

with tab2:
    st.subheader("Draft Response")

    if "question" not in st.session_state:
        st.info("Enter an RFP question in the Intake tab first.")
    else:
        capability_matches = st.session_state.get("capability_matches", [])
        case_study_matches = st.session_state.get("case_study_matches", [])
        confidence = st.session_state.get("confidence", "Very Low")
        missing_info = st.session_state.get("missing_info", [])
        question_value = st.session_state.get("question", "")
        sources_text = st.session_state.get("sources_text", "")
        draft_response = st.session_state.get("draft_response", "")
        safer_client_ready_draft = st.session_state.get("safer_client_ready_draft", "")
        business_summary = st.session_state.get("business_summary", "")
        risk_review = st.session_state.get("risk_review", "")
        llm_error = st.session_state.get("llm_error", "")

        st.markdown("### First-Pass Draft")
        if draft_response:
            st.write(draft_response)
        else:
            st.warning("No AI draft is available yet.")
            if llm_error:
                st.info(llm_error)

        st.markdown("### Recommended Client-Ready Draft")
        if safer_client_ready_draft:
            top_recommendations = build_top_recommendation(
                safer_client_ready_draft=safer_client_ready_draft,
                risk_review=risk_review,
            )

            with st.container(border=True):
                st.markdown("**Top Recommendation**")
                for recommendation in top_recommendations:
                    st.write(f"- {recommendation}")

            st.info("Use this as the safer starting point for client-facing review.")
            st.write(safer_client_ready_draft)

            download_col_1, download_col_2 = st.columns(2)
            with download_col_1:
                st.download_button(
                    label="Download First-Pass Draft",
                    data=draft_response,
                    file_name="sig_rfp_copilot_first_pass_draft.txt",
                    mime="text/plain",
                    key="download_first_pass_draft",
                )
            with download_col_2:
                st.download_button(
                    label="Download Recommended Client-Ready Draft",
                    data=safer_client_ready_draft,
                    file_name="sig_rfp_copilot_recommended_client_ready_draft.txt",
                    mime="text/plain",
                    key="download_safer_client_ready_draft",
                )
        else:
            st.write("Recommended client-ready draft will appear here after successful AI generation.")
            if llm_error:
                st.info(llm_error)

        st.markdown("### Executive Summary")
        if business_summary:
            st.write(business_summary)
        else:
            st.write("Executive summary will appear here after successful AI generation.")

        st.markdown("### Sources Used")

        if capability_matches:
            st.markdown("#### Capability Matches")
            for item in capability_matches:
                with st.expander(f"{item.get('title', 'Untitled Capability')}"):
                    st.write(f"**Service Area:** {item.get('service_area', 'N/A')}")
                    st.write(f"**Description:** {item.get('description', 'No description provided.')}")
                    approved_claims = item.get("approved_claims", [])
                    if approved_claims:
                        st.write("**Approved Claims:**")
                        for claim in approved_claims:
                            st.write(f"- {claim}")

        if case_study_matches:
            st.markdown("#### Case Study Matches")
            for item in case_study_matches:
                with st.expander(f"{item.get('title', 'Untitled Case Study')}"):
                    st.write(f"**Service Area:** {item.get('service_area', 'N/A')}")
                    st.write(f"**Client Type:** {item.get('client_type', 'N/A')}")
                    st.write(f"**Challenge:** {item.get('challenge', 'No challenge provided.')}")
                    st.write(f"**Work Performed:** {item.get('work_performed', 'No work performed provided.')}")
                    st.write(f"**Outcome:** {item.get('outcome', 'No outcome provided.')}")

        if not capability_matches and not case_study_matches:
            st.write("No sources matched the query.")

        st.markdown("### Missing Information")
        if missing_info:
            for item in missing_info:
                st.write(f"- {item}")
        else:
            st.write("No major retrieval gaps detected for this draft.")

        st.markdown("### Confidence Level")
        st.write(confidence)

        with st.expander("Technical Details / Prompt Context"):
            if sources_text:
                st.code(sources_text)
            else:
                st.write("No source payload available.")

        st.markdown("### Current Question")
        st.code(question_value)

with tab3:
    st.subheader("Review & Risk")

    if "question" not in st.session_state:
        st.info("Generate a draft first.")
    else:
        total_matches = st.session_state.get("total_matches", 0)
        contains_sensitive_value = st.session_state.get("contains_sensitive", False)
        confidence = st.session_state.get("confidence", "Very Low")
        risk_review = st.session_state.get("risk_review", "")
        safer_client_ready_draft = st.session_state.get("safer_client_ready_draft", "")
        llm_error = st.session_state.get("llm_error", "")

        deterministic_risk_flags: list[str] = []

        if total_matches == 0:
            deterministic_risk_flags.append("No matching sources found. Drafting would be high risk.")
        elif total_matches == 1:
            deterministic_risk_flags.append("Limited source coverage. Response may be incomplete.")
        elif confidence in {"Low", "Very Low"}:
            deterministic_risk_flags.append("Confidence is low. Human review should be especially strict.")

        if contains_sensitive_value:
            deterministic_risk_flags.append("User indicated sensitive or confidential information may be involved.")

        top_risk, recommended_fix, reviewer_action = build_headline_risk_summary(
            risk_review=risk_review,
            deterministic_risk_flags=deterministic_risk_flags,
            safer_client_ready_draft=safer_client_ready_draft,
        )

        st.markdown("### Risk Headline")
        col_risk_1, col_risk_2, col_risk_3 = st.columns(3)
        with col_risk_1:
            st.markdown("**Top Risk**")
            st.write(top_risk)
        with col_risk_2:
            st.markdown("**Recommended Fix**")
            st.write(recommended_fix)
        with col_risk_3:
            st.markdown("**Reviewer Action**")
            st.write(reviewer_action)

        st.markdown("### Retrieval-Stage Risk Flags")
        if deterministic_risk_flags:
            for flag in deterministic_risk_flags:
                st.write(f"- {flag}")
        else:
            st.write("No major retrieval-stage risk flags detected.")

        st.markdown("### Detailed AI Risk Review")
        if risk_review:
            with st.expander("Show detailed AI risk review", expanded=False):
                st.write(risk_review)
        else:
            st.write("AI risk review will appear here after successful draft generation.")
            if llm_error:
                st.info(llm_error)

        st.markdown("### Safer Revision Status")
        if safer_client_ready_draft:
            st.success(
                "A recommended client-ready draft is available in the Draft Response tab. Use that version for review instead of the raw first-pass draft."
            )
        else:
            st.write("No recommended client-ready draft is available yet.")

        st.markdown("### Governance Warnings")
        for rule in governance_rules_data:
            st.write(f"- {rule}")

        st.markdown("### Human Review Checklist")
        st.write("- Verify claims against approved source content.")
        st.write("- Confirm no confidential or client-specific data is included.")
        st.write("- Confirm service language is appropriate for external proposal use.")
        st.write("- Ensure outcomes and metrics are not overstated.")
        st.write("- Require final human approval before external submission.")

        st.markdown("### Estimated Time Saved")
        st.write("30–45 minutes per response (rough estimate)")

st.caption("Drafts are generated from approved source material and require human review before external use.")