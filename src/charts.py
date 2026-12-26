"""Plotly chart builders for the wage increase simulation dashboard."""

from math import exp, pi
from typing import Optional

import pandas as pd
import plotly.graph_objects as go

from src.config import (
    ALL_DEPARTMENTS_LABEL,
    COLORS,
    DEPARTMENT_COLUMN,
    IMPACTED_COLUMN,
    PROJECTED_RATE_COLUMN,
    RATE_COLUMN,
    SERVICE_COLUMN,
)


def make_impact_share_chart(
    employees: pd.DataFrame, selected_department: Optional[str]
) -> go.Figure:
    """Build horizontal stacked percentage bar chart of impacted employees."""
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
                ALL_DEPARTMENTS_LABEL,
                employees,
                COLORS["affected_light"],
                COLORS["unaffected_light"],
                "công ty",
            )
        )
    else:
        populations.append(
            (
                ALL_DEPARTMENTS_LABEL,
                employees,
                COLORS["affected"],
                COLORS["unaffected"],
                "",
            )
        )

    for row_label, population, affected_color, unaffected_color, scope in populations:
        total = len(population)
        impacted_count = int(population[IMPACTED_COLUMN].sum())
        for count, label, color in (
            (impacted_count, "Được tăng lương", affected_color),
            (total - impacted_count, "Không thay đổi", unaffected_color),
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
        [ALL_DEPARTMENTS_LABEL, selected_department]
        if selected_department
        else [ALL_DEPARTMENTS_LABEL]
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


def make_scatter_chart(
    employees: pd.DataFrame,
    proposed_wage: float,
    required_service_years: int,
    selected_department: Optional[str],
) -> go.Figure:
    """Build scatter plot of hourly rate vs. years of service."""
    fig = go.Figure()
    if selected_department:
        selected = employees[DEPARTMENT_COLUMN].eq(selected_department)
        groups = (
            (
                ~employees[IMPACTED_COLUMN] & ~selected,
                "Không tăng · Phòng ban khác",
                COLORS["unaffected_light"],
            ),
            (
                employees[IMPACTED_COLUMN] & ~selected,
                "Được tăng · Phòng ban khác",
                COLORS["affected_light"],
            ),
            (
                ~employees[IMPACTED_COLUMN] & selected,
                f"Không tăng · {selected_department}",
                COLORS["unaffected_dark"],
            ),
            (
                employees[IMPACTED_COLUMN] & selected,
                f"Được tăng · {selected_department}",
                COLORS["affected_dark"],
            ),
        )
    else:
        groups = (
            (~employees[IMPACTED_COLUMN], "Không thay đổi", COLORS["unaffected"]),
            (employees[IMPACTED_COLUMN], "Được tăng lương", COLORS["affected"]),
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
                customdata=group[[DEPARTMENT_COLUMN, PROJECTED_RATE_COLUMN]],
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
        height=420,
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
    """Build horizontal bar chart comparing department impact for a metric."""
    chart_data = impact_by_department.sort_values(metric, ascending=True)
    colors: list[str] | str = (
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
                + (
                    "Tăng chi phí năm: $%{x:,.0f}"
                    if prefix == "$"
                    else "Nhân viên: %{x:,.0f}"
                )
                + "<extra></extra>"
            ),
        )
    )
    fig.update_layout(
        xaxis={"visible": False},
        yaxis_title=None,
        showlegend=False,
        height=498,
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
    """Build stacked histogram with a normal reference curve for wage bands."""
    chart_data = employees[
        [rate_column, IMPACTED_COLUMN, DEPARTMENT_COLUMN]
    ].copy()
    chart_data["Wage band"] = chart_data[rate_column].astype(int)

    fig = go.Figure()
    if selected_department:
        groups: tuple[tuple[bool, Optional[bool], str, str], ...] = (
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
            (
                False,
                False,
                "Không tăng · Phòng ban khác",
                COLORS["unaffected_light"],
            ),
        )
    else:
        groups = (
            (True, None, "Được tăng lương", COLORS["affected"]),
            (False, None, "Nhóm còn lại", COLORS["unaffected"]),
        )

    for impacted, in_selected_department, label, color in groups:
        mask = chart_data[IMPACTED_COLUMN].eq(impacted)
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
            * (1 / (standard_deviation * (2 * pi) ** 0.5))
            * exp(-0.5 * ((center - mean_rate) / standard_deviation) ** 2)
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
