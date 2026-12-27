"""Scoped custom styling for bespoke hero, KPI, legend, and card surfaces."""

import streamlit as st

APP_CSS = """
<style>
.exec-hero {
    position: relative;
    overflow: hidden;
    background:
        radial-gradient(640px 220px at 96% -10%, rgba(37, 99, 235, 0.11), transparent 70%),
        radial-gradient(420px 180px at 78% 110%, rgba(99, 102, 241, 0.07), transparent 70%),
        #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 18px;
    padding: 24px 28px;
    box-shadow:
        0 1px 2px rgba(15, 23, 42, 0.04),
        0 10px 28px -16px rgba(15, 23, 42, 0.10);
}
.exec-hero-eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 4px 10px;
    border-radius: 999px;
    background: #EFF6FF;
    border: 1px solid #DBEAFE;
    color: #1D4ED8;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    margin-bottom: 10px;
}
.exec-hero-dot {
    width: 6px;
    height: 6px;
    border-radius: 999px;
    background: #2563EB;
    box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.18);
}
.exec-hero h1 {
    margin: 0 0 6px 0;
    color: #0F172A;
    font-size: 1.72rem;
    font-weight: 700;
    letter-spacing: -0.025em;
    line-height: 1.2;
}
.exec-hero p {
    margin: 0;
    color: #475569;
    font-size: 0.94rem;
    line-height: 1.45;
}

.scenario-strip {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    padding: 10px 14px;
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
}
.scenario-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: 999px;
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    color: #334155;
    font-size: 0.8rem;
    line-height: 1.2;
    font-variant-numeric: tabular-nums;
}
.scenario-pill strong {
    color: #0F172A;
    font-weight: 600;
}
.scenario-pill--accent {
    background: #EFF6FF;
    border-color: #BFDBFE;
    color: #1E40AF;
}
.scenario-pill--accent strong {
    color: #1D4ED8;
}
.scenario-meta {
    margin-left: auto;
    color: #64748B;
    font-size: 0.8rem;
    font-variant-numeric: tabular-nums;
}

.kpi-card {
    background: #FFFFFF;
    padding: 18px 20px;
    border-radius: 14px;
    border: 1px solid #E2E8F0;
    box-shadow:
        0 1px 2px rgba(15, 23, 42, 0.04),
        0 8px 22px -14px rgba(15, 23, 42, 0.10);
    min-height: 122px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 8px;
    transition: border-color 180ms ease, box-shadow 180ms ease;
}
.kpi-card:hover {
    border-color: #BFDBFE;
    box-shadow:
        0 2px 4px rgba(15, 23, 42, 0.05),
        0 12px 26px -14px rgba(37, 99, 235, 0.18);
}
.kpi-header {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 10px;
}
.kpi-label {
    color: #475569;
    font-size: 0.82rem;
    font-weight: 500;
    line-height: 1.3;
    overflow-wrap: anywhere;
}
.kpi-badge {
    flex: 0 0 auto;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 28px;
    height: 28px;
    border-radius: 8px;
    background: #EFF6FF;
    border: 1px solid #DBEAFE;
    color: #1D4ED8;
}
.kpi-value {
    color: #0F172A;
    font-size: 2rem;
    font-weight: 700;
    line-height: 1.1;
    letter-spacing: -0.03em;
    font-variant-numeric: tabular-nums;
}
.kpi-sub {
    color: #64748B;
    font-size: 0.78rem;
    line-height: 1.25;
    font-variant-numeric: tabular-nums;
}
.kpi-sub strong {
    color: #1E40AF;
    font-weight: 600;
}

.impact-legend {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    align-items: center;
    column-gap: 14px;
    row-gap: 6px;
    min-height: 44px;
    margin-bottom: 2px;
    color: #475569;
    font-size: 0.78rem;
}
.impact-legend-item {
    display: flex;
    align-items: center;
    gap: 7px;
    min-width: 0;
}
.impact-legend-item span:last-child {
    white-space: normal;
    overflow-wrap: anywhere;
    line-height: 1.25;
}
.impact-legend-swatch {
    display: inline-block;
    flex: 0 0 10px;
    width: 10px;
    height: 10px;
    border-radius: 3px;
}
.card-divider {
    height: 1px;
    background: #EEF2F7;
    margin: 4px 0 12px 0;
}

.st-key-card-impact,
.st-key-card-department,
.st-key-card-dist-current,
.st-key-card-dist-projected {
    background: #FFFFFF !important;
    border-color: #E2E8F0 !important;
    box-shadow:
        0 1px 2px rgba(15, 23, 42, 0.04),
        0 10px 28px -16px rgba(15, 23, 42, 0.10) !important;
}
</style>
"""


def inject_styles() -> None:
    """Inject scoped executive styles into the Streamlit page."""
    st.html(APP_CSS)
