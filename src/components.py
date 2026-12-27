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

_COST_ICON_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<line x1="12" y1="2" x2="12" y2="22"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>'
    "</svg>"
)
_PEOPLE_ICON_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>'
    '<circle cx="9" cy="7" r="4"/>'
    '<path d="M22 21v-2a4 4 0 0 0-3-3.87"/>'
    '<path d="M16 3.13a4 4 0 0 1 0 7.75"/>'
    "</svg>"
)


def _rerun_dashboard() -> None:
    """Rerun only the dashboard fragment when a sidebar control changes."""
    st.rerun(DASHBOARD_FRAGMENT_KEY)


def _reset_scenario() -> None:
    """Reset all scenario controls to default values and refresh dashboard."""
    st.session_state[DEPARTMENT_KEY] = ALL_DEPARTMENTS_LABEL
    st.session_state[PROPOSED_WAGE_KEY] = DEFAULT_PROPOSED_WAGE
    st.session_state[REQUIRED_SERVICE_KEY] = DEFAULT_REQUIRED_SERVICE
    st.session_state[HOURS_PER_YEAR_KEY] = DEFAULT_HOURS_PER_YEAR
    st.rerun(DASHBOARD_FRAGMENT_KEY)


def render_sidebar(employees: pd.DataFrame) -> None:
    """Render scenario controls in the sidebar that target the dashboard fragment."""
    with st.sidebar:
        st.subheader("Thiết lập kịch bản", icon=":material/tune:")
        st.caption("Điều chỉnh tham số để ước tính tác động ngân sách theo thời gian thực.")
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
        st.space("small")
        st.button(
            "Đặt lại mặc định",
            icon=":material/restart_alt:",
            width="stretch",
            key="reset-scenario-btn",
            on_click=_reset_scenario,
        )
        st.caption(
            "Chỉ tăng lương cho nhân viên đang có mức lương thấp hơn mức đề xuất và đáp ứng thâm niên tối thiểu."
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
    """Render static executive header banner once outside the dynamic fragment."""
    st.html(
        """
        <div class="exec-hero">
          <div class="exec-hero-eyebrow">
            <span class="exec-hero-dot"></span>
            <span>Mô phỏng chính sách lương · What-if analysis</span>
          </div>
          <h1>Mô phỏng kịch bản tăng lương</h1>
          <p>Ước tính tác động của mức lương giờ tối thiểu đề xuất lên quy mô nhân sự và ngân sách thường niên.</p>
        </div>
        """
    )


def render_assumption(config: ScenarioConfig, employee_count: int) -> None:
    """Render live scenario summary pill strip."""
    scope_label = escape(config.selected_department or ALL_DEPARTMENTS_LABEL)
    st.html(
        f"""
        <div class="scenario-strip">
          <span class="scenario-pill scenario-pill--accent">Phạm vi: <strong>{scope_label}</strong></span>
          <span class="scenario-pill">Mức sàn đề xuất: <strong>${config.proposed_wage:.2f}/giờ</strong></span>
          <span class="scenario-pill">Thâm niên: <strong>≥ {config.required_service_years} năm</strong></span>
          <span class="scenario-meta">{config.hours_per_year:,} giờ/năm · {employee_count:,} nhân viên</span>
        </div>
        """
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
    st.html(f'<div class="impact-legend">{legend_items}</div>')


def render_impact_section(
    scenario: pd.DataFrame, config: ScenarioConfig
) -> None:
    """Render the impact share and wage-vs-service scatter charts inside an elevated card."""
    scope_label = config.selected_department or ALL_DEPARTMENTS_LABEL
    caption = (
        f"So sánh {config.selected_department} với toàn công ty · ngưỡng ${config.proposed_wage:.2f}/giờ & ≥ {config.required_service_years} năm"
        if config.selected_department
        else f"Toàn công ty · ngưỡng ${config.proposed_wage:.2f}/giờ & thâm niên ≥ {config.required_service_years} năm"
    )
    with st.card(
        "Tỷ lệ nhân sự bị ảnh hưởng",
        icon=":material/donut_large:",
        caption=caption,
        help="Thanh trên thể hiện tỷ lệ nhân sự đủ điều kiện tăng lương; biểu đồ phân tán bên dưới định vị từng nhân viên theo mức lương hiện tại và thâm niên.",
        key="card-impact",
        elevated=True,
        border=True,
    ):
        render_impact_legend(config.selected_department)
        st.echarts_chart(
            make_impact_share_chart(scenario, config.selected_department),
            width="stretch",
            height=132,
            key="impact-share-chart",
            alt=f"Tỷ lệ nhân sự được tăng lương cho {scope_label}",
        )
        st.html('<div class="card-divider"></div>')
        st.echarts_chart(
            make_scatter_chart(
                scenario,
                config.proposed_wage,
                config.required_service_years,
                config.selected_department,
            ),
            width="stretch",
            height=442,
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
    subtext_html: str,
    icon_svg: str,
    prefix: str = "",
) -> None:
    """Render an executive KPI card whose number smoothly counts from its previous value."""
    state_key = f"_prev_kpi_{card_id}"
    start_value = float(st.session_state.get(state_key, value))
    target_value = float(value)
    st.session_state[state_key] = target_value

    formatted_start = f"{prefix}{round(start_value):,}"
    formatted_target = f"{prefix}{round(target_value):,}"
    safe_label = escape(label)

    html = f"""
    <div class="kpi-card" aria-label="{safe_label}: {escape(formatted_target)}">
      <div class="kpi-header">
        <div class="kpi-label">{safe_label}</div>
        <div class="kpi-badge" aria-hidden="true">{icon_svg}</div>
      </div>
      <div class="kpi-value" id="{card_id}">{escape(formatted_start)}</div>
      <div class="kpi-sub">{subtext_html}</div>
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
    cost_metric, headcount_metric = st.columns(2, gap="medium")
    if kpis.impacted_count > 0:
        cost_subtext = (
            f"<strong>+{kpis.payroll_increase_pct:.1f}%</strong> quỹ lương · "
            f"TB +${round(kpis.avg_increase_per_impacted):,}/người"
        )
    else:
        cost_subtext = "Chưa phát sinh chi phí tăng thêm"

    headcount_subtext = (
        f"Chiếm <strong>{kpis.impacted_share:.1f}%</strong> trên {kpis.total_employees:,} nhân sự"
    )

    with cost_metric:
        _render_animated_kpi(
            "kpi-annual-cost",
            f"Chi phí tăng lương / năm{kpis.metric_scope}",
            kpis.annual_cost,
            cost_subtext,
            _COST_ICON_SVG,
            prefix="$",
        )
    with headcount_metric:
        _render_animated_kpi(
            "kpi-impacted-count",
            f"Nhân viên được tăng lương{kpis.metric_scope}",
            kpis.impacted_count,
            headcount_subtext,
            _PEOPLE_ICON_SVG,
        )

    dept_caption = (
        f"Đang làm nổi bật phòng ban {selected_department}"
        if selected_department
        else "Xếp hạng theo mức tăng ngân sách và quy mô nhân sự được điều chỉnh"
    )
    with st.card(
        "Tác động theo phòng ban",
        icon=":material/bar_chart:",
        caption=dept_caption,
        help="So sánh đồng thời chi phí tăng hàng năm (trái) và số lượng nhân viên được tăng lương (phải) theo từng phòng ban.",
        key="card-department",
        elevated=True,
        border=True,
    ):
        cost_chart, headcount_chart = st.columns(2, gap="small")
        with cost_chart:
            st.echarts_chart(
                make_department_chart(
                    impact_by_department,
                    "annual_increase",
                    selected_department,
                    "$",
                ),
                width="stretch",
                height=468,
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
                height=468,
                key="department-headcount-chart",
                alt="Số lượng nhân viên được tăng lương theo từng phòng ban",
            )


def render_distribution_section(
    scenario: pd.DataFrame,
    axis: DistributionAxis,
    selected_department: Optional[str],
) -> None:
    """Render side-by-side current and projected wage distribution charts in elevated cards."""
    st.subheader("Phân phối mức lương", icon=":material/equalizer:")
    scope_df = (
        scenario.loc[scenario[DEPARTMENT_COLUMN].eq(selected_department)]
        if selected_department
        else scenario
    )
    scope_prefix = f"{selected_department} · " if selected_department else ""
    current_mean = float(scope_df[RATE_COLUMN].mean())
    current_median = float(scope_df[RATE_COLUMN].median())
    projected_mean = float(scope_df[PROJECTED_RATE_COLUMN].mean())
    projected_median = float(scope_df[PROJECTED_RATE_COLUMN].median())
    mean_delta = projected_mean - current_mean
    delta_label = f"+${mean_delta:.2f}" if mean_delta > 0 else "$0.00"

    current_col, projected_col = st.columns(2, gap="medium")
    chart_height = 365 if selected_department else 330

    with current_col.card(
        "Mức lương hiện tại",
        icon=":material/schedule:",
        caption=f"{scope_prefix}Trung bình ${current_mean:.2f}/giờ · Trung vị ${current_median:.2f}/giờ",
        key="card-dist-current",
        elevated=True,
        border=True,
    ):
        st.echarts_chart(
            make_distribution_chart(
                scenario,
                RATE_COLUMN,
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

    with projected_col.card(
        "Sau khi áp dụng kịch bản",
        icon=":material/trending_up:",
        caption=f"{scope_prefix}Trung bình ${projected_mean:.2f}/giờ ({delta_label}) · Trung vị ${projected_median:.2f}/giờ",
        key="card-dist-projected",
        elevated=True,
        border=True,
    ):
        st.echarts_chart(
            make_distribution_chart(
                scenario,
                PROJECTED_RATE_COLUMN,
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
    expander = st.expander(
        "Chi tiết theo phòng ban",
        icon=":material/table_chart:",
        on_change="rerun",
    )
    if expander.open:
        with expander:
            detail = impact_by_department[
                [
                    DEPARTMENT_COLUMN,
                    "total_employees",
                    "employees_impacted",
                    "impacted_share",
                    "annual_increase",
                    "budget_share",
                ]
            ].copy()
            st.dataframe(
                detail,
                column_config={
                    DEPARTMENT_COLUMN: st.column_config.TextColumn(
                        "Phòng ban", width="medium"
                    ),
                    "total_employees": st.column_config.NumberColumn(
                        "Tổng nhân sự", format="%,d"
                    ),
                    "employees_impacted": st.column_config.NumberColumn(
                        "Nhân viên được tăng", format="%,d"
                    ),
                    "impacted_share": st.column_config.ProgressColumn(
                        "Tỷ lệ được tăng",
                        min_value=0.0,
                        max_value=100.0,
                        format="%.1f%%",
                    ),
                    "annual_increase": st.column_config.NumberColumn(
                        "Chi phí tăng / năm", format="$%,.0f"
                    ),
                    "budget_share": st.column_config.ProgressColumn(
                        "Tỷ trọng ngân sách",
                        min_value=0.0,
                        max_value=100.0,
                        format="%.1f%%",
                    ),
                },
                hide_index=True,
                width="stretch",
                alt="Bảng chi tiết chi phí tăng lương, số nhân viên bị ảnh hưởng và tỷ trọng ngân sách theo phòng ban",
            )
