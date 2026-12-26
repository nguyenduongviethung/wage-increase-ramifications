from html import escape
from math import ceil
from pathlib import Path
from typing import Optional

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


DATA_PATH = Path(__file__).parent / "data" / "wage_data.csv"
RATE_COLUMN = "Hrly Rate"
SERVICE_COLUMN = "Service Time in Years"
DEPARTMENT_COLUMN = "Budget Area"
COLORS = {
    "affected": "#2563EB",
    "unaffected": "#D9DEE8",
    "affected_dark": "#1D4ED8",
    "affected_light": "#93C5FD",
    "unaffected_dark": "#64748B",
    "unaffected_light": "#CBD5E1",
    "line": "#334155",
    "accent": "#FF8A3D",
}


@st.cache_data
def load_employee_data() -> pd.DataFrame:
    employees = pd.read_csv(DATA_PATH)
    required_columns = {RATE_COLUMN, SERVICE_COLUMN, DEPARTMENT_COLUMN}
    missing_columns = required_columns.difference(employees.columns)
    if missing_columns:
        raise ValueError(f"CSV is missing required columns: {', '.join(sorted(missing_columns))}")
    if employees[list(required_columns)].isna().any().any():
        raise ValueError("CSV contains missing wages, service years, or department values.")
    return employees


def simulate_increase(
    employees: pd.DataFrame,
    proposed_wage: float,
    required_service_years: int,
    hours_per_year: int,
) -> pd.DataFrame:
    result = employees.copy()
    result["Impacted"] = (
        result[RATE_COLUMN].lt(proposed_wage)
        & result[SERVICE_COLUMN].ge(required_service_years)
    )
    result["Projected Rate"] = result[RATE_COLUMN].where(
        ~result["Impacted"], proposed_wage
    )
    result["Annual Increase"] = (
        result["Projected Rate"] - result[RATE_COLUMN]
    ).clip(lower=0) * hours_per_year
    return result


def make_impact_share_chart(
    employees: pd.DataFrame, selected_department: Optional[str]
) -> go.Figure:
    fig = go.Figure()
    populations = []
    if selected_department:
        department_employees = employees.loc[
            employees[DEPARTMENT_COLUMN].eq(selected_department)
        ]
        populations.append(
            (
                selected_department,
                department_employees,
                COLORS["affected_dark"],
                COLORS["unaffected_dark"],
                "phòng ban",
            )
        )
        populations.append(
            (
                "Toàn công ty",
                employees,
                COLORS["affected_light"],
                COLORS["unaffected_light"],
                "công ty",
            )
        )
    else:
        populations.append(
            (
                "Toàn công ty",
                employees,
                COLORS["affected"],
                COLORS["unaffected"],
                "",
            )
        )

    for row_label, population, affected_color, unaffected_color, scope in populations:
        total = len(population)
        impacted_count = int(population["Impacted"].sum())
        for count, label, color in (
            (impacted_count, "Được tăng lương", affected_color),
            (
                total - impacted_count,
                "Không thay đổi",
                unaffected_color,
            ),
        ):
            share = count / total * 100 if total else 0
            trace_name = f"{label} · {scope}" if scope else label
            fig.add_bar(
                x=[share],
                y=[row_label],
                orientation="h",
                name=trace_name,
                marker_color=color,
                customdata=[[count, share]],
                text=[f"{count:,} ({share:.1f}%)" if share >= 14 else ""],
                textposition="inside",
                insidetextanchor="middle",
                hovertemplate=(
                    f"{trace_name}<br>%{{customdata[0]:,}} nhân viên"
                    " (%{customdata[1]:.1f}%)<extra></extra>"
                ),
            )

    row_order = (
        ["Toàn công ty", selected_department]
        if selected_department
        else ["Toàn công ty"]
    )
    fig.update_layout(
        barmode="stack",
        xaxis={"range": [0, 100], "ticksuffix": "%", "title": None},
        yaxis={
            "visible": bool(selected_department),
            "categoryorder": "array",
            "categoryarray": row_order,
        },
        showlegend=False,
        height=140,
        margin={"l": 125 if selected_department else 8, "r": 8, "t": 8, "b": 24},
    )
    return fig


def render_impact_legend(selected_department: Optional[str]) -> None:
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


def make_scatter_chart(
    employees: pd.DataFrame,
    proposed_wage: float,
    required_service_years: int,
    selected_department: Optional[str],
) -> go.Figure:
    fig = go.Figure()
    if selected_department:
        selected = employees[DEPARTMENT_COLUMN].eq(selected_department)
        groups = (
            (
                ~employees["Impacted"] & ~selected,
                "Không tăng · Phòng ban khác",
                COLORS["unaffected_light"],
            ),
            (
                employees["Impacted"] & ~selected,
                "Được tăng · Phòng ban khác",
                COLORS["affected_light"],
            ),
            (
                ~employees["Impacted"] & selected,
                f"Không tăng · {selected_department}",
                COLORS["unaffected_dark"],
            ),
            (
                employees["Impacted"] & selected,
                f"Được tăng · {selected_department}",
                COLORS["affected_dark"],
            ),
        )
    else:
        groups = (
            (~employees["Impacted"], "Không thay đổi", COLORS["unaffected"]),
            (employees["Impacted"], "Được tăng lương", COLORS["affected"]),
        )

    for mask, label, color in groups:
        group = employees.loc[mask]
        fig.add_trace(
            go.Scatter(
                x=group[SERVICE_COLUMN],
                y=group[RATE_COLUMN],
                mode="markers",
                name=label,
                marker={"color": color, "size": 7, "opacity": 0.72},
                customdata=group[[DEPARTMENT_COLUMN, "Projected Rate"]],
                hovertemplate=(
                    "Thâm niên: %{x:.1f} năm<br>Lương hiện tại: $%{y:.2f}"
                    "<br>Phòng ban: %{customdata[0]}"
                    "<br>Lương dự kiến: $%{customdata[1]:.2f}<extra></extra>"
                ),
            )
        )
    fig.add_hline(
        y=proposed_wage,
        line_dash="dash",
        line_color=COLORS["accent"],
        annotation_text=f"Mức sàn đề xuất: ${proposed_wage:.2f}",
        annotation_position="top left",
    )
    fig.add_vline(
        x=required_service_years,
        line_dash="dash",
        line_color=COLORS["accent"],
        annotation_text=f"{required_service_years} năm",
        annotation_position="bottom right",
    )
    fig.update_layout(
        title="Tác động theo mức lương và thâm niên",
        xaxis_title="Thâm niên (năm)",
        yaxis_title="Lương hiện tại / giờ",
        yaxis_tickprefix="$",
        legend_title_text="",
        height=420,  # <--- Thêm dòng này
        margin={"l": 12, "r": 12, "t": 55, "b": 12},
        hovermode="closest",
    )
    return fig


def make_department_chart(
    impact_by_department: pd.DataFrame,
    metric: str,
    selected_department: Optional[str],
    prefix: str = "",
) -> go.Figure:
    chart_data = impact_by_department.sort_values(metric, ascending=True)
    colors = (
        [
            COLORS["affected_dark"]
            if department == selected_department
            else COLORS["affected_light"]
            for department in chart_data[DEPARTMENT_COLUMN]
        ]
        if selected_department
        else COLORS["affected"]
    )
    fig = go.Figure(
        go.Bar(
            x=chart_data[metric],
            y=chart_data[DEPARTMENT_COLUMN],
            orientation="h",
            marker_color=colors,
            text=chart_data[metric].map(
                lambda value: f"${value:,.0f}" if prefix == "$" else f"{value:,.0f}"
            ),
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "%{y}<br>"
                + ("Tăng chi phí năm: $%{x:,.0f}" if prefix == "$" else "Nhân viên: %{x:,.0f}")
                + "<extra></extra>"
            ),
        )
    )
    fig.update_layout(
        xaxis={"visible": False},
        yaxis_title=None,
        showlegend=False,
        height=498,  # <--- Thêm dòng này (tinh chỉnh +-10px nếu cần khớp từng pixel)
        margin={"l": 8, "r": 55, "t": 45, "b": 8},
    )
    return fig


def make_distribution_chart(
    employees: pd.DataFrame,
    rate_column: str,
    title: str,
    wage_bands: list[int],
    y_axis_max: int,
    y_axis_step: int,
    selected_department: Optional[str],
) -> go.Figure:
    chart_data = employees[
        [rate_column, "Impacted", DEPARTMENT_COLUMN]
    ].copy()
    chart_data["Wage band"] = chart_data[rate_column].astype(int)

    fig = go.Figure()
    if selected_department:
        groups = (
            (
                True,
                True,
                f"Được tăng · {selected_department}",
                COLORS["affected_dark"],
            ),
            (True, False, "Được tăng · Phòng ban khác", COLORS["affected_light"]),
            (
                False,
                True,
                f"Không tăng · {selected_department}",
                COLORS["unaffected_dark"],
            ),
            (False, False, "Không tăng · Phòng ban khác", COLORS["unaffected_light"]),
        )
    else:
        groups = (
            (True, None, "Được tăng lương", COLORS["affected"]),
            (False, None, "Nhóm còn lại", COLORS["unaffected"]),
        )

    for impacted, in_selected_department, label, color in groups:
        mask = chart_data["Impacted"].eq(impacted)
        if in_selected_department is not None:
            assert selected_department is not None
            selected = chart_data[DEPARTMENT_COLUMN].eq(selected_department)
            mask &= selected if in_selected_department else ~selected
        counts = (
            chart_data.loc[mask]
            .groupby("Wage band")
            .size()
            .reindex(wage_bands, fill_value=0)
        )
        fig.add_bar(
            x=wage_bands,
            y=counts,
            name=label,
            marker_color=color,
            hovertemplate="$%{x}–$%{x}.99/giờ<br>%{y} nhân viên<extra></extra>",
        )

    rates = chart_data[rate_column]
    mean_rate = float(rates.mean())
    standard_deviation = float(rates.std(ddof=0))
    if standard_deviation > 0:
        centers = [band + 0.5 for band in wage_bands]
        curve = [
            len(rates)
            * (1 / (standard_deviation * (2 * 3.141592653589793) ** 0.5))
            * 2.718281828459045 ** (-0.5 * ((center - mean_rate) / standard_deviation) ** 2)
            for center in centers
        ]
        fig.add_scatter(
            x=wage_bands,
            y=curve,
            mode="lines",
            name="Đường phân phối tham chiếu",
            line={"color": COLORS["line"], "width": 2},
            hoverinfo="skip",
        )

    fig.update_layout(
        title=title,
        barmode="stack",
        xaxis_title="Khoảng lương theo giờ",
        yaxis={
            "title": "Số nhân viên",
            "range": [0, y_axis_max],
            "tick0": 0,
            "dtick": y_axis_step,
        },
        xaxis={
            "range": [wage_bands[0] - 0.5, wage_bands[-1] + 0.5],
            "tickmode": "linear",
            "tick0": 0,
            "dtick": 2,
            "tickprefix": "$",
        },
        legend_title_text="",
        legend_traceorder="reversed",
        height=340,
        margin={"l": 12, "r": 12, "t": 50, "b": 12},
    )
    return fig


def main() -> None:
    st.set_page_config(
        page_title="Mô phỏng kịch bản tăng lương",
        page_icon="📊",
        layout="wide",
    )
    st.markdown(
        """
        <style>
        .stApp { background: #F3F7FC; color: #243247; }
        [data-testid="stHeader"] { background: transparent; }
        [data-testid="stMetric"] {
            background: #FFFFFF; padding: 18px 20px; border-radius: 16px;
            border: 1px solid #DBEAFE; border-top: 3px solid #2563EB;
            box-shadow: 0 6px 20px #243B530D;
        }
        [data-testid="stMetricLabel"],
        [data-testid="stMetricLabel"] > div,
        [data-testid="stMetricLabel"] p {
            color: #64748B; white-space: normal; overflow-wrap: anywhere;
            line-height: 1.25;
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
            min-height: 52px; margin-bottom: 4px;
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
        .impact-legend {
            display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
            align-items: center; column-gap: 12px; row-gap: 6px;
            height: 52px; /* Đổi từ min-height sang height cố định */
            margin-bottom: 4px;
            color: #475569; font-size: 0.78rem;
        }

        [data-testid="stMetric"] {
            background: #FFFFFF; padding: 18px 20px; border-radius: 16px;
            border: 1px solid #DBEAFE; border-top: 3px solid #2563EB;
            box-shadow: 0 6px 20px #243B530D;
            min-height: 118px; /* Khóa chiều cao tối thiểu để tên phòng ban dài không đẩy lệch */
            display: flex;
            flex-direction: column;
            justify-content: center;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    employees = load_employee_data()
    with st.sidebar:
        st.header("Thiết lập kịch bản")
        department_options = ["Toàn công ty", *sorted(employees[DEPARTMENT_COLUMN].unique())]
        department_selection = st.selectbox("Phòng ban", department_options)
        selected_department = (
            None if department_selection == "Toàn công ty" else department_selection
        )
        st.caption("Chọn phòng ban để làm nổi bật và so sánh với toàn công ty.")
        proposed_wage = st.slider(
            "Mức lương giờ đề xuất",
            min_value=10.0,
            max_value=30.0,
            value=15.0,
            step=0.5,
            format="$%.2f",
        )
        required_service = st.slider(
            "Thâm niên tối thiểu (năm)",
            min_value=0,
            max_value=35,
            value=0,
            step=1,
        )
        hours_per_year = st.number_input(
            "Giờ làm có lương mỗi năm",
            min_value=1,
            max_value=4000,
            value=2080,
            step=40,
            help="Dùng để ước tính chi phí lương năm. Mặc định: 40 giờ × 52 tuần.",
        )
        st.caption("Chỉ tăng lương cho nhân viên đang có mức lương thấp hơn mức đề xuất.")

    scenario = simulate_increase(
        employees, proposed_wage, required_service, hours_per_year
    )
    impacted = scenario.loc[scenario["Impacted"]]
    count_impacted = len(impacted)
    annual_cost = float(scenario["Annual Increase"].sum())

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
        f'Dữ liệu phân tích gồm {len(scenario):,} nhân viên.</p>',
        unsafe_allow_html=True,
    )

    impact_by_department = (
        scenario.groupby(DEPARTMENT_COLUMN, as_index=False)
        .agg(
            annual_increase=("Annual Increase", "sum"),
            employees_impacted=("Impacted", "sum"),
        )
        .sort_values("annual_increase", ascending=False)
    )
    if selected_department:
        selected_impact = impact_by_department.loc[
            impact_by_department[DEPARTMENT_COLUMN].eq(selected_department)
        ].iloc[0]
        displayed_annual_cost = float(selected_impact["annual_increase"])
        displayed_impacted_count = int(selected_impact["employees_impacted"])
        metric_scope = f" · {selected_department}"
    else:
        displayed_annual_cost = annual_cost
        displayed_impacted_count = count_impacted
        metric_scope = ""

    impact_column, department_column = st.columns(2)
    with impact_column:
        st.subheader("Tỷ lệ nhân sự bị ảnh hưởng")
        render_impact_legend(selected_department)
        st.plotly_chart(
            make_impact_share_chart(scenario, selected_department),
            width="stretch",
        )
        st.plotly_chart(
            make_scatter_chart(
                scenario, proposed_wage, required_service, selected_department
            ),
            width="stretch",
            height="stretch",
        )
    with department_column:
        st.subheader("Tác động theo phòng ban")
        cost_metric, headcount_metric = st.columns(2)
        with cost_metric:
            st.metric(
                f"Chi phí tăng lương/năm{metric_scope}",
                f"${displayed_annual_cost:,.0f}",
            )
        with headcount_metric:
            st.metric(
                f"Nhân viên được tăng lương{metric_scope}",
                f"{displayed_impacted_count:,}",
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

    st.subheader("Phân phối mức lương")
    minimum_band = int(
        min(scenario[RATE_COLUMN].min(), scenario["Projected Rate"].min())
    )
    maximum_band = int(
        max(scenario[RATE_COLUMN].max(), scenario["Projected Rate"].max())
    )
    wage_bands = list(range(minimum_band, maximum_band + 1))
    current_max_count = scenario[RATE_COLUMN].astype(int).value_counts().max()
    projected_max_count = scenario["Projected Rate"].astype(int).value_counts().max()
    distribution_y_step = max(
        1, ceil(max(current_max_count, projected_max_count) * 1.1 / 5)
    )
    distribution_y_max = distribution_y_step * 5
    current, projected = st.columns(2)
    with current:
        st.plotly_chart(
            make_distribution_chart(
                scenario,
                RATE_COLUMN,
                "Mức lương hiện tại",
                wage_bands,
                distribution_y_max,
                distribution_y_step,
                selected_department,
            ),
            width="stretch",
        )
    with projected:
        st.plotly_chart(
            make_distribution_chart(
                scenario,
                "Projected Rate",
                "Sau khi áp dụng kịch bản",
                wage_bands,
                distribution_y_max,
                distribution_y_step,
                selected_department,
            ),
            width="stretch",
        )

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


if __name__ == "__main__":
    main()
