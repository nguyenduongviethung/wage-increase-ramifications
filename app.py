from math import ceil
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


DATA_PATH = Path(__file__).parent / "data" / "wage_data.csv"
RATE_COLUMN = "Hrly Rate"
SERVICE_COLUMN = "Service Time in Years"
DEPARTMENT_COLUMN = "Budget Area"
COLORS = {
    "affected": "#6D4AFF",
    "unaffected": "#D9DEE8",
    "line": "#343853",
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


def make_impact_share_chart(impacted_count: int, employee_count: int) -> go.Figure:
    unaffected_count = employee_count - impacted_count
    fig = go.Figure()
    for count, label, color in (
        (impacted_count, "Được tăng lương", COLORS["affected"]),
        (unaffected_count, "Không thay đổi", COLORS["unaffected"]),
    ):
        share = count / employee_count * 100 if employee_count else 0
        fig.add_bar(
            x=[share],
            y=["Nhân sự"],
            orientation="h",
            name=label,
            marker_color=color,
            customdata=[[count, share]],
            text=[f"{count:,} ({share:.1f}%)" if share >= 14 else ""],
            textposition="inside",
            insidetextanchor="middle",
            hovertemplate=(
                f"{label}<br>%{{customdata[0]:,}} nhân viên"
                " (%{customdata[1]:.1f}%)<extra></extra>"
            ),
        )
    fig.update_layout(
        title="Tỷ lệ nhân sự bị ảnh hưởng",
        barmode="stack",
        xaxis={"range": [0, 100], "ticksuffix": "%", "title": None},
        yaxis={"visible": False},
        legend={"orientation": "h", "y": 1.25, "x": 0},
        height=175,
        margin={"l": 8, "r": 8, "t": 65, "b": 12},
    )
    return fig


def make_scatter_chart(
    employees: pd.DataFrame, proposed_wage: float, required_service_years: int
) -> go.Figure:
    fig = go.Figure()
    for impacted, label, color in (
        (False, "No increase", COLORS["unaffected"]),
        (True, "Receives increase", COLORS["affected"]),
    ):
        group = employees.loc[employees["Impacted"].eq(impacted)]
        fig.add_trace(
            go.Scatter(
                x=group[SERVICE_COLUMN],
                y=group[RATE_COLUMN],
                mode="markers",
                name="Được tăng lương" if impacted else "Không thay đổi",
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
        height=430,
        margin={"l": 12, "r": 12, "t": 55, "b": 12},
        hovermode="closest",
    )
    return fig


def make_department_chart(
    impact_by_department: pd.DataFrame, metric: str, prefix: str = ""
) -> go.Figure:
    chart_data = impact_by_department.sort_values(metric, ascending=True)
    fig = go.Figure(
        go.Bar(
            x=chart_data[metric],
            y=chart_data[DEPARTMENT_COLUMN],
            orientation="h",
            marker_color=COLORS["affected"],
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
        height=max(250, len(chart_data) * 29 + 65),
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
) -> go.Figure:
    chart_data = employees[[rate_column, "Impacted"]].copy()
    chart_data["Wage band"] = chart_data[rate_column].astype(int)

    fig = go.Figure()
    for impacted, label, color in (
        (True, "Employees receiving increase", COLORS["affected"]),
        (False, "Other employees", COLORS["unaffected"]),
    ):
        counts = (
            chart_data.loc[chart_data["Impacted"].eq(impacted)]
            .groupby("Wage band")
            .size()
            .reindex(wage_bands, fill_value=0)
        )
        fig.add_bar(
            x=wage_bands,
            y=counts,
            name="Được tăng lương" if impacted else "Nhóm còn lại",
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
        .stApp { background: #F5F3FA; color: #252741; }
        [data-testid="stHeader"] { background: transparent; }
        [data-testid="stMetric"] {
            background: #FFFFFF; padding: 18px 20px; border-radius: 16px;
            border: 1px solid #E6E2F0; border-top: 3px solid #6D4AFF;
            box-shadow: 0 6px 20px #3438530D;
        }
        [data-testid="stMetricLabel"] { color: #666981; }
        .hero {
            background: linear-gradient(115deg, #26294B, #5942A6);
            color: #FBFAFF; padding: 28px 32px; border-radius: 20px;
            margin-bottom: 20px; box-shadow: 0 12px 30px #34385322;
        }
        .hero p { color: #E1DCF5; margin-bottom: 0; }
        .assumption { color: #666981; font-size: 0.88rem; }
        </style>
        """,
        unsafe_allow_html=True,
    )

    employees = load_employee_data()
    with st.sidebar:
        st.header("Thiết lập kịch bản")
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

    left, right = st.columns(2)
    with left:
        st.plotly_chart(
            make_impact_share_chart(count_impacted, len(scenario)),
            use_container_width=True,
        )
        st.plotly_chart(
            make_scatter_chart(scenario, proposed_wage, required_service),
            use_container_width=True,
        )
    with right:
        st.subheader("Tác động theo phòng ban")
        impact_by_department = (
            scenario.groupby(DEPARTMENT_COLUMN, as_index=False)
            .agg(
                annual_increase=("Annual Increase", "sum"),
                employees_impacted=("Impacted", "sum"),
            )
            .sort_values("annual_increase", ascending=False)
        )
        cost_chart, headcount_chart = st.columns(2)
        with cost_chart:
            st.metric("Chi phí tăng lương/năm", f"${annual_cost:,.0f}")
            st.plotly_chart(
                make_department_chart(
                    impact_by_department,
                    "annual_increase",
                    "$",
                ),
                use_container_width=True,
            )
        with headcount_chart:
            st.metric("Nhân viên được tăng lương", f"{count_impacted:,}")
            st.plotly_chart(
                make_department_chart(
                    impact_by_department,
                    "employees_impacted",
                ),
                use_container_width=True,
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
            ),
            use_container_width=True,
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
            ),
            use_container_width=True,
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
            use_container_width=True,
        )


if __name__ == "__main__":
    main()
