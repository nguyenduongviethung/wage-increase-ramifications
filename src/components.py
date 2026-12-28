"""Streamlit UI components for the wage increase simulation dashboard."""

from html import escape
from typing import Optional

import pandas as pd
import streamlit as st

from src.charts import (
    make_department_dual_chart,
    make_distribution_chart,
    make_impact_share_chart,
    make_scenario_department_comparison_chart,
    make_scenario_metric_comparison_chart,
    make_scatter_chart,
    scenario_color,
)
from src.config import (
    ALL_DEPARTMENTS_LABEL,
    COLORS,
    DEFAULT_HOURS_PER_YEAR,
    DEFAULT_PROPOSED_WAGE,
    DEFAULT_REQUIRED_SERVICE,
    DEPARTMENT_COLUMN,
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
    SavedScenario,
    ScenarioConfig,
    ScenarioKPIs,
    build_comparison_table,
    build_department_comparison_data,
    build_saved_scenario,
)

DASHBOARD_FRAGMENT_KEY = "dashboard"
DEPARTMENT_KEY = "selected_department_option"
PROPOSED_WAGE_KEY = "proposed_wage"
PROPOSED_WAGE_TEXT_KEY = "proposed_wage_text"
REQUIRED_SERVICE_KEY = "required_service_years"
REQUIRED_SERVICE_TEXT_KEY = "required_service_years_text"
HOURS_PER_YEAR_KEY = "hours_per_year"
HOURS_PER_YEAR_TEXT_KEY = "hours_per_year_text"
SAVED_SCENARIOS_KEY = "saved_scenarios"
SCENARIO_COUNTER_KEY = "saved_scenario_counter"
SCENARIO_NAME_INPUT_KEY = "scenario_name_input"
PENDING_LOAD_CONFIG_KEY = "_pending_load_config"
PENDING_CLEAR_NAME_KEY = "_pending_clear_name_input"
PENDING_TOAST_KEY = "_pending_toast"
BASELINE_SCENARIO_KEY = "comparison_baseline_id"
DEPT_COMPARE_METRIC_KEY = "comparison_dept_metric"


def _format_wage_text(value: float) -> str:
    """Format a proposed wage value for the synchronized text input."""
    return f"{value:.2f}"


def _format_service_text(value: int) -> str:
    """Format a required service years value for the synchronized text input."""
    return str(int(value))


def _format_hours_per_year(value: float) -> str:
    """Format annual hours without redundant fractional zeroes."""
    return f"{value:,.10g}"


def _format_hours_text(value: float) -> str:
    """Format annual hours with a dot decimal separator for the text input."""
    return f"{value:.10g}"


def _ensure_sidebar_state() -> None:
    """Initialize sidebar widget state keys once to avoid default/state conflicts."""
    st.session_state.setdefault(DEPARTMENT_KEY, ALL_DEPARTMENTS_LABEL)
    st.session_state.setdefault(PROPOSED_WAGE_KEY, DEFAULT_PROPOSED_WAGE)
    st.session_state.setdefault(
        PROPOSED_WAGE_TEXT_KEY,
        _format_wage_text(float(st.session_state[PROPOSED_WAGE_KEY])),
    )
    st.session_state.setdefault(REQUIRED_SERVICE_KEY, DEFAULT_REQUIRED_SERVICE)
    st.session_state.setdefault(
        REQUIRED_SERVICE_TEXT_KEY,
        _format_service_text(int(st.session_state[REQUIRED_SERVICE_KEY])),
    )
    st.session_state.setdefault(HOURS_PER_YEAR_KEY, DEFAULT_HOURS_PER_YEAR)
    st.session_state.setdefault(
        HOURS_PER_YEAR_TEXT_KEY,
        _format_hours_text(float(st.session_state[HOURS_PER_YEAR_KEY])),
    )


def _rerun_dashboard() -> None:
    """Rerun only the dashboard fragment when a sidebar control changes."""
    st.rerun(DASHBOARD_FRAGMENT_KEY)


def _sync_wage_from_slider() -> None:
    """Sync the wage text field when the wage slider changes."""
    value = float(st.session_state[PROPOSED_WAGE_KEY])
    st.session_state[PROPOSED_WAGE_TEXT_KEY] = _format_wage_text(value)


def _sync_wage_from_text() -> None:
    """Parse and clamp the wage text field, then sync the wage slider."""
    raw = str(st.session_state.get(PROPOSED_WAGE_TEXT_KEY, "")).strip()
    cleaned = raw.replace("$", "").replace(",", ".").strip()
    current = float(
        st.session_state.get(PROPOSED_WAGE_KEY, DEFAULT_PROPOSED_WAGE)
    )
    try:
        parsed = float(cleaned)
    except ValueError:
        st.session_state[PROPOSED_WAGE_TEXT_KEY] = _format_wage_text(current)
        st.toast(
            f"Vui lòng nhập mức lương hợp lệ từ ${MIN_PROPOSED_WAGE:.2f} đến ${MAX_PROPOSED_WAGE:.2f}.",
            icon=":material/warning:",
        )
        return

    clamped = round(min(max(parsed, MIN_PROPOSED_WAGE), MAX_PROPOSED_WAGE), 2)
    st.session_state[PROPOSED_WAGE_KEY] = clamped
    st.session_state[PROPOSED_WAGE_TEXT_KEY] = _format_wage_text(clamped)
    if parsed < MIN_PROPOSED_WAGE or parsed > MAX_PROPOSED_WAGE:
        st.toast(
            f"Mức lương được giới hạn trong khoảng ${MIN_PROPOSED_WAGE:.2f}–${MAX_PROPOSED_WAGE:.2f}.",
            icon=":material/info:",
        )


def _sync_service_from_slider() -> None:
    """Sync the service years text field when the service slider changes."""
    value = int(st.session_state[REQUIRED_SERVICE_KEY])
    st.session_state[REQUIRED_SERVICE_TEXT_KEY] = _format_service_text(value)


def _sync_service_from_text() -> None:
    """Parse and clamp the service years text field, then sync the service slider."""
    raw = str(st.session_state.get(REQUIRED_SERVICE_TEXT_KEY, "")).strip()
    cleaned = raw.replace(",", ".").strip()
    current = int(
        st.session_state.get(REQUIRED_SERVICE_KEY, DEFAULT_REQUIRED_SERVICE)
    )
    try:
        parsed = float(cleaned)
    except ValueError:
        st.session_state[REQUIRED_SERVICE_TEXT_KEY] = _format_service_text(
            current
        )
        st.toast(
            f"Vui lòng nhập số năm thâm niên từ {MIN_REQUIRED_SERVICE} đến {MAX_REQUIRED_SERVICE}.",
            icon=":material/warning:",
        )
        return

    clamped = min(
        max(int(round(parsed)), MIN_REQUIRED_SERVICE), MAX_REQUIRED_SERVICE
    )
    st.session_state[REQUIRED_SERVICE_KEY] = clamped
    st.session_state[REQUIRED_SERVICE_TEXT_KEY] = _format_service_text(clamped)
    if parsed < MIN_REQUIRED_SERVICE or parsed > MAX_REQUIRED_SERVICE:
        st.toast(
            f"Thâm niên được giới hạn trong khoảng {MIN_REQUIRED_SERVICE}–{MAX_REQUIRED_SERVICE} năm.",
            icon=":material/info:",
        )


def _sync_hours_from_text() -> None:
    """Parse and clamp annual hours text field while keeping a dot decimal format."""
    raw = str(st.session_state.get(HOURS_PER_YEAR_TEXT_KEY, "")).strip()
    if "," in raw and "." in raw:
        cleaned = raw.replace(",", "").strip()
    else:
        cleaned = raw.replace(",", ".").strip()
    current = float(
        st.session_state.get(HOURS_PER_YEAR_KEY, DEFAULT_HOURS_PER_YEAR)
    )
    try:
        parsed = float(cleaned)
    except ValueError:
        st.session_state[HOURS_PER_YEAR_TEXT_KEY] = _format_hours_text(current)
        st.toast(
            f"Vui lòng nhập số giờ làm hợp lệ từ {MIN_HOURS_PER_YEAR:g} đến {MAX_HOURS_PER_YEAR:g}.",
            icon=":material/warning:",
        )
        return

    clamped = min(max(parsed, MIN_HOURS_PER_YEAR), MAX_HOURS_PER_YEAR)
    st.session_state[HOURS_PER_YEAR_KEY] = clamped
    st.session_state[HOURS_PER_YEAR_TEXT_KEY] = _format_hours_text(clamped)
    if parsed < MIN_HOURS_PER_YEAR or parsed > MAX_HOURS_PER_YEAR:
        st.toast(
            f"Giờ làm/năm được giới hạn trong khoảng {MIN_HOURS_PER_YEAR:g}–{MAX_HOURS_PER_YEAR:g}.",
            icon=":material/info:",
        )


def _reset_scenario() -> None:
    """Reset all scenario controls to default values and trigger a full rerun."""
    st.session_state[DEPARTMENT_KEY] = ALL_DEPARTMENTS_LABEL
    st.session_state[PROPOSED_WAGE_KEY] = DEFAULT_PROPOSED_WAGE
    st.session_state[PROPOSED_WAGE_TEXT_KEY] = _format_wage_text(
        DEFAULT_PROPOSED_WAGE
    )
    st.session_state[REQUIRED_SERVICE_KEY] = DEFAULT_REQUIRED_SERVICE
    st.session_state[REQUIRED_SERVICE_TEXT_KEY] = _format_service_text(
        DEFAULT_REQUIRED_SERVICE
    )
    st.session_state[HOURS_PER_YEAR_KEY] = DEFAULT_HOURS_PER_YEAR
    st.session_state[HOURS_PER_YEAR_TEXT_KEY] = _format_hours_text(
        DEFAULT_HOURS_PER_YEAR
    )


def apply_pending_scenario_load() -> None:
    """Apply any queued scenario load and show queued notifications before widgets render."""
    pending_config: Optional[ScenarioConfig] = st.session_state.pop(
        PENDING_LOAD_CONFIG_KEY, None
    )
    if pending_config is not None:
        st.session_state[DEPARTMENT_KEY] = (
            pending_config.selected_department or ALL_DEPARTMENTS_LABEL
        )
        st.session_state[PROPOSED_WAGE_KEY] = pending_config.proposed_wage
        st.session_state[PROPOSED_WAGE_TEXT_KEY] = _format_wage_text(
            pending_config.proposed_wage
        )
        st.session_state[REQUIRED_SERVICE_KEY] = (
            pending_config.required_service_years
        )
        st.session_state[REQUIRED_SERVICE_TEXT_KEY] = _format_service_text(
            pending_config.required_service_years
        )
        st.session_state[HOURS_PER_YEAR_KEY] = pending_config.hours_per_year
        st.session_state[HOURS_PER_YEAR_TEXT_KEY] = _format_hours_text(
            pending_config.hours_per_year
        )

    if st.session_state.pop(PENDING_CLEAR_NAME_KEY, False):
        st.session_state[SCENARIO_NAME_INPUT_KEY] = ""

    pending_toast = st.session_state.pop(PENDING_TOAST_KEY, None)
    if pending_toast is not None:
        message, icon = pending_toast
        st.toast(message, icon=icon)


def _default_scenario_name(counter: int, config: ScenarioConfig) -> str:
    """Generate a concise descriptive default name for a saved scenario."""
    if config.selected_department:
        return (
            f"Kịch bản {counter} ({config.selected_department} · "
            f"${config.proposed_wage:.2f})"
        )
    return (
        f"Kịch bản {counter} (${config.proposed_wage:.2f} · "
        f"≥{config.required_service_years} năm)"
    )


def _save_current_scenario(
    employees: pd.DataFrame,
    *,
    from_callback: bool = True,
) -> None:
    """Save the active scenario configuration into session state."""
    config = get_scenario_config()
    saved: list[SavedScenario] = st.session_state.setdefault(
        SAVED_SCENARIOS_KEY, []
    )
    existing = next((item for item in saved if item.config == config), None)
    if existing is not None:
        message = f'Cấu hình này đã được lưu trong "{existing.name}".'
        if from_callback:
            st.toast(message, icon=":material/info:")
        else:
            st.session_state[PENDING_TOAST_KEY] = (message, ":material/info:")
        return

    counter = int(st.session_state.get(SCENARIO_COUNTER_KEY, 0)) + 1
    st.session_state[SCENARIO_COUNTER_KEY] = counter

    raw_name = str(st.session_state.get(SCENARIO_NAME_INPUT_KEY, "")).strip()
    name = raw_name or _default_scenario_name(counter, config)

    saved.append(
        build_saved_scenario(
            employees=employees,
            config=config,
            name=name,
            scenario_id=f"scn-{counter}",
        )
    )
    toast_msg = f'Đã lưu "{name}" vào tab So sánh kịch bản.'
    if from_callback:
        st.session_state[SCENARIO_NAME_INPUT_KEY] = ""
        st.toast(toast_msg, icon=":material/check_circle:")
    else:
        st.session_state[PENDING_CLEAR_NAME_KEY] = True
        st.session_state[PENDING_TOAST_KEY] = (
            toast_msg,
            ":material/check_circle:",
        )


def _queue_load_scenario(item: SavedScenario) -> None:
    """Queue a saved scenario to be restored into sidebar widgets on next full rerun."""
    st.session_state[PENDING_LOAD_CONFIG_KEY] = item.config
    st.session_state[PENDING_TOAST_KEY] = (
        f'Đã nạp lại "{item.name}" lên thanh bên.',
        ":material/upload:",
    )
    st.rerun()


def _delete_scenario(scenario_id: str) -> None:
    """Remove a single saved scenario and trigger a full rerun to sync sidebar count."""
    saved: list[SavedScenario] = st.session_state.get(SAVED_SCENARIOS_KEY, [])
    removed = next((item for item in saved if item.id == scenario_id), None)
    st.session_state[SAVED_SCENARIOS_KEY] = [
        item for item in saved if item.id != scenario_id
    ]
    if st.session_state.get(BASELINE_SCENARIO_KEY) == scenario_id:
        st.session_state.pop(BASELINE_SCENARIO_KEY, None)
    if removed is not None:
        st.session_state[PENDING_TOAST_KEY] = (
            f'Đã xóa "{removed.name}".',
            ":material/delete:",
        )
    st.rerun()


def _clear_all_scenarios() -> None:
    """Remove all saved scenarios from session state and trigger a full rerun."""
    st.session_state[SAVED_SCENARIOS_KEY] = []
    st.session_state.pop(BASELINE_SCENARIO_KEY, None)
    st.session_state[PENDING_TOAST_KEY] = (
        "Đã xóa toàn bộ kịch bản đã lưu.",
        ":material/delete_sweep:",
    )
    st.rerun()


def render_sidebar(employees: pd.DataFrame) -> None:
    """Render scenario controls in the sidebar that target the dashboard fragment."""
    _ensure_sidebar_state()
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
        st.text_input(
            "Mức lương giờ đề xuất ($)",
            placeholder=_format_wage_text(DEFAULT_PROPOSED_WAGE),
            key=PROPOSED_WAGE_TEXT_KEY,
            on_change=_sync_wage_from_text,
        )
        st.slider(
            "Thanh trượt mức lương giờ đề xuất",
            min_value=MIN_PROPOSED_WAGE,
            max_value=MAX_PROPOSED_WAGE,
            step=WAGE_STEP,
            format="$%.2f",
            label_visibility="collapsed",
            key=PROPOSED_WAGE_KEY,
            on_change=_sync_wage_from_slider,
        )
        st.text_input(
            "Thâm niên tối thiểu (năm)",
            placeholder=_format_service_text(DEFAULT_REQUIRED_SERVICE),
            key=REQUIRED_SERVICE_TEXT_KEY,
            on_change=_sync_service_from_text,
        )
        st.slider(
            "Thanh trượt thâm niên tối thiểu (năm)",
            min_value=MIN_REQUIRED_SERVICE,
            max_value=MAX_REQUIRED_SERVICE,
            step=1,
            label_visibility="collapsed",
            key=REQUIRED_SERVICE_KEY,
            on_change=_sync_service_from_slider,
        )
        st.text_input(
            "Giờ làm có lương mỗi năm",
            placeholder=_format_hours_text(DEFAULT_HOURS_PER_YEAR),
            help="Dùng để ước tính chi phí lương năm. Mặc định: 2667.77264 giờ/năm.",
            key=HOURS_PER_YEAR_TEXT_KEY,
            on_change=_sync_hours_from_text,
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

        st.divider()
        st.subheader("Lưu để so sánh", icon=":material/bookmark_add:")
        st.text_input(
            "Tên kịch bản (tùy chọn)",
            placeholder="VD: Phương án cơ sở $15",
            key=SCENARIO_NAME_INPUT_KEY,
        )
        st.button(
            "Lưu kịch bản hiện tại",
            icon=":material/bookmark_add:",
            type="primary",
            width="stretch",
            key="save-scenario-btn",
            on_click=_save_current_scenario,
            args=(employees,),
        )
        saved_count = len(st.session_state.get(SAVED_SCENARIOS_KEY, []))
        if saved_count > 0:
            st.caption(
                f"Đã lưu **{saved_count}** kịch bản trong phiên này. Mở tab **So sánh kịch bản** để đối chiếu."
            )
        else:
            st.caption(
                "Lưu các cấu hình khác nhau để đối chiếu ở tab **So sánh kịch bản**."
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
        hours_per_year=float(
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
          <span class="scenario-meta">{_format_hours_per_year(config.hours_per_year)} giờ/năm · {employee_count:,} nhân viên</span>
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


def _render_dual_kpi_header(kpis: ScenarioKPIs) -> None:
    """Render two animated KPI headers aligned directly over the dual bar columns."""
    cost_start = float(st.session_state.get("_prev_kpi_annual_cost", kpis.annual_cost))
    count_start = float(
        st.session_state.get("_prev_kpi_impacted_count", kpis.impacted_count)
    )
    st.session_state["_prev_kpi_annual_cost"] = float(kpis.annual_cost)
    st.session_state["_prev_kpi_impacted_count"] = float(kpis.impacted_count)

    cost_label = f"Chi phí tăng lương / năm{kpis.metric_scope}"
    count_label = f"Nhân viên được tăng lương{kpis.metric_scope}"
    cost_sub = (
        f"<strong>+{kpis.payroll_increase_pct:.1f}%</strong> quỹ lương · "
        f"TB +${round(kpis.avg_increase_per_impacted):,}"
        if kpis.impacted_count > 0
        else "Chưa phát sinh chi phí"
    )
    count_sub = (
        f"<strong>{kpis.impacted_share:.1f}%</strong> trên {kpis.total_employees:,} nhân sự"
    )

    html = f"""
    <div class="dual-kpi-header">
      <div class="dual-kpi-dept-label">Phòng ban</div>
      <div class="dual-kpi-col" aria-label="{escape(cost_label)}: ${round(kpis.annual_cost):,}">
        <div class="dual-kpi-label">{escape(cost_label)}</div>
        <div class="dual-kpi-value" id="kpi-annual-cost">${round(cost_start):,}</div>
        <div class="dual-kpi-sub">{cost_sub}</div>
      </div>
      <div></div>
      <div class="dual-kpi-col" aria-label="{escape(count_label)}: {round(kpis.impacted_count):,}">
        <div class="dual-kpi-label">{escape(count_label)}</div>
        <div class="dual-kpi-value" id="kpi-impacted-count">{round(count_start):,}</div>
        <div class="dual-kpi-sub">{count_sub}</div>
      </div>
    </div>
    <script>
      (() => {{
        const animateKpi = (id, target, fallbackStart, prefix) => {{
          const el = document.getElementById(id);
          if (!el) return;
          const state = (window.__kpiAnim = window.__kpiAnim || {{}});
          if (state[id] && state[id].raf) cancelAnimationFrame(state[id].raf);
          const start = state[id] && Number.isFinite(state[id].val)
            ? state[id].val
            : fallbackStart;
          const fmt = (v) => prefix + Math.round(v).toLocaleString("en-US");
          if (
            Math.round(start) === Math.round(target) ||
            window.matchMedia("(prefers-reduced-motion: reduce)").matches
          ) {{
            el.textContent = fmt(target);
            state[id] = {{ val: target, raf: null }};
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
              state[id] = {{ val: current, raf: requestAnimationFrame(step) }};
            }} else {{
              el.textContent = fmt(target);
              state[id] = {{ val: target, raf: null }};
            }}
          }};
          el.textContent = fmt(start);
          state[id] = {{ val: start, raf: requestAnimationFrame(step) }};
        }};
        animateKpi("kpi-annual-cost", {float(kpis.annual_cost):.6f}, {cost_start:.6f}, "$");
        animateKpi("kpi-impacted-count", {float(kpis.impacted_count):.6f}, {count_start:.6f}, "");
      }})();
    </script>
    """
    st.html(html, unsafe_allow_javascript=True)


def render_department_section(
    impact_by_department: pd.DataFrame,
    kpis: ScenarioKPIs,
    selected_department: Optional[str],
) -> None:
    """Render unified department card with aligned KPI headers and dual bar chart."""
    dept_caption = (
        f"Đang làm nổi bật phòng ban {selected_department} · sắp xếp theo chi phí tăng giảm dần"
        if selected_department
        else "Xếp hạng theo chi phí tăng hàng năm và quy mô nhân sự được điều chỉnh"
    )
    with st.card(
        "Tác động theo phòng ban",
        icon=":material/bar_chart:",
        caption=dept_caption,
        help="Các phòng ban dùng chung một trục ngang (sắp xếp theo chi phí tăng giảm dần) để đối chiếu trực tiếp ngân sách và số nhân viên bị ảnh hưởng.",
        key="card-department",
        elevated=True,
        border=True,
    ):
        _render_dual_kpi_header(kpis)
        st.echarts_chart(
            make_department_dual_chart(impact_by_department, selected_department),
            width="stretch",
            height=524,
            key="department-dual-chart",
            alt="So sánh chi phí tăng lương hàng năm và số lượng nhân viên được tăng theo từng phòng ban",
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


def render_comparison_tab(employees: pd.DataFrame) -> None:
    """Render the saved scenarios comparison tab with table, charts, and management."""
    saved_scenarios: list[SavedScenario] = st.session_state.get(
        SAVED_SCENARIOS_KEY, []
    )

    if not saved_scenarios:
        with st.card(
            "Chưa có kịch bản nào được lưu",
            icon=":material/compare_arrows:",
            caption="Lưu các cấu hình khác nhau để so sánh trực tiếp chi phí, nhân sự và tác động theo phòng ban.",
            key="card-compare-empty",
            elevated=True,
            border=True,
        ):
            st.html(
                """
                <div class="compare-empty-state">
                  <p>Điều chỉnh mức lương giờ đề xuất, thâm niên tối thiểu hoặc phòng ban ở thanh bên,
                  sau đó nhấn <strong>Lưu kịch bản hiện tại</strong> để thêm vào danh sách so sánh.</p>
                </div>
                """
            )
            if st.button(
                "Lưu kịch bản hiện tại ngay",
                icon=":material/bookmark_add:",
                type="primary",
                key="empty-save-current-btn",
            ):
                _save_current_scenario(employees, from_callback=False)
                st.rerun()
        return

    scenario_ids = [item.id for item in saved_scenarios]
    scenario_name_by_id = {item.id: item.name for item in saved_scenarios}
    if st.session_state.get(BASELINE_SCENARIO_KEY) not in scenario_ids:
        st.session_state[BASELINE_SCENARIO_KEY] = scenario_ids[0]

    unique_scopes = {
        item.config.selected_department or ALL_DEPARTMENTS_LABEL
        for item in saved_scenarios
    }

    with st.card(
        "Bảng so sánh kịch bản",
        icon=":material/compare_arrows:",
        caption=f"Đang đối chiếu {len(saved_scenarios)} kịch bản đã lưu trong phiên hiện tại",
        key="card-compare-table",
        elevated=True,
        border=True,
    ):
        baseline_col, info_col = st.columns([2, 3], vertical_alignment="bottom")
        with baseline_col:
            baseline_id = st.selectbox(
                "Kịch bản mốc (tính chênh lệch)",
                options=scenario_ids,
                format_func=lambda sid: scenario_name_by_id[sid],
                key=BASELINE_SCENARIO_KEY,
                disabled=len(saved_scenarios) < 2,
            )
        with info_col:
            if len(unique_scopes) > 1:
                st.caption(
                    "Lưu ý: Các kịch bản đang có phạm vi phòng ban khác nhau. "
                    "Hãy đối chiếu cùng cột **Phạm vi** khi đọc tổng chi phí và số nhân sự."
                )
            elif len(saved_scenarios) == 1:
                st.caption(
                    "Điều chỉnh tham số ở thanh bên rồi lưu thêm ít nhất 1 kịch bản nữa để xem chênh lệch so với mốc."
                )

        comparison_df = build_comparison_table(saved_scenarios, baseline_id)
        st.dataframe(
            comparison_df,
            column_config={
                "name": st.column_config.TextColumn("Kịch bản", width="medium"),
                "scope": st.column_config.TextColumn("Phạm vi", width="small"),
                "proposed_wage": st.column_config.NumberColumn(
                    "Lương đề xuất", format="$%.2f"
                ),
                "required_service_years": st.column_config.NumberColumn(
                    "Thâm niên tối thiểu", format="%d năm"
                ),
                "hours_per_year": st.column_config.NumberColumn(
                    "Giờ / năm", format="%,.5f"
                ),
                "annual_cost": st.column_config.NumberColumn(
                    "Chi phí tăng / năm", format="$%,.0f"
                ),
                "cost_delta": st.column_config.TextColumn("Chênh lệch chi phí"),
                "payroll_increase_pct": st.column_config.NumberColumn(
                    "Tăng quỹ lương", format="+%.1f%%"
                ),
                "impacted_count": st.column_config.NumberColumn(
                    "Nhân viên được tăng", format="%,d"
                ),
                "headcount_delta": st.column_config.TextColumn(
                    "Chênh lệch nhân viên"
                ),
                "impacted_share": st.column_config.ProgressColumn(
                    "Tỷ lệ bị ảnh hưởng",
                    min_value=0.0,
                    max_value=100.0,
                    format="%.1f%%",
                ),
                "avg_increase_per_impacted": st.column_config.NumberColumn(
                    "Tăng TB / NV", format="$%,.0f"
                ),
            },
            hide_index=True,
            width="stretch",
            alt="Bảng tổng hợp so sánh các kịch bản tăng lương đã lưu",
        )

    cost_col, headcount_col = st.columns(2, gap="medium")
    with cost_col.card(
        "So sánh chi phí tăng lương / năm",
        icon=":material/payments:",
        caption="Tổng ngân sách phát sinh theo phạm vi của từng kịch bản",
        key="card-compare-cost",
        elevated=True,
        border=True,
    ):
        st.echarts_chart(
            make_scenario_metric_comparison_chart(
                saved_scenarios, "annual_cost", baseline_id
            ),
            width="stretch",
            height=330,
            key="compare-cost-chart",
            alt="Biểu đồ cột so sánh chi phí tăng lương hằng năm giữa các kịch bản",
        )

    with headcount_col.card(
        "So sánh nhân sự được tăng lương",
        icon=":material/groups:",
        caption="Số lượng nhân viên đủ điều kiện tăng lương ở từng kịch bản",
        key="card-compare-headcount",
        elevated=True,
        border=True,
    ):
        st.echarts_chart(
            make_scenario_metric_comparison_chart(
                saved_scenarios, "impacted_count", baseline_id
            ),
            width="stretch",
            height=330,
            key="compare-headcount-chart",
            alt="Biểu đồ cột so sánh số nhân viên được tăng lương giữa các kịch bản",
        )

    with st.card(
        "So sánh chi tiết theo phòng ban",
        icon=":material/apartment:",
        caption="Đối chiếu từng phòng ban trên toàn công ty theo tham số lương, thâm niên và số giờ của mỗi kịch bản",
        key="card-compare-dept",
        elevated=True,
        border=True,
    ):
        metric_options = {
            "annual_increase": "Chi phí tăng / năm ($)",
            "employees_impacted": "Nhân viên được tăng",
        }
        selected_metric = st.radio(
            "Chỉ số so sánh theo phòng ban",
            options=list(metric_options.keys()),
            format_func=lambda key: metric_options[key],
            horizontal=True,
            label_visibility="collapsed",
            key=DEPT_COMPARE_METRIC_KEY,
        )
        departments, values_by_scenario_id = build_department_comparison_data(
            employees, saved_scenarios, selected_metric
        )
        dept_chart_height = min(
            780, max(500, len(departments) * (24 + len(saved_scenarios) * 7))
        )
        st.echarts_chart(
            make_scenario_department_comparison_chart(
                departments,
                values_by_scenario_id,
                saved_scenarios,
                selected_metric,
            ),
            width="stretch",
            height=dept_chart_height,
            key="compare-department-chart",
            alt="Biểu đồ cột nhóm so sánh tác động giữa các kịch bản theo từng phòng ban",
        )

    with st.card(
        "Quản lý kịch bản đã lưu",
        icon=":material/bookmarks:",
        caption="Nạp lại tham số lên thanh bên để tinh chỉnh tiếp hoặc xóa các kịch bản không còn cần thiết",
        key="card-compare-manage",
        elevated=True,
        border=True,
    ):
        header_col, clear_col = st.columns([4, 1], vertical_alignment="center")
        with header_col:
            st.caption(
                f"Hiện có **{len(saved_scenarios)}** kịch bản được lưu trong phiên làm việc."
            )
        with clear_col:
            if st.button(
                "Xóa tất cả",
                icon=":material/delete_sweep:",
                width="stretch",
                key="clear-all-scenarios-btn",
            ):
                _clear_all_scenarios()

        for idx, item in enumerate(saved_scenarios):
            color = scenario_color(idx)
            scope = escape(item.config.selected_department or ALL_DEPARTMENTS_LABEL)
            is_baseline = item.id == baseline_id and len(saved_scenarios) > 1
            badge_html = (
                '<span class="saved-scenario-badge">Mốc</span>'
                if is_baseline
                else ""
            )
            info_c, load_c, del_c = st.columns(
                [5, 2, 1], vertical_alignment="center"
            )
            with info_c:
                st.html(
                    f"""
                    <div class="saved-scenario-row">
                      <span class="saved-scenario-swatch" style="background:{color}"></span>
                      <div class="saved-scenario-text">
                        <div class="saved-scenario-title">
                          {escape(item.name)}{badge_html}
                        </div>
                        <div class="saved-scenario-meta">
                          {scope} · Sàn ${item.config.proposed_wage:.2f}/giờ ·
                          Thâm niên ≥ {item.config.required_service_years} năm ·
                          {_format_hours_per_year(item.config.hours_per_year)} giờ/năm
                        </div>
                      </div>
                    </div>
                    """
                )
            with load_c:
                if st.button(
                    "Nạp lại thanh bên",
                    icon=":material/upload:",
                    width="stretch",
                    key=f"load-scenario-{item.id}",
                ):
                    _queue_load_scenario(item)
            with del_c:
                if st.button(
                    "Xóa",
                    icon=":material/delete_outline:",
                    width="stretch",
                    key=f"delete-scenario-{item.id}",
                ):
                    _delete_scenario(item.id)
