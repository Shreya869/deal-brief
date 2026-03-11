import streamlit as st
import os
from groq import Groq

st.set_page_config(
    page_title="deal brief",
    page_icon="📋",
    layout="centered",
)

st.markdown("""
<style>
    .main { max-width: 750px; }
    h1 { font-size: 1.8rem; font-weight: 700; }
    .subtitle { color: #888; font-size: 0.95rem; margin-top: -10px; margin-bottom: 30px; }
</style>
""", unsafe_allow_html=True)

st.markdown("# 📋 deal brief")
st.markdown('<p class="subtitle">type a company name → get a structured research brief in 30 seconds</p>', unsafe_allow_html=True)

st.markdown("""
<div style="background:#f0f4ff; border-radius:8px; padding:12px 16px; font-size:0.88rem; color:#444; margin-bottom:20px;">
a junior analyst takes 2-3 hours to build a first-pass research brief. this does it in 30 seconds.
use it as a starting point — then verify the numbers.
</div>
""", unsafe_allow_html=True)


def get_client():
    api_key = st.secrets.get("GROQ_API_KEY", None) if hasattr(st, "secrets") else None
    if not api_key:
        api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        return None
    return Groq(api_key=api_key)


SYSTEM_PROMPT = """You are a senior research analyst at a top-tier investment bank. You produce first-pass research briefs that are used by deal teams to quickly understand a company before a meeting or initial diligence call.

Your briefs are:
- Specific, not generic
- Honest about what is known vs estimated
- Useful to someone with 5 minutes before a call
- Written the way a sharp analyst writes, not a marketing person

You clearly mark any estimates or inferences as [ESTIMATED] so the reader knows what to verify."""

BRIEF_PROMPT = """Generate a structured research brief for: {company}
Sector: {sector}
Deal context: {deal_type}
Additional context: {extra_context}

Structure your brief with these exact sections:

## company snapshot
2-3 sentences: what this company does, who it serves, and what makes it notable. No fluff.

## business model
How does it make money? Revenue streams, pricing model, unit economics if known. Mark estimates clearly.

## scale & traction
Key numbers: revenue (or ARR), growth rate, headcount, customers, geographic footprint. Use [ESTIMATED] where you are inferring. Include funding history if relevant.

## the core value proposition
What problem does it solve and for whom? What would the customer do without it? Why is this company the answer?

## competitive landscape
Who are the 3-5 closest competitors? Where does this company sit relative to them? What is the moat (if any)?

## key risks
The 3-5 things that could go wrong. Be honest — generic risks like "competition" are not useful. Be specific to this company.

## deal angles & questions to explore
Given the deal context ({deal_type}), what are the 3-5 most important things to pressure-test in diligence? What would a skeptic focus on?

## what to find out on the first call
The 5 specific questions you would ask in a 30-minute intro call.

---
Note: be specific. if you do not know something, say so clearly rather than making it up. mark estimates as [ESTIMATED]."""


col1, col2 = st.columns([2, 1])
with col1:
    company = st.text_input("company name", placeholder="e.g. Stripe, Notion, a competitor you are researching")
with col2:
    sector = st.text_input("sector", placeholder="e.g. FinTech, SaaS, Healthcare")

deal_type = st.selectbox(
    "deal context",
    [
        "Initial research / first look",
        "Buy-side M&A — potential acquisition",
        "Sell-side M&A — representing the company",
        "Equity raise / fundraise diligence",
        "Competitive analysis",
        "Partnership / commercial due diligence",
        "IPO / public markets research",
    ]
)

extra_context = st.text_area(
    "any additional context (optional)",
    placeholder="e.g. we are meeting the CEO next week, focus on their enterprise motion; or they just raised a $50M Series C",
    height=80,
)

if st.button("generate brief", type="primary", use_container_width=True):
    if not company.strip():
        st.error("enter a company name")
    else:
        client = get_client()
        if not client:
            st.error("groq api key not configured")
            st.stop()

        with st.status(f"researching {company}...") as status:
            try:
                prompt = BRIEF_PROMPT.format(
                    company=company.strip(),
                    sector=sector.strip() if sector.strip() else "not specified",
                    deal_type=deal_type,
                    extra_context=extra_context.strip() if extra_context.strip() else "none provided",
                )

                response = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.2,
                    max_tokens=2500,
                )
                brief = response.choices[0].message.content
                status.update(label="brief ready ✓", state="complete")
            except Exception as e:
                st.error(f"failed: {e}")
                st.stop()

        st.markdown("---")
        st.markdown(f"### research brief — {company}")
        st.caption(f"context: {deal_type} | generated in seconds | verify key numbers before use")
        st.markdown(brief)

        st.markdown("---")
        col1, col2 = st.columns(2)
        with col1:
            st.download_button(
                "download as .txt",
                brief,
                file_name=f"brief-{company.lower().replace(' ', '-')}.txt",
                mime="text/plain",
                use_container_width=True,
            )
        with col2:
            st.download_button(
                "download as .md",
                brief,
                file_name=f"brief-{company.lower().replace(' ', '-')}.md",
                mime="text/markdown",
                use_container_width=True,
            )
