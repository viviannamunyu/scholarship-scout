
"""
Scholarship Scout — Modern Navy Dashboard

Run from the project root:
    streamlit run app.py
"""

from pathlib import Path
import os
import html

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parent

ALL_CSV = ROOT / "data" / "processed" / "all_extracted_opportunities.csv"
OPEN_CSV = ROOT / "outputs" / "open_relevant_opportunities.csv"

load_dotenv(ROOT / ".env")

NAVY = "#0B1730"
NAVY_LIGHT = "#172A46"
NAVY_MID = "#203A5E"
TEAL = "#35D0C0"
TEAL_DARK = "#087F75"
GOLD = "#F0C36D"
BG = "#0B1730"
WHITE = "#172A46"
TEXT = "#F4F7FC"
MUTED = "#B8C7DA"
BORDER = "#304765"

st.set_page_config(
    page_title="Scholarship Scout",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# 2. CUSTOM VISUAL THEME
# ============================================================

st.markdown(
    f"""
    <style>
    /* Main application: deep navy with high-contrast text */
    .stApp, [data-testid="stAppViewContainer"],
    [data-testid="stMain"], .main {{
        background-color: {BG} !important;
        color: {TEXT} !important;
    }}

    .stMarkdown, .stText, p, li, label, small,
    [data-testid="stCaptionContainer"] {{
        color: {TEXT};
    }}

    [data-testid="stMain"] h1,
    [data-testid="stMain"] h2,
    [data-testid="stMain"] h3,
    [data-testid="stMain"] h4,
    [data-testid="stMain"] h5,
    [data-testid="stMain"] h6 {{
        color: #FFFFFF !important;
    }}

    [data-testid="stMain"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stMain"] [data-testid="stMarkdownContainer"] li {{
        color: #E4ECF7;
    }}

    [data-testid="stHeader"] {{
        background: transparent;
    }}

    .main .block-container {{
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1500px;
    }}

    /* Sidebar */
    [data-testid="stSidebar"] {{
        background: linear-gradient(
            180deg,
            {NAVY} 0%,
            #172944 100%
        );
        border-right: 1px solid #263A58;
    }}

    [data-testid="stSidebar"] * {{
        color: #E9EFF8;
    }}

    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {{
        color: #AFC0D5;
    }}

    [data-testid="stSidebar"] hr {{
        border-color: #344966;
    }}

    [data-testid="stSidebar"] .stRadio label {{
        color: #E9EFF8;
        font-weight: 500;
        padding: 5px 0;
    }}

    [data-testid="stSidebar"] .stRadio label:hover {{
        color: {TEAL};
    }}

    /* Headings */
    h1, h2, h3 {{
        color: #FFFFFF !important;
        font-weight: 700 !important;
        letter-spacing: -0.5px;
    }}

    /* Sidebar headings */
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2 {{
        color: #FFFFFF !important;
    }}

    /* Metric cards */
    [data-testid="stMetric"] {{
        background: {WHITE};
        border: 1px solid {BORDER};
        border-radius: 14px;
        padding: 18px 20px;
        box-shadow: 0 3px 12px rgba(16, 29, 53, 0.045);
        min-height: 115px;
    }}

    [data-testid="stMetricLabel"] {{
        color: {MUTED} !important;
        font-size: 0.88rem !important;
        font-weight: 600 !important;
    }}

    [data-testid="stMetricValue"] {{
        color: #FFFFFF !important;
        font-size: 1.9rem !important;
        font-weight: 750 !important;
    }}

    /* Buttons */
    .stButton > button,
    .stDownloadButton > button,
    .stLinkButton > a {{
        background: {NAVY};
        color: #FFFFFF !important;
        border: 1px solid {NAVY};
        border-radius: 9px;
        font-weight: 600;
        padding: 0.55rem 1rem;
        transition: all 0.2s ease;
    }}

    .stButton > button:hover,
    .stDownloadButton > button:hover,
    .stLinkButton > a:hover {{
        background: {TEAL_DARK};
        border-color: {TEAL_DARK};
        color: #FFFFFF !important;
    }}

    /* Inputs */
    .stTextInput input,
    .stSelectbox div[data-baseweb="select"],
    .stMultiSelect div[data-baseweb="select"] {{
        border-radius: 9px;
    }}

    /* Dataframes */
    [data-testid="stDataFrame"] {{
        border: 1px solid {BORDER};
        border-radius: 12px;
        overflow: hidden;
    }}

    /* Expanders */
    [data-testid="stExpander"] {{
        background: {WHITE};
        border: 1px solid {BORDER};
        border-radius: 11px;
    }}

    /* Inputs, selectors and form controls */
    [data-testid="stMain"] input,
    [data-testid="stMain"] textarea,
    [data-testid="stMain"] [data-baseweb="select"] > div,
    [data-testid="stMain"] [data-baseweb="input"] > div {{
        background-color: #172A46 !important;
        color: #FFFFFF !important;
        border-color: #49617F !important;
    }}

    [data-testid="stMain"] input::placeholder,
    [data-testid="stMain"] textarea::placeholder {{
        color: #B8C7DA !important;
        opacity: 1;
    }}

    [data-testid="stMain"] [data-baseweb="select"] *,
    [data-testid="stMain"] [role="combobox"] {{
        color: #FFFFFF !important;
    }}

    [data-testid="stMain"] [data-testid="stDataFrame"],
    [data-testid="stMain"] [data-testid="stTable"] {{
        background: #172A46 !important;
        border: 1px solid #304765;
        border-radius: 12px;
    }}

    [data-testid="stMain"] [data-testid="stExpander"] summary,
    [data-testid="stMain"] [data-testid="stExpander"] details {{
        color: #F4F7FC !important;
        background: #172A46;
    }}

    /* Alerts */
    [data-testid="stAlert"] {{
        border-radius: 10px;
    }}

    /* Dividers */
    hr {{
        border-color: {BORDER};
    }}

    /* Custom dashboard elements */
    .hero {{
        background: linear-gradient(
            120deg,
            {NAVY} 0%,
            {NAVY_MID} 65%,
            #28516D 100%
        );
        border-radius: 18px;
        padding: 30px 32px;
        color: white;
        margin-bottom: 25px;
        box-shadow: 0 8px 25px rgba(16, 29, 53, 0.12);
    }}

    .hero h1 {{
        color: white !important;
        font-size: 2.1rem;
        margin-bottom: 8px;
    }}

    .hero p {{
        color: #C7D5E7;
        font-size: 1rem;
        margin-bottom: 0;
    }}

    .eyebrow {{
        color: {TEAL} !important;
        font-size: 0.75rem;
        font-weight: 800;
        letter-spacing: 2px;
        text-transform: uppercase;
        margin-bottom: 10px;
    }}

    .section-label {{
        color: #C9D7E8;
        font-size: 0.82rem;
        font-weight: 700;
        letter-spacing: 1px;
        text-transform: uppercase;
        margin-bottom: 12px;
    }}

    .opportunity-card {{
        background: {WHITE};
        border: 1px solid {BORDER};
        border-left: 4px solid {TEAL};
        border-radius: 12px;
        padding: 18px 20px;
        margin-bottom: 12px;
        box-shadow: 0 3px 10px rgba(16, 29, 53, 0.035);
    }}

    .opportunity-card h4 {{
        color: #FFFFFF;
        font-size: 1.05rem;
        margin: 0 0 9px 0;
    }}

    .opportunity-card p {{
        color: {MUTED};
        font-size: 0.85rem;
        margin: 3px 0;
    }}

    .pill {{
        display: inline-block;
        background: #E6F7F5;
        color: {TEAL_DARK};
        border-radius: 20px;
        padding: 4px 10px;
        font-size: 0.72rem;
        font-weight: 700;
        margin-right: 5px;
        margin-top: 6px;
    }}

    .sidebar-brand {{
        padding: 12px 4px 20px 4px;
    }}

    .sidebar-brand .brand-icon {{
        font-size: 2rem;
    }}

    .sidebar-brand .brand-name {{
        font-size: 1.45rem;
        font-weight: 800;
        color: #FFFFFF;
        margin-top: 5px;
    }}

    .sidebar-brand .brand-accent {{
        color: {TEAL};
    }}

    .sidebar-brand .brand-description {{
        font-size: 0.78rem;
        color: #AFC0D5;
        margin-top: 5px;
    }}

    .footer {{
        text-align: center;
        color: {MUTED};
        font-size: 0.78rem;
        padding: 20px 0 5px 0;
    }}

    /* Navigation and content refinements */
    [data-testid="stSidebar"] [data-testid="stRadio"] > label {{
        color: #AFC0D5;
        font-size: 0.72rem;
        font-weight: 800;
        letter-spacing: 1.2px;
    }}

    [data-testid="stSidebar"] [role="radiogroup"] {{
        gap: 5px;
    }}

    [data-testid="stSidebar"] [role="radiogroup"] label {{
        border-radius: 9px;
        padding: 8px 10px;
        transition: background 0.2s ease;
    }}

    [data-testid="stSidebar"] [role="radiogroup"] label:hover {{
        background: rgba(255,255,255,0.08);
    }}

    .stTabs [data-baseweb="tab-list"] {{
        gap: 8px;
    }}

    .stTabs [data-baseweb="tab"] {{
        border-radius: 8px 8px 0 0;
    }}

    .info-panel {{
        background: {WHITE};
        border: 1px solid {BORDER};
        border-radius: 14px;
        padding: 20px 22px;
        box-shadow: 0 3px 12px rgba(16, 29, 53, 0.04);
        height: 100%;
    }}

    .info-panel h3 {{
        color: #FFFFFF !important;
        font-size: 1.05rem;
        margin: 0 0 8px 0;
    }}

    .info-panel p {{
        color: {MUTED};
        font-size: 0.88rem;
        line-height: 1.55;
        margin: 4px 0;
    }}

    .status-pill {{
        display: inline-block;
        border-radius: 20px;
        background: #E7F6F2;
        color: {TEAL_DARK};
        padding: 5px 10px;
        font-size: 0.74rem;
        font-weight: 700;
        margin: 5px 0 8px 0;
    }}

    .muted-note {{
        color: {MUTED};
        font-size: 0.82rem;
    }}

    /* Keep content readable on smaller screens */
    @media (max-width: 768px) {{
        .hero {{
            padding: 22px;
        }}

        .hero h1 {{
            font-size: 1.6rem;
        }}
    }}
    </style>
    """,
    unsafe_allow_html=True
)


# ============================================================
# 3. DATA LOADING
# ============================================================

@st.cache_data
def load_csv(path, modified_time):
    return pd.read_csv(path)


def load_data(path):
    if not path.exists():
        return pd.DataFrame()

    try:
        df = load_csv(str(path), path.stat().st_mtime)

        for col in ["deadline", "posted_date"]:
            if col in df.columns:
                df[col + "_parsed"] = pd.to_datetime(
                    df[col],
                    errors="coerce"
                )

        return df

    except Exception as error:
        st.error(f"Could not load {path.name}: {error}")
        return pd.DataFrame()


all_data = load_data(ALL_CSV)
open_data = load_data(OPEN_CSV)


if all_data.empty and open_data.empty:
    st.markdown(
        f"""
        <div class="hero">
            <div class="eyebrow">Opportunity discovery system</div>
            <h1>🎓 Scholarship Scout</h1>
            <p>Your gateway to academic and professional opportunities.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.error(
        "No processed opportunity data was found. "
        "Run the pipeline first using: python main.py"
    )
    st.stop()


if all_data.empty:
    all_data = open_data.copy()
    st.warning(
        "Using the filtered CSV because the full dataset is unavailable."
    )

if open_data.empty:
    st.warning(
        "The open/relevant CSV is missing. "
        "Run python main.py to generate it."
    )


# ============================================================
# 4. HELPER FUNCTIONS
# ============================================================

def options_for(df, column):
    if column not in df.columns:
        return []

    values = (
        df[column]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    return sorted(v for v in values.unique() if v)


def value_or_default(row, column):
    value = row.get(column, "")

    if pd.isna(value) or str(value).strip() == "":
        return "Not stated"

    return str(value)


def section_header(title, subtitle):
    st.markdown(
        f"""
        <div style="margin-bottom:22px;">
            <div class="eyebrow">Scholarship Scout</div>
            <h1 style="margin-bottom:5px;">{html.escape(title)}</h1>
            <p style="color:{MUTED};margin-top:0;">
                {html.escape(subtitle)}
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )


def hero():
    st.markdown(
        """
        <div class="hero">
            <div class="eyebrow">YOUR NEXT OPPORTUNITY STARTS HERE</div>
            <h1>🎓 Scholarship Scout</h1>
            <p>
                Discover scholarships, funding opportunities and academic
                programmes. Find your next step.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )


def plot_layout(fig, height=380):
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="Arial, sans-serif",
            color="#F4F7FC",
            size=12
        ),
        title_font=dict(
            color="#FFFFFF",
            size=17
        ),
        margin=dict(l=20, r=20, t=55, b=30),
        hoverlabel=dict(
            bgcolor=NAVY,
            font_color=WHITE
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)"
        )
    )

    fig.update_xaxes(
        showgrid=True,
        gridcolor="#304765",
        zeroline=False
    )

    fig.update_yaxes(
        showgrid=True,
        gridcolor="#304765",
        zeroline=False
    )

    return fig


def filtered_opportunities(
    df,
    keyword,
    types,
    levels,
    fields,
    eligibility,
    funding,
    deadline_status
):
    result = df.copy()

    if keyword.strip():
        columns = [
            "title", "provider", "field",
            "opportunity_type", "level",
            "eligibility", "funding"
        ]

        columns = [c for c in columns if c in result.columns]

        mask = pd.Series(False, index=result.index)

        for col in columns:
            mask |= result[col].astype(str).str.contains(
                keyword,
                case=False,
                na=False,
                regex=False
            )

        result = result[mask]

    filters = {
        "opportunity_type": types,
        "level": levels,
        "field": fields,
        "eligibility": eligibility,
        "funding": funding
    }

    for column, selected in filters.items():
        if selected and column in result.columns:
            result = result[
                result[column].isin(selected)
            ]

    if "deadline_parsed" in result.columns:
        today = pd.Timestamp.today().normalize()
        dated = result["deadline_parsed"].notna()

        if deadline_status == "Upcoming":
            result = result[
                dated & (result["deadline_parsed"] >= today)
            ]

        elif deadline_status == "Past":
            result = result[
                dated & (result["deadline_parsed"] < today)
            ]

        elif deadline_status == "No parsed date":
            result = result[~dated]

        result = result.sort_values(
            "deadline_parsed",
            na_position="last"
        )

    return result


def opportunity_card(row):
    title = html.escape(value_or_default(row, "title"))
    provider = html.escape(value_or_default(row, "provider"))
    level = html.escape(value_or_default(row, "level"))
    deadline = html.escape(value_or_default(row, "deadline"))
    funding = html.escape(value_or_default(row, "funding"))
    opportunity_type = html.escape(
        value_or_default(row, "opportunity_type")
    )

    st.markdown(
        f"""
        <div class="opportunity-card">
            <h4>{title}</h4>
            <p><strong>Provider:</strong> {provider}</p>
            <p><strong>Deadline:</strong> {deadline}</p>
            <span class="pill">{level}</span>
            <span class="pill">{opportunity_type}</span>
            <span class="pill">{funding}</span>
        </div>
        """,
        unsafe_allow_html=True
    )


# ============================================================
# 5. SIDEBAR NAVIGATION
# ============================================================

with st.sidebar:

    st.markdown(
        f"""
        <div class="sidebar-brand">
            <div class="brand-icon">🎓</div>
            <div class="brand-name">
                Scholarship <span class="brand-accent">Scout</span>
            </div>
            <div class="brand-description">
                Opportunity Discovery System
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.divider()

    main_menu = st.radio(
        "MAIN MENU",
        [
            "Dashboard",
            "Opportunities",
            "Insights & settings"
        ],
        label_visibility="visible"
    )

    # Keep the main menu short, while retaining access to every feature.
    if main_menu == "Dashboard":
        section = "Dashboard"
    elif main_menu == "Opportunities":
        section = st.radio(
            "OPPORTUNITY TOOLS",
            ["Explore opportunities", "Opportunity details"],
            label_visibility="visible"
        )
    else:
        section = st.radio(
            "MORE TOOLS",
            ["Visual analytics", "Data management", "Email and settings"],
            label_visibility="visible"
        )

    st.divider()

    st.markdown(
        f"""
        <div style="font-size:0.78rem;color:#AFC0D5;">
            <p>📡 <strong>Data source</strong></p>
            <p>Opportunities for Africans</p>
            <p style="margin-top:20px;">
                Always verify information with the original provider.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )


# ============================================================
# SECTION 1: DASHBOARD
# ============================================================

if section == "Dashboard":

    hero()

    today = pd.Timestamp.today().normalize()

    if "deadline_parsed" in open_data.columns:

        dated = open_data["deadline_parsed"].notna()

        upcoming = open_data[
            dated & (open_data["deadline_parsed"] >= today)
        ]

        past = open_data[
            dated & (open_data["deadline_parsed"] < today)
        ]

    else:
        upcoming = pd.DataFrame()
        past = pd.DataFrame()

    st.markdown(
        '<div class="section-label">Your opportunity overview</div>',
        unsafe_allow_html=True
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Total extracted",
        f"{len(all_data):,}",
        help="All opportunities collected and processed."
    )

    c2.metric(
        "Open relevant",
        f"{len(open_data):,}",
        help="Opportunities retained by your filtering pipeline."
    )

    c3.metric(
        "Upcoming deadlines",
        f"{len(upcoming):,}",
        help="Opportunities with parsed deadlines today or later."
    )

    c4.metric(
        "Past deadlines",
        f"{len(past):,}",
        help="Opportunities with deadlines before today."
    )

    st.markdown("---")

    left, right = st.columns([1.55, 1])

    with left:

        st.subheader("⏳ Closest upcoming deadlines")

        if not upcoming.empty:

            columns = [
                "deadline", "title", "provider",
                "opportunity_type", "field", "link"
            ]

            columns = [
                c for c in columns if c in upcoming.columns
            ]

            st.dataframe(
                upcoming.sort_values(
                    "deadline_parsed"
                )[columns].head(10),
                width="stretch",
                hide_index=True
            )

        else:
            st.info("No upcoming dated opportunities were found.")

    with right:

        st.subheader("📊 Opportunity distribution")

        if "opportunity_type" in all_data.columns:

            counts = (
                all_data["opportunity_type"]
                .replace("", "Not classified")
                .fillna("Not classified")
                .value_counts()
                .reset_index()
            )

            counts.columns = ["Type", "Count"]

            fig = px.pie(
                counts,
                names="Type",
                values="Count",
                hole=0.62,
                color_discrete_sequence=[
                    NAVY, TEAL, GOLD,
                    "#6285B0", "#8B9BB0", "#A5D6D0"
                ]
            )

            fig.update_traces(
                textposition="inside",
                textinfo="percent",
                hole=0.62
            )

            fig = plot_layout(fig, 360)

            st.plotly_chart(
                fig,
                width="stretch"
            )

    st.markdown("---")

    # Email is the notification channel; the dashboard remains the place
    # where users browse and explore the full collection.
    email_left, email_right = st.columns([1.35, 1])

    with email_left:
        st.markdown(
            """
            <div class="info-panel">
                <div class="eyebrow">STAY INFORMED</div>
                <h3>Opportunity updates by email</h3>
                <p>
                    The dashboard is available whenever you want to explore.
                    Email reports provide a convenient summary of relevant
                    opportunities and approaching deadlines, so you do not
                    have to check the dashboard every day.
                </p>
                <span class="status-pill">Scheduled reports</span>
                <p><strong>Tuesday and Friday · 6:00 AM (Kigali time)</strong></p>
                <p>Each report highlights the five closest deadlines and
                includes the filtered opportunities CSV.</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    with email_right:
        st.markdown(
            """
            <div class="info-panel">
                <div class="eyebrow">TWO WAYS TO DISCOVER</div>
                <h3>Dashboard + email</h3>
                <p><strong>Explore on the dashboard</strong><br>
                Search, filter, compare, and open original opportunity pages.</p>
                <p><strong>Stay updated by email</strong><br>
                Receive concise reports with important deadlines and a data
                attachment.</p>
                <p class="muted-note">
                    Email delivery is handled by the project's scheduled
                    pipeline, independently of this dashboard.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("---")

    st.subheader("✨ Recently collected opportunities")

    if not all_data.empty:

        recent = all_data.head(4)

        for _, row in recent.iterrows():
            opportunity_card(row)

    else:
        st.info("No opportunities available.")


# ============================================================
# SECTION 2: EXPLORE OPPORTUNITIES
# ============================================================

elif section == "Explore opportunities":

    section_header(
        "Explore opportunities",
        "Search, filter and discover opportunities that match your goals."
    )

    st.markdown(
        '<div class="section-label">Search and filters</div>',
        unsafe_allow_html=True
    )

    keyword = st.text_input(
        "Search opportunities",
        placeholder="🔍 Search by title, provider, field or keyword..."
    )

    c1, c2, c3 = st.columns(3)

    types = c1.multiselect(
        "Opportunity type",
        options_for(all_data, "opportunity_type")
    )

    levels = c2.multiselect(
        "Study level",
        options_for(all_data, "level")
    )

    fields = c3.multiselect(
        "Field",
        options_for(all_data, "field")
    )

    c4, c5, c6 = st.columns(3)

    eligibility = c4.multiselect(
        "Eligibility",
        options_for(all_data, "eligibility")
    )

    funding = c5.multiselect(
        "Funding",
        options_for(all_data, "funding")
    )

    deadline_status = c6.selectbox(
        "Deadline status",
        ["All", "Upcoming", "Past", "No parsed date"]
    )

    results = filtered_opportunities(
        all_data,
        keyword,
        types,
        levels,
        fields,
        eligibility,
        funding,
        deadline_status
    )

    st.markdown("---")

    st.markdown(
        f"""
        <div class="section-label">
            SEARCH RESULTS — {len(results):,} MATCHING OPPORTUNITIES
        </div>
        """,
        unsafe_allow_html=True
    )

    display_columns = [
        "title", "provider", "opportunity_type",
        "level", "field", "eligibility",
        "funding", "deadline", "link"
    ]

    display_columns = [
        c for c in display_columns if c in results.columns
    ]

    st.dataframe(
        results[display_columns],
        width="stretch",
        hide_index=True
    )

    export_data = results.drop(
        columns=[
            "deadline_parsed",
            "posted_date_parsed"
        ],
        errors="ignore"
    )

    st.download_button(
        "⬇ Download filtered opportunities",
        data=export_data.to_csv(index=False).encode("utf-8"),
        file_name="filtered_opportunities.csv",
        mime="text/csv"
    )


# ============================================================
# SECTION 3: OPPORTUNITY DETAILS
# ============================================================

elif section == "Opportunity details":

    section_header(
        "Opportunity details",
        "Explore the information extracted for an individual opportunity."
    )

    if all_data.empty or "title" not in all_data.columns:

        st.info("No opportunity details are available.")

    else:

        details = all_data.copy()

        if "provider" not in details.columns:
            details["provider"] = "Provider not identified"

        details["_label"] = (
            details["title"].fillna("").astype(str)
            + " | "
            + details["provider"].fillna("").astype(str)
        )

        labels = details["_label"].tolist()

        selected = st.selectbox(
            "Select an opportunity",
            labels
        )

        row = details.loc[
            details["_label"] == selected
        ].iloc[0]

        st.markdown(
            f"""
            <div class="hero">
                <div class="eyebrow">OPPORTUNITY PROFILE</div>
                <h1>{html.escape(value_or_default(row, "title"))}</h1>
                <p>
                    {html.escape(value_or_default(row, "provider"))}
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        if value_or_default(row, "link") != "Not stated":

            st.link_button(
                "↗ Open original opportunity",
                value_or_default(row, "link")
            )

        left, right = st.columns(2)

        with left:

            st.subheader("📚 Opportunity information")

            for label, column in [
                ("Provider", "provider"),
                ("Opportunity type", "opportunity_type"),
                ("Study level", "level"),
                ("Field", "field"),
                ("Funding", "funding")
            ]:

                st.markdown(
                    f"**{label}**"
                )

                st.write(value_or_default(row, column))

                st.divider()

        with right:

            st.subheader("🎯 Eligibility and deadlines")

            for label, column in [
                ("Eligibility", "eligibility"),
                ("Deadline", "deadline"),
                ("Deadline note", "deadline_note"),
                ("Posted date", "posted_date")
            ]:

                st.markdown(
                    f"**{label}**"
                )

                st.write(value_or_default(row, column))

                st.divider()

        st.warning(
            "Verify provider, eligibility, funding and deadline information "
            "on the original opportunity page before applying."
        )

        with st.expander("View all extracted fields"):

            st.json(
                row.drop(
                    labels=["_label"],
                    errors="ignore"
                ).to_dict()
            )


# ============================================================
# SECTION 4: VISUAL ANALYTICS
# ============================================================

elif section == "Visual analytics":

    section_header(
        "Visual analytics",
        "Understand the composition, distribution and timing of opportunities."
    )

    c1, c2 = st.columns(2)

    with c1:

        st.subheader("Opportunity types")

        if "opportunity_type" in all_data.columns:

            counts = (
                all_data["opportunity_type"]
                .replace("", "Not classified")
                .fillna("Not classified")
                .value_counts()
                .reset_index()
            )

            counts.columns = ["Type", "Count"]

            fig = px.pie(
                counts,
                names="Type",
                values="Count",
                hole=0.5,
                color_discrete_sequence=[
                    NAVY, TEAL, GOLD,
                    "#6285B0", "#A5D6D0"
                ]
            )

            fig = plot_layout(fig)

            st.plotly_chart(
                fig,
                width="stretch"
            )

    with c2:

        st.subheader("Opportunities by field")

        if "field" in all_data.columns:

            counts = (
                all_data["field"]
                .replace("", "Unknown")
                .fillna("Unknown")
                .value_counts()
                .head(12)
                .reset_index()
            )

            counts.columns = ["Field", "Count"]

            fig = px.bar(
                counts,
                x="Count",
                y="Field",
                orientation="h",
                color_discrete_sequence=[TEAL]
            )

            fig.update_layout(
                yaxis=dict(
                    categoryorder="total ascending"
                )
            )

            fig = plot_layout(fig)

            st.plotly_chart(
                fig,
                width="stretch"
            )

    c3, c4 = st.columns(2)

    with c3:

        st.subheader("Eligibility distribution")

        if "eligibility" in all_data.columns:

            counts = (
                all_data["eligibility"]
                .replace("", "Unclear")
                .fillna("Unclear")
                .value_counts()
                .reset_index()
            )

            counts.columns = ["Eligibility", "Count"]

            fig = px.bar(
                counts,
                x="Eligibility",
                y="Count",
                color_discrete_sequence=[NAVY_MID]
            )

            fig = plot_layout(fig)

            st.plotly_chart(
                fig,
                width="stretch"
            )

    with c4:

        st.subheader("Monthly collection trends")

        if "posted_date_parsed" in all_data.columns:

            dated = all_data.dropna(
                subset=["posted_date_parsed"]
            ).copy()

            if not dated.empty:

                dated["Month"] = (
                    dated["posted_date_parsed"]
                    .dt.to_period("M")
                    .astype(str)
                )

                monthly = (
                    dated.groupby("Month")
                    .size()
                    .reset_index(name="Opportunities")
                )

                fig = px.line(
                    monthly,
                    x="Month",
                    y="Opportunities",
                    markers=True,
                    color_discrete_sequence=[TEAL_DARK]
                )

                fig.update_traces(
                    line=dict(width=3),
                    marker=dict(size=8)
                )

                fig = plot_layout(fig)

                st.plotly_chart(
                    fig,
                    width="stretch"
                )

            else:
                st.info("No valid posted dates available.")

    st.markdown("---")

    st.subheader("Upcoming deadlines by month")

    if "deadline_parsed" in open_data.columns:

        dated = open_data.dropna(
            subset=["deadline_parsed"]
        ).copy()

        dated = dated[
            dated["deadline_parsed"]
            >= pd.Timestamp.today().normalize()
        ]

        if not dated.empty:

            dated["Month"] = (
                dated["deadline_parsed"]
                .dt.to_period("M")
                .astype(str)
            )

            monthly = (
                dated.groupby("Month")
                .size()
                .reset_index(name="Opportunities")
            )

            fig = px.bar(
                monthly,
                x="Month",
                y="Opportunities",
                color_discrete_sequence=[TEAL]
            )

            fig = plot_layout(fig)

            st.plotly_chart(
                fig,
                width="stretch"
            )

        else:
            st.info(
                "No upcoming dated opportunities available."
            )


# ============================================================
# SECTION 5: DATA MANAGEMENT
# ============================================================

elif section == "Data management":

    section_header(
        "Data management",
        "Monitor your processed datasets, file sizes and data quality."
    )

    datasets = [
        ("All extracted opportunities", ALL_CSV, all_data),
        ("Open relevant opportunities", OPEN_CSV, open_data)
    ]

    for name, path, df in datasets:

        st.subheader(name)

        if path.exists():

            c1, c2, c3 = st.columns(3)

            c1.metric("Records", f"{len(df):,}")
            c2.metric("Columns", len(df.columns))

            c3.metric(
                "File size",
                f"{path.stat().st_size / 1024:.1f} KB"
            )

            st.caption(
                f"📁 File: {path.relative_to(ROOT)}"
            )

            modified = pd.Timestamp(
                path.stat().st_mtime,
                unit="s"
            )

            st.caption(
                f"Last modified: {modified.strftime('%Y-%m-%d %H:%M:%S')}"
            )

            with st.expander("Preview dataset"):

                st.dataframe(
                    df.head(20),
                    width="stretch"
                )

            st.download_button(
                f"⬇ Download {path.name}",
                data=path.read_bytes(),
                file_name=path.name,
                mime="text/csv",
                key=f"download_{path.name}"
            )

        else:
            st.warning(f"{path.name} is not available.")

        st.markdown("---")

    st.subheader("Data quality information")

    st.markdown(
        """
        The following checks are important when interpreting the collected data:

        - **Source:** The project currently collects from Opportunities for Africans.
        - **Provider:** Provider extraction is heuristic and may require manual review.
        - **Eligibility:** Country and nationality restrictions should be verified.
        - **Funding:** Funding information should be checked against the original source.
        - **Deadlines:** Extracted deadlines may be missing or incorrectly interpreted.
        - **Filtering:** The open/relevant CSV is a filtered subset of all extracted records.
        """
    )


# ============================================================
# SECTION 6: EMAIL AND SETTINGS
# ============================================================

elif section == "Email and settings":

    section_header(
        "Email and settings",
        "Email keeps users informed between visits to the dashboard."
    )

    sender = os.getenv("EMAIL_ADDRESS", "").strip()
    password = os.getenv("EMAIL_PASSWORD", "").strip()
    recipients = [
        x.strip()
        for x in os.getenv("RECIPIENTS", "").split(",")
        if x.strip()
    ]

    configured = bool(sender and password and recipients)

    st.markdown(
        """
        <div class="hero">
            <div class="eyebrow">REPORTING AND NOTIFICATIONS</div>
            <h1>Stay informed, wherever you are</h1>
            <p>
                Use the dashboard to explore opportunities in detail.
                Email reports bring the most important updates directly
                to configured inboxes.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.subheader("How email works with the dashboard")

    info_a, info_b = st.columns(2)

    with info_a:
        st.markdown(
            """
            <div class="info-panel">
                <h3>Dashboard — explore at any time</h3>
                <p>Search and filter the full processed dataset, view
                opportunity details, inspect visual summaries, and download
                filtered results.</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    with info_b:
        st.markdown(
            """
            <div class="info-panel">
                <h3>Email — receive useful reminders</h3>
                <p>Scheduled reports summarise the five closest deadlines
                and attach the latest filtered opportunities CSV. This is
                useful for users who may not open the dashboard regularly.</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("---")
    st.subheader("Reporting schedule")

    schedule_left, schedule_right = st.columns([1, 1.4])

    with schedule_left:
        st.markdown(
            """
            <div class="info-panel">
                <span class="status-pill">Configured project schedule</span>
                <h3>Tuesday and Friday</h3>
                <p><strong>06:00 AM · Africa/Kigali</strong></p>
                <p class="muted-note">
                    The schedule is managed by the project's cron job.
                    This page displays the intended schedule; it does not
                    start or manage the cron service.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

    with schedule_right:
        st.markdown(
            """
            <div class="info-panel">
                <h3>What each report contains</h3>
                <p>1. A short list of the five closest upcoming deadlines.</p>
                <p>2. The latest filtered opportunities as a CSV attachment.</p>
                <p>3. Links and key information to help recipients continue
                to the original opportunity pages.</p>
                <p class="muted-note">
                    Always confirm eligibility and deadlines with the
                    opportunity provider.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("---")
    st.subheader("Email configuration")

    c1, c2, c3 = st.columns(3)
    c1.metric("Sender configured", "Yes" if sender else "No")
    c2.metric("App password configured", "Yes" if password else "No")
    c3.metric("Recipients configured", len(recipients))

    if configured:
        st.success("Email settings appear complete.")
    else:
        st.warning(
            "Email settings are incomplete. Check EMAIL_ADDRESS, "
            "EMAIL_PASSWORD and RECIPIENTS in your project's .env file."
        )

    if sender:
        st.write(f"**Sender:** {sender}")

    if recipients:
        st.write("**Configured recipients:** " + ", ".join(recipients))

    st.caption(
        "The Gmail App Password is never displayed. Keep credentials in "
        "the .env file and do not commit that file to GitHub."
    )

    st.markdown("---")
    st.subheader("Send a report now")

    st.write(
        "Use this option to send the current report immediately. "
        "It does not change the regular Tuesday and Friday schedule."
    )

    if not OPEN_CSV.exists():
        st.warning(
            "The open opportunity CSV is missing. Run `python main.py` "
            "from the project root to generate it."
        )

    elif not configured:
        st.info(
            "Complete the email settings in `.env` before sending a report."
        )

    else:
        if st.button("Send email report now", type="primary"):
            try:
                from src.email_report import send_report

                with st.spinner("Preparing and sending the email report..."):
                    send_report()

                st.success("Email report sent successfully.")

            except Exception as error:
                st.error(f"Email delivery failed: {error}")

    st.markdown("---")
    st.subheader("Data files used by the dashboard and email report")

    st.code(
        """
data/processed/all_extracted_opportunities.csv
outputs/open_relevant_opportunities.csv
outputs/open_relevant_opportunities.parquet
        """.strip(),
        language="text"
    )

    st.info(
        "To refresh the underlying data, run `python main.py`. "
        "Then refresh the Streamlit page to load the updated CSV files."
    )


# ============================================================
# 7. FOOTER
# ============================================================

st.markdown(
    f"""
    <div class="footer">
        <strong style="color:{NAVY};">🎓 Scholarship Scout</strong>
        <br>
        Opportunity Discovery System
        <br>
        Always verify information with the original provider.
    </div>
    """,
    unsafe_allow_html=True
)
