"""Streamlit UI components for the wage increase simulation dashboard."""

from html import escape
from typing import Optional

import pandas as pd
import streamlit as st

from src.charts import (
    make_department_chart,
    make_distribution_chart,
    make_impact_share_chart,
    make_scatter_chart,
)
from src.config import (
    ALL_DEPARTMENTS_LABEL,
    COLORS,
    DEFAULT_HOURS_PER_YEAR,
    DEFAULT_PROPOSED_WAGE,
    DEFAULT_REQUIRED_SERVICE,
    DEPARTMENT_COLUMN,
    HOURS_STEP,
    MAX_HOURS_PER_YEAR,
    MAX_PROPOSED_WAGE,
    MAX_REQUIRED_SERVICE,
    MIN_HOURS_PER_YEAR,
    MIN_PROPOSED_WAGE,
    MIN_REQUIRED_SERVICE,
    PROJECTED_RATE_COLUMN,
    RATE_COLUMN,
    WAGE_STEP,
)
from src.simulation import (
    DistributionAxis,
    ScenarioConfig,
    ScenarioKPIs,
)


def render_sidebar(employees: pd.DataFrame) -> ScenarioConfig:
    """Render scenario controls in the sidebar and return selected parameters."""
    with st.sidebar:
        st.header("Thiết lập kịch bản")
        department_options = [
            ALL_DEPARTMENTS_LABEL,
            *sorted(employees[DEPARTMENT_COLUMN].unique()),
        ]
        department_selection = st.selectbox("Phòng ban", department_options)
        selected_department = (
            None
            if department_selection == ALL_DEPARTMENTS_LABEL
            else department_selection
        )
        st.caption("Chọn phòng ban để làm nổi bật và so sánh với toàn công ty.")
        proposed_wage = st.slider(
            "Mức lương giờ đề xuất",
            min_value=MIN_PROPOSED_WAGE,
            max_value=MAX_PROPOSED_WAGE,
            value=DEFAULT_PROPOSED_WAGE,
            step=WAGE_STEP,
            format="$%.2f",
        )
        required_service = st.slider(
            "Thâm niên tối thiểu (năm)",
            min_value=MIN_REQUIRED_SERVICE,
            max_value=MAX_REQUIRED_SERVICE,
            value=DEFAULT_REQUIRED_SERVICE,
            step=1,
        )
        hours_per_year = st.number_input(
            "Giờ làm có lương mỗi năm",
            min_value=MIN_HOURS_PER_YEAR,
            max_value=MAX_HOURS_PER_YEAR,
            value=DEFAULT_HOURS_PER_YEAR,
            step=HOURS_STEP,
            help="Dùng để ước tính chi phí lương năm. Mặc định: 40 giờ × 52 tuần.",
        )
        st.caption(
            "Chỉ tăng lương cho nhân viên đang có mức lương thấp hơn mức đề xuất."
        )

    return ScenarioConfig(
        selected_department=selected_department,
        proposed_wage=float(proposed_wage),
        required_service_years=int(required_service),
        hours_per_year=int(hours_per_year),
    )


def render_header(hours_per_year: int, employee_count: int) -> None:
    """Render hero banner and scenario assumption summary."""
    st.markdown(
        """
        <div class="hero">
          <h1>Mô phỏng kịch bản tăng lương</h1>
          <p>Ước tính tác động của mức lương giờ đề xuất lên nhân sự và ngân sách.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<p class="assumption">Ước tính dùng {hours_per_year:,} giờ làm có lương mỗi nhân viên / năm. '
        f"Dữ liệu phân tích gồm {employee_count:,} nhân viên.</p>",
        unsafe_allow_html=True,
    )


def render_impact_legend(selected_department: Optional[str]) -> None:
    """Render custom color legend for the impact share bar chart."""
    if selected_department:
        items = (
            (COLORS["affected_dark"], f"Được tăng · {selected_department}"),
            (COLORS["unaffected_dark"], f"Không tăng · {selected_department}"),
            (COLORS["affected_light"], "Được tăng · Toàn công ty"),
            (COLORS["unaffected_light"], "Không tăng · Toàn công ty"),
        )
    else:
        items = (
            (COLORS["affected"], "Được tăng lương"),
            (COLORS["unaffected"], "Không thay đổi"),
        )
    legend_items = "".join(
        (
            '<div class="impact-legend-item">'
            f'<span class="impact-legend-swatch" style="background:{color}"></span>'
            f"<span>{escape(label)}</span></div>"
        )
        for color, label in items
    )
    st.markdown(
        f'<div class="impact-legend">{legend_items}</div>',
        unsafe_allow_html=True,
    )


def render_impact_section(
    scenario: pd.DataFrame, config: ScenarioConfig
) -> None:
    """Render the impact share and wage-vs-service scatter charts."""
    st.subheader("Tỷ lệ nhân sự bị ảnh hưởng")
    render_impact_legend(config.selected_department)
    st.plotly_chart(
        make_impact_share_chart(scenario, config.selected_department),
        width="stretch",
    )
    st.plotly_chart(
        make_scatter_chart(
            scenario,
            config.proposed_wage,
            config.required_service_years,
            config.selected_department,
        ),
        width="stretch",
        height="stretch",
    )


def render_department_section(
    impact_by_department: pd.DataFrame,
    kpis: ScenarioKPIs,
    selected_department: Optional[str],
) -> None:
    """Render headline KPIs and department breakdown charts."""
    st.subheader("Tác động theo phòng ban")
    cost_metric, headcount_metric = st.columns(2)
    with cost_metric:
        st.metric(
            f"Chi phí tăng lương/năm{kpis.metric_scope}",
            f"${kpis.annual_cost:,.0f}",
        )
    with headcount_metric:
        st.metric(
            f"Nhân viên được tăng lương{kpis.metric_scope}",
            f"{kpis.impacted_count:,}",
        )
    with st.container(key="department-chart-row", height="stretch"):
        cost_chart, headcount_chart = st.columns(2)
        with cost_chart:
            st.plotly_chart(
                make_department_chart(
                    impact_by_department,
                    "annual_increase",
                    selected_department,
                    "$",
                ),
                width="stretch",
                height="stretch",
            )
        with headcount_chart:
            st.plotly_chart(
                make_department_chart(
                    impact_by_department,
                    "employees_impacted",
                    selected_department,
                ),
                width="stretch",
                height="stretch",
            )


def render_distribution_section(
    scenario: pd.DataFrame,
    axis: DistributionAxis,
    selected_department: Optional[str],
) -> None:
    """Render side-by-side current and projected wage distribution charts."""
    st.subheader("Phân phối mức lương")
    current_col, projected_col = st.columns(2)
    with current_col:
        st.plotly_chart(
            make_distribution_chart(
                scenario,
                RATE_COLUMN,
                "Mức lương hiện tại",
                axis.wage_bands,
                axis.y_axis_max,
                axis.y_axis_step,
                selected_department,
            ),
            width="stretch",
        )
    with projected_col:
        st.plotly_chart(
            make_distribution_chart(
                scenario,
                PROJECTED_RATE_COLUMN,
                "Sau khi áp dụng kịch bản",
                axis.wage_bands,
                axis.y_axis_max,
                axis.y_axis_step,
                selected_department,
            ),
            width="stretch",
        )


def render_department_detail_table(impact_by_department: pd.DataFrame) -> None:
    """Render expandable table with detailed impact per department."""
    with st.expander("Chi tiết theo phòng ban"):
        detail = impact_by_department.rename(
            columns={
                DEPARTMENT_COLUMN: "Phòng ban",
                "annual_increase": "Chi phí tăng / năm",
                "employees_impacted": "Nhân viên được tăng lương",
            }
        )
        st.dataframe(
            detail.style.format({"Chi phí tăng / năm": "${:,.0f}"}),
            hide_index=True,
            width="stretch",
        )
