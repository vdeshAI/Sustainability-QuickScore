import math
from typing import Dict, List, Tuple

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# ---------- Page setup ----------
st.set_page_config(
    page_title="Sustainability QuickScore Lite",
    page_icon="🌱",
    layout="wide",
)


# ---------- Styling ----------
st.markdown(
    """
    <style>
        .main {
            padding-top: 1rem;
        }
        .hero-card {
            padding: 1.25rem 1.4rem;
            border-radius: 18px;
            background: linear-gradient(135deg, #0b6e4f 0%, #1f9d77 55%, #5abf90 100%);
            color: white;
            margin-bottom: 1rem;
            box-shadow: 0 10px 28px rgba(0,0,0,0.12);
        }
        .hero-title {
            font-size: 2rem;
            font-weight: 700;
            margin-bottom: 0.2rem;
        }
        .hero-subtitle {
            font-size: 1rem;
            opacity: 0.95;
        }
        .small-note {
            font-size: 0.88rem;
            color: #4b5563;
        }
        .score-box {
            padding: 1rem;
            border-radius: 16px;
            background: #f8fafc;
            border: 1px solid #e5e7eb;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------- Helpers ----------
def clamp(value: float, low: float = 0, high: float = 100) -> float:
    return max(low, min(high, value))


def get_badge(score: float) -> Tuple[str, str]:
    if score >= 80:
        return "Leader", "🌟"
    if score >= 65:
        return "Good", "✅"
    if score >= 45:
        return "Moderate", "⚠️"
    return "Needs Improvement", "🔧"


def normalize_yes_no(answer: str) -> bool:
    return answer.strip().lower().startswith("y")


def calculate_scores(inputs: Dict) -> Dict[str, float]:
    # Energy score
    energy = 25.0

    energy_source = inputs["energy_source"]
    if energy_source == "Mostly Electric":
        energy += 22
    elif energy_source == "Mixed":
        energy += 12
    else:
        energy += 4

    hvac = inputs["hvac"]
    if hvac == "High-efficiency electric heat pump":
        energy += 22
    elif hvac == "Efficient gas / hybrid system":
        energy += 13
    else:
        energy += 5

    age = inputs["building_age"]
    if age == "Less than 10 years":
        energy += 16
    elif age == "10–25 years":
        energy += 11
    elif age == "26–50 years":
        energy += 6
    else:
        energy += 2

    if normalize_yes_no(inputs["submetering"]):
        energy += 10
    if normalize_yes_no(inputs["energy_star"]):
        energy += 5

    energy = clamp(energy)

    # Water score
    water = 30.0
    if inputs["water_fixtures"] == "High-efficiency fixtures installed widely":
        water += 30
    elif inputs["water_fixtures"] == "Some efficient fixtures":
        water += 18
    else:
        water += 6

    if normalize_yes_no(inputs["leak_program"]):
        water += 20
    if normalize_yes_no(inputs["landscape_efficiency"]):
        water += 15

    water = clamp(water)

    # Waste score
    waste = 25.0
    diversion = inputs["waste_diversion"]
    if diversion == "Robust recycling + organics":
        waste += 30
    elif diversion == "Basic recycling only":
        waste += 16
    else:
        waste += 5

    if normalize_yes_no(inputs["purchasing_policy"]):
        waste += 20
    if normalize_yes_no(inputs["construction_waste"]):
        waste += 15

    waste = clamp(waste)

    # Management & engagement score
    mgmt = 20.0
    if normalize_yes_no(inputs["ghg_tracking"]):
        mgmt += 25
    if normalize_yes_no(inputs["sustainability_plan"]):
        mgmt += 25
    if normalize_yes_no(inputs["staff_training"]):
        mgmt += 15

    building_type = inputs["building_type"]
    if building_type == "Campus / Institution":
        mgmt += 8
    elif building_type == "Commercial / Office":
        mgmt += 6
    else:
        mgmt += 4

    mgmt = clamp(mgmt)

    overall = round(energy * 0.4 + water * 0.2 + waste * 0.2 + mgmt * 0.2, 1)

    return {
        "Energy": round(energy, 1),
        "Water": round(water, 1),
        "Waste": round(waste, 1),
        "Management": round(mgmt, 1),
        "Overall": overall,
    }


def get_recommendations(inputs: Dict, scores: Dict[str, float]) -> List[str]:
    recs: List[str] = []

    if inputs["energy_source"] == "Mostly Fossil Fuel":
        recs.append("Explore phased electrification opportunities for heating, hot water, or cooking loads.")
    if inputs["hvac"] == "Conventional / older system":
        recs.append("Plan an HVAC upgrade roadmap focused on high-efficiency equipment and better controls.")
    if not normalize_yes_no(inputs["submetering"]):
        recs.append("Add submeters or better interval data access to identify system-level savings opportunities.")
    if not normalize_yes_no(inputs["ghg_tracking"]):
        recs.append("Start annual greenhouse gas tracking to create a baseline and measure progress over time.")
    if inputs["water_fixtures"] == "Limited efficiency measures":
        recs.append("Replace older plumbing fixtures with low-flow and sensor-based alternatives where practical.")
    if not normalize_yes_no(inputs["leak_program"]):
        recs.append("Set up a leak detection and response program using periodic inspection or smart metering alerts.")
    if inputs["waste_diversion"] == "Limited waste diversion":
        recs.append("Expand diversion beyond trash by introducing clearly labeled recycling and organics streams.")
    if not normalize_yes_no(inputs["construction_waste"]):
        recs.append("Create a construction and renovation waste handling procedure for reuse, recycling, and vendor accountability.")
    if not normalize_yes_no(inputs["staff_training"]):
        recs.append("Offer periodic occupant or staff awareness training to improve participation in sustainability programs.")
    if not normalize_yes_no(inputs["sustainability_plan"]):
        recs.append("Publish a simple sustainability action plan with measurable annual goals.")

    if not recs:
        recs = [
            "Maintain your current performance and validate results with utility, waste, and water data.",
            "Consider setting more ambitious medium-term goals such as electrification, renewables, or zero-waste pilots.",
            "Share progress internally to keep stakeholders engaged and supportive.",
        ]

    return recs[:6]


def build_summary_table(inputs: Dict, scores: Dict[str, float]) -> pd.DataFrame:
    rows = [
        ("Building Type", inputs["building_type"]),
        ("Floor Area", inputs["floor_area"]),
        ("Primary Energy Source", inputs["energy_source"]),
        ("HVAC", inputs["hvac"]),
        ("Building Age", inputs["building_age"]),
        ("Overall Score", scores["Overall"]),
    ]
    return pd.DataFrame(rows, columns=["Item", "Value"])


def make_radar(scores: Dict[str, float]) -> go.Figure:
    categories = ["Energy", "Water", "Waste", "Management"]
    values = [scores[c] for c in categories]
    values += [values[0]]
    theta = categories + [categories[0]]

    fig = go.Figure()
    fig.add_trace(
        go.Scatterpolar(
            r=values,
            theta=theta,
            fill="toself",
            name="Score",
            line=dict(width=3),
        )
    )
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=False,
        margin=dict(l=20, r=20, t=30, b=20),
        height=430,
    )
    return fig


def make_bar(scores: Dict[str, float]) -> go.Figure:
    df = pd.DataFrame(
        {
            "Category": ["Energy", "Water", "Waste", "Management"],
            "Score": [scores["Energy"], scores["Water"], scores["Waste"], scores["Management"]],
        }
    )
    fig = px.bar(df, x="Category", y="Score", range_y=[0, 100], text="Score")
    fig.update_traces(textposition="outside")
    fig.update_layout(height=380, margin=dict(l=20, r=20, t=30, b=20))
    return fig


def generate_csv(summary_df: pd.DataFrame, scores: Dict[str, float], recs: List[str]) -> bytes:
    export_df = summary_df.copy()
    for idx, rec in enumerate(recs, start=1):
        export_df.loc[len(export_df)] = [f"Recommendation {idx}", rec]
    export_df.loc[len(export_df)] = ["Badge", get_badge(scores["Overall"])[0]]
    return export_df.to_csv(index=False).encode("utf-8")


# ---------- Default state ----------
defaults = {
    "building_type": "Campus / Institution",
    "floor_area": "50,000–200,000 sq ft",
    "energy_source": "Mixed",
    "hvac": "Efficient gas / hybrid system",
    "building_age": "26–50 years",
    "submetering": "Yes",
    "energy_star": "No",
    "water_fixtures": "Some efficient fixtures",
    "leak_program": "Yes",
    "landscape_efficiency": "No",
    "waste_diversion": "Basic recycling only",
    "purchasing_policy": "No",
    "construction_waste": "No",
    "ghg_tracking": "Yes",
    "sustainability_plan": "No",
    "staff_training": "Yes",
}

for key, val in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val


# ---------- Header ----------
st.markdown(
    """
    <div class="hero-card">
        <div class="hero-title">🌱 Sustainability QuickScore Lite</div>
        <div class="hero-subtitle">
            A lightweight Streamlit app to test sustainability scoring, dashboarding, and deployment workflows.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

col_intro1, col_intro2 = st.columns([2.5, 1.5])
with col_intro1:
    st.write(
        "Use this public-safe demo to estimate a building’s high-level sustainability maturity. "
        "The scoring is intentionally simplified for learning, testing, and presentation purposes."
    )
with col_intro2:
    st.caption("Best for: campuses, offices, and multi-building organizations")


# ---------- Sidebar inputs ----------
st.sidebar.header("Configuration")
st.sidebar.caption("Adjust the inputs and click **Run QuickScore**.")

building_type = st.sidebar.selectbox(
    "Building type",
    ["Campus / Institution", "Commercial / Office", "Residential / Multifamily"],
    key="building_type",
)

floor_area = st.sidebar.selectbox(
    "Floor area",
    ["Less than 10,000 sq ft", "10,000–50,000 sq ft", "50,000–200,000 sq ft", "More than 200,000 sq ft"],
    key="floor_area",
)

energy_source = st.sidebar.selectbox(
    "Primary energy source",
    ["Mostly Electric", "Mixed", "Mostly Fossil Fuel"],
    key="energy_source",
)

hvac = st.sidebar.selectbox(
    "HVAC system",
    [
        "High-efficiency electric heat pump",
        "Efficient gas / hybrid system",
        "Conventional / older system",
    ],
    key="hvac",
)

building_age = st.sidebar.selectbox(
    "Building age",
    ["Less than 10 years", "10–25 years", "26–50 years", "More than 50 years"],
    key="building_age",
)

st.sidebar.markdown("---")
st.sidebar.subheader("Energy & Water")
submetering = st.sidebar.radio("Submetering or interval data available?", ["Yes", "No"], key="submetering")
energy_star = st.sidebar.radio("Benchmarking / ENERGY STAR tracking used?", ["Yes", "No"], key="energy_star")
water_fixtures = st.sidebar.selectbox(
    "Water efficiency status",
    ["High-efficiency fixtures installed widely", "Some efficient fixtures", "Limited efficiency measures"],
    key="water_fixtures",
)
leak_program = st.sidebar.radio("Leak detection / leak response program?", ["Yes", "No"], key="leak_program")
landscape_efficiency = st.sidebar.radio(
    "Water-efficient landscaping or irrigation controls?", ["Yes", "No"], key="landscape_efficiency"
)

st.sidebar.markdown("---")
st.sidebar.subheader("Waste & Management")
waste_diversion = st.sidebar.selectbox(
    "Waste diversion program",
    ["Robust recycling + organics", "Basic recycling only", "Limited waste diversion"],
    key="waste_diversion",
)
purchasing_policy = st.sidebar.radio("Sustainable purchasing policy?", ["Yes", "No"], key="purchasing_policy")
construction_waste = st.sidebar.radio("Construction / renovation waste procedure?", ["Yes", "No"], key="construction_waste")
ghg_tracking = st.sidebar.radio("GHG emissions tracking in place?", ["Yes", "No"], key="ghg_tracking")
sustainability_plan = st.sidebar.radio("Published sustainability plan or roadmap?", ["Yes", "No"], key="sustainability_plan")
staff_training = st.sidebar.radio("Staff or occupant sustainability training?", ["Yes", "No"], key="staff_training")

run = st.sidebar.button("Run QuickScore", use_container_width=True)
reset = st.sidebar.button("Reset to Defaults", use_container_width=True)

if reset:
    for key, val in defaults.items():
        st.session_state[key] = val
    st.rerun()


# ---------- Main logic ----------
current_inputs = {
    "building_type": st.session_state["building_type"],
    "floor_area": st.session_state["floor_area"],
    "energy_source": st.session_state["energy_source"],
    "hvac": st.session_state["hvac"],
    "building_age": st.session_state["building_age"],
    "submetering": st.session_state["submetering"],
    "energy_star": st.session_state["energy_star"],
    "water_fixtures": st.session_state["water_fixtures"],
    "leak_program": st.session_state["leak_program"],
    "landscape_efficiency": st.session_state["landscape_efficiency"],
    "waste_diversion": st.session_state["waste_diversion"],
    "purchasing_policy": st.session_state["purchasing_policy"],
    "construction_waste": st.session_state["construction_waste"],
    "ghg_tracking": st.session_state["ghg_tracking"],
    "sustainability_plan": st.session_state["sustainability_plan"],
    "staff_training": st.session_state["staff_training"],
}

if run or "scores" not in st.session_state:
    st.session_state["scores"] = calculate_scores(current_inputs)
    st.session_state["recs"] = get_recommendations(current_inputs, st.session_state["scores"])

scores = st.session_state["scores"]
recs = st.session_state["recs"]
summary_df = build_summary_table(current_inputs, scores)
badge, badge_icon = get_badge(scores["Overall"])


# ---------- KPIs ----------
metric1, metric2, metric3, metric4 = st.columns(4)
metric1.metric("Overall Score", f"{scores['Overall']}/100")
metric2.metric("Performance Tier", f"{badge_icon} {badge}")
metric3.metric("Top Category", max([k for k in scores if k != "Overall"], key=lambda x: scores[x]))
metric4.metric("Improvement Potential", f"{round(100 - scores['Overall'], 1)} pts")


# ---------- Charts ----------
left, right = st.columns([1.2, 1])
with left:
    st.subheader("Category Profile")
    st.plotly_chart(make_radar(scores), use_container_width=True)

with right:
    st.subheader("Category Breakdown")
    st.plotly_chart(make_bar(scores), use_container_width=True)


# ---------- Recommendations and summary ----------
rec_col, sum_col = st.columns([1.3, 1])

with rec_col:
    st.subheader("Priority Recommendations")
    for i, rec in enumerate(recs, start=1):
        st.markdown(f"**{i}.** {rec}")
    st.markdown(
        "<p class='small-note'>These are generic, non-proprietary suggestions suitable for a public demo.</p>",
        unsafe_allow_html=True,
    )

with sum_col:
    st.subheader("Assessment Summary")
    st.dataframe(summary_df, use_container_width=True, hide_index=True)

    csv_data = generate_csv(summary_df, scores, recs)
    st.download_button(
        "Download Summary CSV",
        data=csv_data,
        file_name="sustainability_quickscore_summary.csv",
        mime="text/csv",
        use_container_width=True,
    )


# ---------- Benchmark section ----------
st.subheader("Simple Benchmark View")
benchmark_df = pd.DataFrame(
    {
        "Range": ["0–44", "45–64", "65–79", "80–100"],
        "Interpretation": ["Needs Improvement", "Moderate", "Good", "Leader"],
        "Typical Meaning": [
            "Basic compliance mindset; several gaps remain.",
            "Some structured practices in place.",
            "Consistent sustainability measures across major systems.",
            "Strong maturity and management discipline.",
        ],
    }
)
st.dataframe(benchmark_df, use_container_width=True, hide_index=True)


# ---------- Footer ----------
st.markdown("---")
st.caption(
    "Built in Streamlit as a learning and demonstration app. This version uses simplified logic and is intended for experimentation, not formal certification or investment decisions."
)
