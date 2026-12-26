"""Custom CSS styling for the Streamlit dashboard."""

import streamlit as st

APP_CSS = """
<style>
.stApp { background: #F3F7FC; color: #243247; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stMetric"] {
    background: #FFFFFF; padding: 18px 20px; border-radius: 16px;
    border: 1px solid #DBEAFE; border-top: 3px solid #2563EB;
    box-shadow: 0 6px 20px #243B530D;
    min-height: 118px;
    display: flex;
    flex-direction: column;
    justify-content: center;
}
[data-testid="stMetricLabel"],
[data-testid="stMetricLabel"] > div,
[data-testid="stMetricLabel"] p {
    color: #64748B; white-space: normal; overflow-wrap: anywhere;
    line-height: 1.25;
}
.kpi-card {
    background: #FFFFFF; padding: 18px 20px; border-radius: 16px;
    border: 1px solid #DBEAFE; border-top: 3px solid #2563EB;
    box-shadow: 0 6px 20px #243B530D;
    min-height: 118px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    gap: 6px;
}
.kpi-label {
    color: #64748B;
    font-size: 0.875rem;
    line-height: 1.25;
    overflow-wrap: anywhere;
}
.kpi-value {
    color: #243247;
    font-size: 2.1rem;
    font-weight: 600;
    line-height: 1.15;
    font-variant-numeric: tabular-nums;
}
[data-testid="stHorizontalBlock"] { align-items: stretch !important; }
[data-testid="stHorizontalBlock"] > [data-testid="column"] {
    display: flex; flex-direction: column; min-height: 0;
}
[data-testid="stHorizontalBlock"] > [data-testid="column"]
> div[data-testid="stVerticalBlock"],
[data-testid="stHorizontalBlock"] > [data-testid="column"]
> div[data-testid="stVerticalBlockBorderWrapper"] {
    flex: 1; min-height: 0; display: flex; flex-direction: column;
}
[data-testid="stVerticalBlockBorderWrapper"]
> div[data-testid="stVerticalBlock"] {
    flex: 1; min-height: 0; display: flex; flex-direction: column;
}
.st-key-department-chart-row {
    flex: 1; min-height: 0; height: 100%;
    display: flex; flex-direction: column;
}
.st-key-department-chart-row [data-testid="stHorizontalBlock"] {
    flex: 1; align-items: stretch;
}
.hero {
    background: linear-gradient(115deg, #123A70, #2563EB);
    color: #F8FBFF; padding: 28px 32px; border-radius: 20px;
    margin-bottom: 20px; box-shadow: 0 12px 30px #243B5322;
}
.hero p { color: #DBEAFE; margin-bottom: 0; }
.assumption { color: #64748B; font-size: 0.88rem; }
.impact-legend {
    display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
    align-items: center; column-gap: 12px; row-gap: 6px;
    height: 52px; margin-bottom: 4px;
    color: #475569; font-size: 0.78rem;
}
.impact-legend-item {
    display: flex; align-items: center; gap: 7px; min-width: 0;
}
.impact-legend-item span:last-child {
    white-space: normal; overflow-wrap: anywhere; line-height: 1.2;
}
.impact-legend-swatch {
    display: inline-block; flex: 0 0 12px; width: 12px; height: 12px;
    border-radius: 3px;
}
</style>
"""


def inject_styles() -> None:
    """Inject dashboard CSS into the Streamlit page."""
    st.markdown(APP_CSS, unsafe_allow_html=True)
