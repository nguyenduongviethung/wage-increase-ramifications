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

DASHBOARD_FRAGMENT_KEY = "dashboard"
DEPARTMENT_KEY = "selected_department_option"
PROPOSED_WAGE_KEY = "proposed_wage"
REQUIRED_SERVICE_KEY = "required_service_years"
HOURS_PER_YEAR_KEY = "hours_per_year"


def _rerun_dashboard() -> None:
    """Rerun only the dashboard fragment when a sidebar control changes."""
    st.rerun(DASHBOARD_FRAGMENT_KEY)


def render_sidebar(employees: pd.DataFrame) -> None:
    """Render scenario controls in the sidebar that target the dashboard fragment."""
    with st.sidebar:
        st.header("Thiết lập kịch bản")
        department_options = [
            ALL_DEPARTMENTS_LABEL,
            *sorted(employees[DEPARTMENT_COLUMN].unique()),
        ]
        st.selectbox(
            "Phòng ban",
            department_options,
            key=DEPARTMENT_KEY,
            on_change=_rerun_dashboard,
        )
        st.caption("Chọn phòng ban để làm nổi bật và so sánh với toàn công ty.")
        st.slider(
            "Mức lương giờ đề xuất",
            min_value=MIN_PROPOSED_WAGE,
            max_value=MAX_PROPOSED_WAGE,
            value=DEFAULT_PROPOSED_WAGE,
            step=WAGE_STEP,
            format="$%.2f",
            key=PROPOSED_WAGE_KEY,
            on_change=_rerun_dashboard,
        )
        st.slider(
            "Thâm niên tối thiểu (năm)",
            min_value=MIN_REQUIRED_SERVICE,
            max_value=MAX_REQUIRED_SERVICE,
            value=DEFAULT_REQUIRED_SERVICE,
            step=1,
            key=REQUIRED_SERVICE_KEY,
            on_change=_rerun_dashboard,
        )
        st.number_input(
            "Giờ làm có lương mỗi năm",
            min_value=MIN_HOURS_PER_YEAR,
            max_value=MAX_HOURS_PER_YEAR,
            value=DEFAULT_HOURS_PER_YEAR,
            step=HOURS_STEP,
            help="Dùng để ước tính chi phí lương năm. Mặc định: 40 giờ × 52 tuần.",
            key=HOURS_PER_YEAR_KEY,
            on_change=_rerun_dashboard,
        )
        st.caption(
            "Chỉ tăng lương cho nhân viên đang có mức lương thấp hơn mức đề xuất."
        )


def get_scenario_config() -> ScenarioConfig:
    """Read current scenario parameters from session state."""
    department_selection = st.session_state.get(
        DEPARTMENT_KEY, ALL_DEPARTMENTS_LABEL
    )
    selected_department = (
        None
        if department_selection == ALL_DEPARTMENTS_LABEL
        else str(department_selection)
    )
    return ScenarioConfig(
        selected_department=selected_department,
        proposed_wage=float(
            st.session_state.get(PROPOSED_WAGE_KEY, DEFAULT_PROPOSED_WAGE)
        ),
        required_service_years=int(
            st.session_state.get(REQUIRED_SERVICE_KEY, DEFAULT_REQUIRED_SERVICE)
        ),
        hours_per_year=int(
            st.session_state.get(HOURS_PER_YEAR_KEY, DEFAULT_HOURS_PER_YEAR)
        ),
    )


def render_hero() -> None:
    """Render static hero banner once outside the dynamic fragment."""
    st.markdown(
        """
        <div class="hero">
          <h1>Mô phỏng kịch bản tăng lương</h1>
          <p>Ước tính tác động của mức lương giờ đề xuất lên nhân sự và ngân sách.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_assumption(hours_per_year: int, employee_count: int) -> None:
    """Render scenario assumption summary."""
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
    scope_label = config.selected_department or ALL_DEPARTMENTS_LABEL
    st.echarts_chart(
        make_impact_share_chart(scenario, config.selected_department),
        width="stretch",
        height=140,
        key="impact-share-chart",
        alt=f"Tỷ lệ nhân sự được tăng lương cho {scope_label}",
    )
    st.echarts_chart(
        make_scatter_chart(
            scenario,
            config.proposed_wage,
            config.required_service_years,
            config.selected_department,
        ),
        width="stretch",
        height=440,
        key="impact-scatter-chart",
        alt=(
            f"Phân bố mức lương giờ theo thâm niên với mức sàn "
            f"${config.proposed_wage:.2f} và tối thiểu {config.required_service_years} năm"
        ),
    )


def _render_animated_kpi(
    card_id: str,
    label: str,
    value: float,
    prefix: str = "",
) -> None:
    """Render a KPI card whose number smoothly counts from its previous value."""
    state_key = f"_prev_kpi_{card_id}"
    start_value = float(st.session_state.get(state_key, value))
    target_value = float(value)
    st.session_state[state_key] = target_value

    formatted_start = f"{prefix}{round(start_value):,}"
    formatted_target = f"{prefix}{round(target_value):,}"
    safe_label = escape(label)

    html = f"""
    <div class="kpi-card" aria-label="{safe_label}: {escape(formatted_target)}">
      <div class="kpi-label">{safe_label}</div>
      <div class="kpi-value" id="{card_id}">{escape(formatted_start)}</div>
    </div>
    <script>
      (() => {{
        const el = document.getElementById("{card_id}");
        if (!el) return;
        const state = (window.__kpiAnim = window.__kpiAnim || {{}});
        const key = "{card_id}";
        if (state[key] && state[key].raf) cancelAnimationFrame(state[key].raf);
        const target = {target_value:.6f};
        const start = state[key] && Number.isFinite(state[key].val)
          ? state[key].val
          : {start_value:.6f};
        const prefix = "{prefix}";
        const fmt = (v) => prefix + Math.round(v).toLocaleString("en-US");
        if (
          Math.round(start) === Math.round(target) ||
          window.matchMedia("(prefers-reduced-motion: reduce)").matches
        ) {{
          el.textContent = fmt(target);
          state[key] = {{ val: target, raf: null }};
          return;
        }}
        const duration = 320;
        const t0 = performance.now();
        const step = (now) => {{
          const p = Math.min(1, (now - t0) / duration);
          const eased = 1 - Math.pow(1 - p, 3);
          const current = start + (target - start) * eased;
          el.textContent = fmt(current);
          if (p < 1) {{
            state[key] = {{ val: current, raf: requestAnimationFrame(step) }};
          }} else {{
            el.textContent = fmt(target);
            state[key] = {{ val: target, raf: null }};
          }}
        }};
        el.textContent = fmt(start);
        state[key] = {{ val: start, raf: requestAnimationFrame(step) }};
      }})();
    </script>
    """
    st.html(html, unsafe_allow_javascript=True)


def render_department_section(
    impact_by_department: pd.DataFrame,
    kpis: ScenarioKPIs,
    selected_department: Optional[str],
) -> None:
    """Render headline KPIs and department breakdown charts."""
    st.subheader("Tác động theo phòng ban")
    cost_metric, headcount_metric = st.columns(2)
    with cost_metric:
        _render_animated_kpi(
            "kpi-annual-cost",
            f"Chi phí tăng lương/năm{kpis.metric_scope}",
            kpis.annual_cost,
            prefix="$",
        )
    with headcount_metric:
        _render_animated_kpi(
            "kpi-impacted-count",
            f"Nhân viên được tăng lương{kpis.metric_scope}",
            kpis.impacted_count,
        )
    with st.container(key="department-chart-row", height="stretch"):
        cost_chart, headcount_chart = st.columns(2)
        with cost_chart:
            st.echarts_chart(
                make_department_chart(
                    impact_by_department,
                    "annual_increase",
                    selected_department,
                    "$",
                ),
                width="stretch",
                height=498,
                key="department-cost-chart",
                alt="Chi phí tăng lương hàng năm theo từng phòng ban",
            )
        with headcount_chart:
            st.echarts_chart(
                make_department_chart(
                    impact_by_department,
                    "employees_impacted",
                    selected_department,
                ),
                width="stretch",
                height=498,
                key="department-headcount-chart",
                alt="Số lượng nhân viên được tăng lương theo từng phòng ban",
            )


def render_distribution_section(
    scenario: pd.DataFrame,
    axis: DistributionAxis,
    selected_department: Optional[str],
) -> None:
    """Render side-by-side current and projected wage distribution charts."""
    st.subheader("Phân phối mức lương")
    current_col, projected_col = st.columns(2)
    chart_height = 380 if selected_department else 350
    with current_col:
        st.echarts_chart(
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
            height=chart_height,
            key="distribution-current-chart",
            alt="Phân phối mức lương giờ hiện tại của nhân viên",
        )
    with projected_col:
        st.echarts_chart(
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
            height=chart_height,
            key="distribution-projected-chart",
            alt="Phân phối mức lương giờ dự kiến sau khi áp dụng kịch bản",
        )


def render_department_detail_table(impact_by_department: pd.DataFrame) -> None:
    """Render expandable table with detailed impact per department."""
    expander = st.expander("Chi tiết theo phòng ban", on_change="rerun")
    if expander.open:
        with expander:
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
                alt="Bảng chi tiết chi phí tăng lương và số nhân viên bị ảnh hưởng theo phòng ban",
            )
