"""Apache ECharts option builders for the wage increase simulation dashboard."""

from math import ceil, exp, pi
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
LEFT_COLUMN_GRID_LEFT = 56
LEFT_COLUMN_GRID_RIGHT = 24
TEXT_PRIMARY = "#243247"
TEXT_MUTED = "#475569"
MARKLINE_LABEL_BG = "rgba(243, 247, 252, 0.92)"
MARKLINE_LABEL_COLOR = "#B45309"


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
            "left": LEFT_COLUMN_GRID_LEFT,
            "right": LEFT_COLUMN_GRID_RIGHT,
            "top": 8,
            "bottom": 26,
            "containLabel": False,
            "outerBoundsMode": "none",
        },
        "xAxis": {
            "type": "value",
            "min": 0,
            "max": 100,
            "axisLabel": {"formatter": "{value}%", "color": TEXT_MUTED},
        },
        "yAxis": {
            "type": "category",
            "data": row_labels,
            "show": False,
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

    group_labels = pd.Series("", index=employees.index, dtype="object")
    for mask, label, _ in group_defs:
        group_labels = group_labels.where(~mask, label)
    scatter_df["Nhóm"] = group_labels

    datasets: list[dict[str, Any]] = [{"source": scatter_df}]
    series: list[dict[str, Any]] = []

    for idx, (_, label, color) in enumerate(group_defs, start=1):
        datasets.append(
            {
                "transform": {
                    "type": "filter",
                    "config": {"dimension": "Nhóm", "=": label},
                }
            }
        )
        series.append(
            {
                "type": "scatter",
                "name": label,
                "datasetIndex": idx,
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
                "itemStyle": {"color": color, "opacity": 0.72},
                "animation": False,
            }
        )

    series.append(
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
                            "position": "insideEndTop",
                            "color": MARKLINE_LABEL_COLOR,
                            "backgroundColor": MARKLINE_LABEL_BG,
                            "padding": [2, 6],
                            "borderRadius": 4,
                            "fontSize": 11,
                        },
                    },
                    {
                        "xAxis": required_service_years,
                        "label": {
                            "formatter": f"{required_service_years} năm",
                            "position": "insideEndBottom",
                            "color": MARKLINE_LABEL_COLOR,
                            "backgroundColor": MARKLINE_LABEL_BG,
                            "padding": [2, 6],
                            "borderRadius": 4,
                            "fontSize": 11,
                        },
                    },
                ],
            },
        }
    )

    legend_style: dict[str, Any] = {
        "itemWidth": 12,
        "itemHeight": 10,
        "textStyle": {"fontSize": 11, "color": TEXT_MUTED},
    }
    if selected_department:
        legend: list[dict[str, Any]] | dict[str, Any] = [
            {
                **legend_style,
                "left": 0,
                "top": 28,
                "data": [f"Được tăng · {selected_department}"],
            },
            {
                **legend_style,
                "left": "50%",
                "top": 28,
                "data": [f"Không tăng · {selected_department}"],
            },
            {
                **legend_style,
                "left": 0,
                "top": 50,
                "data": ["Được tăng · Phòng ban khác"],
            },
            {
                **legend_style,
                "left": "50%",
                "top": 50,
                "data": ["Không tăng · Phòng ban khác"],
            },
        ]
    else:
        legend = [
            {**legend_style, "left": 0, "top": 28, "data": ["Được tăng lương"]},
            {
                **legend_style,
                "left": "50%",
                "top": 28,
                "data": ["Không thay đổi"],
            },
        ]

    x_axis_max = max(5, ceil(float(employees[SERVICE_COLUMN].max()) / 5) * 5)
    y_axis_max = max(
        5,
        ceil(max(float(employees[RATE_COLUMN].max()), proposed_wage) / 5) * 5,
    )

    return {
        "animationDuration": ANIMATION_UPDATE_MS,
        "animationDurationUpdate": ANIMATION_UPDATE_MS,
        "title": {
            "text": "Tác động theo mức lương và thâm niên",
            "left": 0,
            "top": 0,
            "textStyle": {
                "fontSize": 15,
                "fontWeight": 600,
                "color": TEXT_PRIMARY,
            },
        },
        "legend": legend,
        "tooltip": {"trigger": "item"},
        "grid": {
            "left": LEFT_COLUMN_GRID_LEFT,
            "right": LEFT_COLUMN_GRID_RIGHT,
            "top": 104 if selected_department else 82,
            "bottom": 44,
            "containLabel": False,
            "outerBoundsMode": "none",
        },
        "dataset": datasets,
        "xAxis": {
            "type": "value",
            "name": "Thâm niên (năm)",
            "nameLocation": "middle",
            "nameGap": 28,
            "nameTextStyle": {"color": TEXT_MUTED, "fontSize": 12},
            "axisLabel": {"color": TEXT_MUTED},
            "min": 0,
            "max": x_axis_max,
        },
        "yAxis": {
            "type": "value",
            "name": "Lương hiện tại / giờ",
            "nameGap": 14,
            "nameTextStyle": {
                "align": "left",
                "color": TEXT_MUTED,
                "fontSize": 12,
            },
            "axisLabel": {"formatter": "${value}", "color": TEXT_MUTED},
            "min": 0,
            "max": y_axis_max,
        },
        "series": series,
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
            "right": 62 if prefix == "$" else 36,
            "top": 14,
            "bottom": 8,
            "containLabel": True,
        },
        "xAxis": {"type": "value", "show": False},
        "yAxis": {
            "type": "category",
            "data": departments,
            "axisLine": {"show": False},
            "axisTick": {"show": False},
            "axisLabel": {"fontSize": 11, "color": TEXT_MUTED},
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
                    "fontSize": 11,
                    "color": TEXT_PRIMARY,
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

    dist_legend_style: dict[str, Any] = {
        "itemWidth": 12,
        "itemHeight": 10,
        "textStyle": {"fontSize": 11, "color": TEXT_MUTED},
    }
    if selected_department:
        dist_legend: list[dict[str, Any]] | dict[str, Any] = [
            {
                **dist_legend_style,
                "left": 0,
                "top": 26,
                "data": [f"Được tăng · {selected_department}"],
            },
            {
                **dist_legend_style,
                "left": "50%",
                "top": 26,
                "data": [f"Không tăng · {selected_department}"],
            },
            {
                **dist_legend_style,
                "left": 0,
                "top": 46,
                "data": ["Được tăng · Phòng ban khác"],
            },
            {
                **dist_legend_style,
                "left": "50%",
                "top": 46,
                "data": ["Không tăng · Phòng ban khác"],
            },
            {
                **dist_legend_style,
                "left": 0,
                "top": 66,
                "data": ["Đường phân phối tham chiếu"],
            },
        ]
    else:
        dist_legend = {
            **dist_legend_style,
            "left": 0,
            "top": 26,
            "itemGap": 14,
        }

    return {
        "animationDuration": ANIMATION_UPDATE_MS,
        "animationDurationUpdate": ANIMATION_UPDATE_MS,
        "title": {
            "text": title,
            "left": 0,
            "top": 0,
            "textStyle": {
                "fontSize": 15,
                "fontWeight": 600,
                "color": TEXT_PRIMARY,
            },
        },
        "legend": dist_legend,
        "tooltip": {
            "trigger": "axis",
            "axisPointer": {"type": "shadow"},
            "valueFormatter": "%,d nhân viên",
        },
        "grid": {
            "left": LEFT_COLUMN_GRID_LEFT,
            "right": LEFT_COLUMN_GRID_RIGHT,
            "top": 118 if selected_department else 82,
            "bottom": 44,
            "containLabel": False,
            "outerBoundsMode": "none",
        },
        "dataset": {"source": dist_df},
        "xAxis": {
            "type": "category",
            "name": "Khoảng lương theo giờ",
            "nameLocation": "middle",
            "nameGap": 28,
            "nameTextStyle": {"color": TEXT_MUTED, "fontSize": 12},
            "axisLabel": {"color": TEXT_MUTED},
        },
        "yAxis": {
            "type": "value",
            "name": "Số nhân viên",
            "nameGap": 14,
            "nameTextStyle": {
                "align": "left",
                "color": TEXT_MUTED,
                "fontSize": 12,
            },
            "axisLabel": {"color": TEXT_MUTED},
            "min": 0,
            "max": y_axis_max,
            "interval": y_axis_step,
        },
        "series": series,
    }
