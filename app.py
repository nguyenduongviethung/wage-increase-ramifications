"""Streamlit entry point for the wage increase simulation dashboard."""

import streamlit as st

from src.components import (
    DASHBOARD_FRAGMENT_KEY,
    apply_pending_scenario_load,
    get_scenario_config,
    render_assumption,
    render_comparison_tab,
    render_department_detail_table,
    render_department_section,
    render_distribution_section,
    render_hero,
    render_impact_section,
    render_sidebar,
)
from src.config import PAGE_ICON, PAGE_TITLE
from src.data import load_employee_data
from src.simulation import (
    compute_distribution_axis,
    compute_kpis,
    simulate_increase,
    summarize_department_impact,
)
from src.styles import inject_styles

st.set_page_config(
    page_title=PAGE_TITLE,
    page_icon=PAGE_ICON,
    layout="wide",
)
inject_styles()

employees = load_employee_data()
apply_pending_scenario_load()
render_hero()
render_sidebar(employees)


@st.fragment(key=DASHBOARD_FRAGMENT_KEY)
def render_dashboard() -> None:
    """Render all reactive dashboard content inside an isolated fragment."""
    simulation_tab, comparison_tab = st.tabs(
        ["Mô phỏng", "So sánh kịch bản"]
    )

    with simulation_tab:
        config = get_scenario_config()
        scenario = simulate_increase(
            employees,
            config.proposed_wage,
            config.required_service_years,
            config.hours_per_year,
        )
        impact_by_department = summarize_department_impact(scenario)
        kpis = compute_kpis(
            scenario,
            impact_by_department,
            config.selected_department,
            config.hours_per_year,
        )
        distribution_axis = compute_distribution_axis(scenario)

        render_assumption(config, len(scenario))

        impact_column, department_column = st.columns(2, gap="medium")
        with impact_column:
            render_impact_section(scenario, config)
        with department_column:
            render_department_section(
                impact_by_department, kpis, config.selected_department
            )

        render_distribution_section(
            scenario, distribution_axis, config.selected_department
        )
        render_department_detail_table(impact_by_department)

    with comparison_tab:
        render_comparison_tab(employees)


render_dashboard()
