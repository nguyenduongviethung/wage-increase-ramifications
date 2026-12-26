"""Apache ECharts option builders for the wage increase simulation dashboard."""

from math import exp, pi
from typing import Any, Optional

import pandas as pd

from src.config import (
    ALL_DEPARTMENTS_LABEL,
    COLORS,
    DEPARTMENT_COLUMN,
    IMPACTED_COLUMN,
    PROJECTED_RATE_COLUMN,
    RATE_COLUMN,
    SERVICE_COLUMN,
)

ANIMATION_UPDATE_MS = 320


def make_impact_share_chart(
    employees: pd.DataFrame, selected_department: Optional[str]
) -> dict[str, Any]:
    """Build horizontal stacked percentage bar chart of impacted employees."""
    populations: list[tuple[str, pd.DataFrame, str, str]] = [
        (
            ALL_DEPARTMENTS_LABEL,
            employees,
            COLORS["affected_light"] if selected_department else COLORS["affected"],
            COLORS["unaffected_light"] if selected_department else COLORS["unaffected"],
        )
    ]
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
            )
        )

    row_labels: list[str] = []
    affected_items: list[dict[str, Any]] = []
    unaffected_items: list[dict[str, Any]] = []

    for row_label, population, affected_color, unaffected_color in populations:
        row_labels.append(row_label)
        total = len(population)
        impacted_count = int(population[IMPACTED_COLUMN].sum())
        unaffected_count = total - impacted_count
        affected_share = round(impacted_count / total * 100, 1) if total else 0.0
        unaffected_share = round(100.0 - affected_share, 1) if total else 0.0

        affected_items.append(
            {
                "value": affected_share,
                "itemStyle": {"color": affected_color, "borderRadius": 0},
                "label": {
                    "show": affected_share >= 14,
                    "position": "inside",
                    "formatter": f"{impacted_count:,} ({affected_share:.1f}%)",
                    "color": "#FFFFFF"
                    if affected_color in (COLORS["affected"], COLORS["affected_dark"])
                    else "#0F172A",
                    "fontSize": 12,
                },
            }
        )
        unaffected_items.append(
            {
                "value": unaffected_share,
                "itemStyle": {"color": unaffected_color, "borderRadius": 0},
                "label": {
                    "show": unaffected_share >= 14,
                    "position": "inside",
                    "formatter": f"{unaffected_count:,} ({unaffected_share:.1f}%)",
                    "color": "#FFFFFF"
                    if unaffected_color == COLORS["unaffected_dark"]
                    else "#334155",
                    "fontSize": 12,
                },
            }
        )

    return {
        "animationDuration": ANIMATION_UPDATE_MS,
        "animationDurationUpdate": ANIMATION_UPDATE_MS,
        "tooltip": {
            "trigger": "item",
            "formatter": "{a}<br/>{b}: {c}%",
        },
        "grid": {
            "left": 125 if selected_department else 12,
            "right": 16,
            "top": 8,
            "bottom": 26,
            "containLabel": False,
        },
        "xAxis": {
            "type": "value",
            "min": 0,
            "max": 100,
            "axisLabel": {"formatter": "{value}%"},
        },
        "yAxis": {
            "type": "category",
            "data": row_labels,
            "show": bool(selected_department),
            "axisLine": {"show": False},
            "axisTick": {"show": False},
        },
        "series": [
            {
                "name": "Được tăng lương",
                "type": "bar",
                "stack": "share",
                "barMaxWidth": 34,
                "data": affected_items,
            },
            {
                "name": "Không thay đổi",
                "type": "bar",
                "stack": "share",
                "barMaxWidth": 34,
                "data": unaffected_items,
            },
        ],
    }


def make_scatter_chart(
    employees: pd.DataFrame,
    proposed_wage: float,
    required_service_years: int,
    selected_department: Optional[str],
) -> dict[str, Any]:
    """Build scatter plot of hourly rate vs. years of service."""
    scatter_df = pd.DataFrame(
        {
            "Thâm niên (năm)": employees[SERVICE_COLUMN].round(1),
            "Lương hiện tại ($/giờ)": employees[RATE_COLUMN].round(2),
            "Phòng ban": employees[DEPARTMENT_COLUMN],
            "Lương dự kiến ($/giờ)": employees[PROJECTED_RATE_COLUMN].round(2),
        }
    )

    if selected_department:
        selected = employees[DEPARTMENT_COLUMN].eq(selected_department)
        group_defs = (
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
        group_defs = (
            (~employees[IMPACTED_COLUMN], "Không thay đổi", COLORS["unaffected"]),
            (employees[IMPACTED_COLUMN], "Được tăng lương", COLORS["affected"]),
        )

    group_ids = pd.Series(0, index=employees.index, dtype="int64")
    for idx, (mask, _, _) in enumerate(group_defs):
        group_ids = group_ids.where(~mask, idx)
    scatter_df["Nhóm"] = group_ids

    return {
        "animationDuration": ANIMATION_UPDATE_MS,
        "animationDurationUpdate": ANIMATION_UPDATE_MS,
        "title": {
            "text": "Tác động theo mức lương và thâm niên",
            "left": 0,
            "textStyle": {"fontSize": 15, "fontWeight": 600},
        },
        "visualMap": {
            "type": "piecewise",
            "seriesIndex": 0,
            "dimension": 4,
            "orient": "horizontal",
            "top": 28,
            "left": 0,
            "itemGap": 14,
            "pieces": [
                {"value": idx, "label": label, "color": color}
                for idx, (_, label, color) in enumerate(group_defs)
            ],
        },
        "tooltip": {"trigger": "item"},
        "grid": {
            "left": 56,
            "right": 20,
            "top": 72,
            "bottom": 44,
        },
        "dataset": {"source": scatter_df},
        "xAxis": {
            "type": "value",
            "name": "Thâm niên (năm)",
            "nameLocation": "middle",
            "nameGap": 28,
            "scale": False,
        },
        "yAxis": {
            "type": "value",
            "name": "Lương hiện tại / giờ",
            "axisLabel": {"formatter": "${value}"},
            "scale": False,
        },
        "series": [
            {
                "type": "scatter",
                "name": "Nhân viên",
                "datasetIndex": 0,
                "encode": {
                    "x": "Thâm niên (năm)",
                    "y": "Lương hiện tại ($/giờ)",
                    "tooltip": [
                        "Thâm niên (năm)",
                        "Lương hiện tại ($/giờ)",
                        "Phòng ban",
                        "Lương dự kiến ($/giờ)",
                    ],
                },
                "symbolSize": 7,
                "itemStyle": {"opacity": 0.72},
                "animation": False,
            },
            {
                "type": "scatter",
                "name": "Ngưỡng đề xuất",
                "data": [],
                "silent": True,
                "animation": True,
                "animationDurationUpdate": ANIMATION_UPDATE_MS,
                "markLine": {
                    "silent": True,
                    "symbol": ["none", "none"],
                    "lineStyle": {
                        "color": COLORS["accent"],
                        "type": "dashed",
                        "width": 2,
                    },
                    "data": [
                        {
                            "yAxis": proposed_wage,
                            "label": {
                                "formatter": f"Mức sàn đề xuất: ${proposed_wage:.2f}",
                                "position": "insideStartTop",
                            },
                        },
                        {
                            "xAxis": required_service_years,
                            "label": {
                                "formatter": f"{required_service_years} năm",
                                "position": "insideStartBottom",
                            },
                        },
                    ],
                },
            },
        ],
    }


def make_department_chart(
    impact_by_department: pd.DataFrame,
    metric: str,
    selected_department: Optional[str],
    prefix: str = "",
) -> dict[str, Any]:
    """Build horizontal bar chart comparing department impact for a metric."""
    chart_data = impact_by_department.sort_values(metric, ascending=True)
    departments = chart_data[DEPARTMENT_COLUMN].tolist()
    values = chart_data[metric].tolist()

    bar_items: list[dict[str, Any]] = []
    for department, value in zip(departments, values):
        color = (
            COLORS["affected_dark"]
            if selected_department and department == selected_department
            else COLORS["affected_light"]
            if selected_department
            else COLORS["affected"]
        )
        bar_items.append(
            {
                "value": round(float(value), 2) if prefix == "$" else int(value),
                "itemStyle": {"color": color},
            }
        )

    value_format = "$%,.0f" if prefix == "$" else "%,d"
    series_name = "Tăng chi phí năm" if prefix == "$" else "Nhân viên"

    return {
        "animationDuration": ANIMATION_UPDATE_MS,
        "animationDurationUpdate": ANIMATION_UPDATE_MS,
        "tooltip": {
            "trigger": "axis",
            "axisPointer": {"type": "shadow"},
            "valueFormatter": value_format,
        },
        "grid": {
            "left": 8,
            "right": 72,
            "top": 18,
            "bottom": 8,
            "containLabel": True,
        },
        "xAxis": {"type": "value", "show": False},
        "yAxis": {
            "type": "category",
            "data": departments,
            "axisLine": {"show": False},
            "axisTick": {"show": False},
        },
        "series": [
            {
                "name": series_name,
                "type": "bar",
                "data": bar_items,
                "label": {
                    "show": True,
                    "position": "right",
                    "formatter": value_format,
                },
            }
        ],
    }


def make_distribution_chart(
    employees: pd.DataFrame,
    rate_column: str,
    title: str,
    wage_bands: list[int],
    y_axis_max: int,
    y_axis_step: int,
    selected_department: Optional[str],
) -> dict[str, Any]:
    """Build stacked histogram with a normal reference curve for wage bands."""
    chart_data = employees[
        [rate_column, IMPACTED_COLUMN, DEPARTMENT_COLUMN]
    ].copy()
    chart_data["Wage band"] = chart_data[rate_column].astype(int)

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

    dist_columns: dict[str, Any] = {
        "Khoảng lương": [f"${band}" for band in wage_bands]
    }
    series: list[dict[str, Any]] = []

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
        dist_columns[label] = counts.astype(int).tolist()
        series.append(
            {
                "type": "bar",
                "name": label,
                "stack": "total",
                "encode": {"x": "Khoảng lương", "y": label},
                "itemStyle": {"color": color, "borderRadius": 0},
            }
        )

    rates = chart_data[rate_column]
    mean_rate = float(rates.mean())
    standard_deviation = float(rates.std(ddof=0))
    if standard_deviation > 0:
        centers = [band + 0.5 for band in wage_bands]
        curve = [
            round(
                len(rates)
                * (1 / (standard_deviation * (2 * pi) ** 0.5))
                * exp(-0.5 * ((center - mean_rate) / standard_deviation) ** 2),
                2,
            )
            for center in centers
        ]
        curve_col = "Đường phân phối tham chiếu"
        dist_columns[curve_col] = curve
        series.append(
            {
                "type": "line",
                "name": curve_col,
                "encode": {"x": "Khoảng lương", "y": curve_col},
                "smooth": True,
                "showSymbol": False,
                "lineStyle": {"color": COLORS["line"], "width": 2},
                "itemStyle": {"color": COLORS["line"]},
                "tooltip": {"show": False},
            }
        )

    dist_df = pd.DataFrame(dist_columns)

    return {
        "animationDuration": ANIMATION_UPDATE_MS,
        "animationDurationUpdate": ANIMATION_UPDATE_MS,
        "title": {
            "text": title,
            "left": 0,
            "textStyle": {"fontSize": 15, "fontWeight": 600},
        },
        "legend": {
            "top": 28,
            "left": 0,
            "type": "scroll",
        },
        "tooltip": {
            "trigger": "axis",
            "axisPointer": {"type": "shadow"},
            "valueFormatter": "%,d nhân viên",
        },
        "grid": {
            "left": 48,
            "right": 16,
            "top": 72,
            "bottom": 44,
        },
        "dataset": {"source": dist_df},
        "xAxis": {
            "type": "category",
            "name": "Khoảng lương theo giờ",
            "nameLocation": "middle",
            "nameGap": 28,
        },
        "yAxis": {
            "type": "value",
            "name": "Số nhân viên",
            "min": 0,
            "max": y_axis_max,
            "interval": y_axis_step,
        },
        "series": series,
    }
