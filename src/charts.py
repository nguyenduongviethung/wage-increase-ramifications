"""Apache ECharts option builders for the wage increase simulation dashboard."""

from html import escape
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
    SCENARIO_PALETTE,
    SERVICE_COLUMN,
)
from src.simulation import SavedScenario

ANIMATION_UPDATE_MS = 320
LEFT_COLUMN_GRID_LEFT = 54
LEFT_COLUMN_GRID_RIGHT = 20
FONT_FAMILY = "Inter, -apple-system, BlinkMacSystemFont, sans-serif"
TEXT_PRIMARY = "#0F172A"
TEXT_SECONDARY = "#334155"
TEXT_MUTED = "#64748B"
GRID_LINE = "#EEF2F7"
AXIS_LINE = "#E2E8F0"
MARKLINE_LABEL_BG = "#FFF7ED"
MARKLINE_LABEL_BORDER = "#FDBA74"
MARKLINE_LABEL_COLOR = "#C2410C"

TOOLTIP_CHROME: dict[str, Any] = {
    "backgroundColor": "rgba(255, 255, 255, 0.97)",
    "borderColor": "#E2E8F0",
    "borderWidth": 1,
    "padding": [10, 14],
    "textStyle": {
        "color": TEXT_PRIMARY,
        "fontSize": 12,
        "fontFamily": FONT_FAMILY,
    },
    "extraCssText": (
        "border-radius: 10px; "
        "box-shadow: 0 10px 28px -8px rgba(15, 23, 42, 0.16);"
    ),
}


def make_data_zoom_toolbox(
    x_axis_index: str | list[int] = "none",
    y_axis_index: str | list[int] = "none",
) -> dict[str, Any]:
    """Build the ECharts toolbox controls for zooming and restoring plots."""
    return {
        "feature": {
            "dataZoom": {
                "xAxisIndex": x_axis_index,
                "yAxisIndex": y_axis_index,
                "brushStyle": {
                    "color": "rgba(37, 99, 235, 0.28)",
                    "borderColor": "#1D4ED8",
                    "borderWidth": 2,
                },
            },
            "restore": {"title": "Đặt lại zoom"},
        },
        "right": 0,
        "top": 0,
    }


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

        affected_radius = (
            [6, 6, 6, 6] if unaffected_share <= 0 else [6, 0, 0, 6]
        )
        unaffected_radius = (
            [6, 6, 6, 6] if affected_share <= 0 else [0, 6, 6, 0]
        )

        affected_items.append(
            {
                "value": affected_share,
                "itemStyle": {
                    "color": affected_color,
                    "borderRadius": affected_radius,
                },
                "tooltip": {
                    "formatter": (
                        f"<b>{row_label}</b><br/>"
                        f"Được tăng lương: <b>{impacted_count:,}</b> ({affected_share:.1f}%)"
                    )
                },
                "label": {
                    "show": affected_share >= 14,
                    "position": "inside",
                    "formatter": f"{impacted_count:,} ({affected_share:.1f}%)",
                    "color": "#FFFFFF"
                    if affected_color in (COLORS["affected"], COLORS["affected_dark"])
                    else TEXT_PRIMARY,
                    "fontSize": 11.5,
                    "fontWeight": 600,
                    "fontFamily": FONT_FAMILY,
                },
            }
        )
        unaffected_items.append(
            {
                "value": unaffected_share,
                "itemStyle": {
                    "color": unaffected_color,
                    "borderRadius": unaffected_radius,
                },
                "tooltip": {
                    "formatter": (
                        f"<b>{row_label}</b><br/>"
                        f"Không thay đổi: <b>{unaffected_count:,}</b> ({unaffected_share:.1f}%)"
                    )
                },
                "label": {
                    "show": unaffected_share >= 14,
                    "position": "inside",
                    "formatter": f"{unaffected_count:,} ({unaffected_share:.1f}%)",
                    "color": "#FFFFFF"
                    if unaffected_color == COLORS["unaffected_dark"]
                    else TEXT_SECONDARY,
                    "fontSize": 11.5,
                    "fontWeight": 500,
                    "fontFamily": FONT_FAMILY,
                },
            }
        )

    return {
        "textStyle": {"fontFamily": FONT_FAMILY},
        "animationDuration": ANIMATION_UPDATE_MS,
        "animationDurationUpdate": ANIMATION_UPDATE_MS,
        "tooltip": {
            **TOOLTIP_CHROME,
            "trigger": "item",
        },
        "grid": {
            "left": LEFT_COLUMN_GRID_LEFT,
            "right": LEFT_COLUMN_GRID_RIGHT,
            "top": 6,
            "bottom": 24,
            "containLabel": False,
            "outerBoundsMode": "none",
        },
        "xAxis": {
            "type": "value",
            "min": 0,
            "max": 100,
            "interval": 25,
            "axisLine": {"show": False},
            "axisTick": {"show": False},
            "splitLine": {"show": False},
            "axisLabel": {
                "formatter": "{value}%",
                "color": TEXT_MUTED,
                "fontSize": 11,
            },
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
                "barMaxWidth": 32,
                "data": affected_items,
            },
            {
                "name": "Không thay đổi",
                "type": "bar",
                "stack": "share",
                "barMaxWidth": 32,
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
                0.55,
            ),
            (
                employees[IMPACTED_COLUMN] & ~selected,
                "Được tăng · Phòng ban khác",
                COLORS["affected_light"],
                0.62,
            ),
            (
                ~employees[IMPACTED_COLUMN] & selected,
                f"Không tăng · {selected_department}",
                COLORS["unaffected_dark"],
                0.85,
            ),
            (
                employees[IMPACTED_COLUMN] & selected,
                f"Được tăng · {selected_department}",
                COLORS["affected_dark"],
                0.9,
            ),
        )
    else:
        group_defs = (
            (
                ~employees[IMPACTED_COLUMN],
                "Không thay đổi",
                COLORS["unaffected"],
                0.72,
            ),
            (
                employees[IMPACTED_COLUMN],
                "Được tăng lương",
                COLORS["affected"],
                0.8,
            ),
        )

    group_labels = pd.Series("", index=employees.index, dtype="object")
    for mask, label, _, _ in group_defs:
        group_labels = group_labels.where(~mask, label)
    scatter_df["Nhóm"] = group_labels

    x_axis_max = max(5, ceil(float(employees[SERVICE_COLUMN].max()) / 5) * 5)
    y_axis_max = max(
        5,
        ceil(max(float(employees[RATE_COLUMN].max()), proposed_wage) / 5) * 5,
    )

    datasets: list[dict[str, Any]] = [{"source": scatter_df}]
    series: list[dict[str, Any]] = []

    for idx, (_, label, color, opacity) in enumerate(group_defs, start=1):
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
                        "Phòng ban",
                        "Thâm niên (năm)",
                        "Lương hiện tại ($/giờ)",
                        "Lương dự kiến ($/giờ)",
                    ],
                },
                "symbolSize": 7.5,
                "itemStyle": {
                    "color": color,
                    "opacity": opacity,
                    "borderColor": "rgba(255, 255, 255, 0.7)",
                    "borderWidth": 0.6,
                },
                "emphasis": {
                    "scale": 1.45,
                    "itemStyle": {
                        "opacity": 1,
                        "borderColor": TEXT_PRIMARY,
                        "borderWidth": 1.2,
                    },
                },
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
            "markArea": {
                "silent": True,
                "itemStyle": {
                    "color": COLORS["zone_fill"],
                },
                "data": [
                    [
                        {"xAxis": required_service_years, "yAxis": 0},
                        {"xAxis": x_axis_max, "yAxis": proposed_wage},
                    ]
                ],
            },
            "markLine": {
                "silent": True,
                "symbol": ["none", "none"],
                "lineStyle": {
                    "color": COLORS["accent"],
                    "type": "dashed",
                    "width": 1.75,
                },
                "data": [
                    {
                        "yAxis": proposed_wage,
                        "label": {
                            "formatter": f"Sàn đề xuất: ${proposed_wage:.2f}",
                            "position": "insideEndTop",
                            "color": MARKLINE_LABEL_COLOR,
                            "backgroundColor": MARKLINE_LABEL_BG,
                            "borderColor": MARKLINE_LABEL_BORDER,
                            "borderWidth": 1,
                            "padding": [3, 8],
                            "borderRadius": 999,
                            "fontSize": 11,
                            "fontWeight": 600,
                            "fontFamily": FONT_FAMILY,
                        },
                    },
                    {
                        "xAxis": required_service_years,
                        "label": {
                            "formatter": f"≥ {required_service_years} năm",
                            "position": "insideEndBottom",
                            "color": MARKLINE_LABEL_COLOR,
                            "backgroundColor": MARKLINE_LABEL_BG,
                            "borderColor": MARKLINE_LABEL_BORDER,
                            "borderWidth": 1,
                            "padding": [3, 8],
                            "borderRadius": 999,
                            "fontSize": 11,
                            "fontWeight": 600,
                            "fontFamily": FONT_FAMILY,
                        },
                    },
                ],
            },
        }
    )

    legend_style: dict[str, Any] = {
        "icon": "circle",
        "itemWidth": 9,
        "itemHeight": 9,
        "textStyle": {
            "fontSize": 11,
            "color": TEXT_MUTED,
            "fontFamily": FONT_FAMILY,
        },
    }
    if selected_department:
        legend: list[dict[str, Any]] | dict[str, Any] = [
            {
                **legend_style,
                "left": 0,
                "top": 26,
                "data": [f"Được tăng · {selected_department}"],
            },
            {
                **legend_style,
                "left": "50%",
                "top": 26,
                "data": [f"Không tăng · {selected_department}"],
            },
            {
                **legend_style,
                "left": 0,
                "top": 46,
                "data": ["Được tăng · Phòng ban khác"],
            },
            {
                **legend_style,
                "left": "50%",
                "top": 46,
                "data": ["Không tăng · Phòng ban khác"],
            },
        ]
    else:
        legend = [
            {**legend_style, "left": 0, "top": 26, "data": ["Được tăng lương"]},
            {
                **legend_style,
                "left": "50%",
                "top": 26,
                "data": ["Không thay đổi"],
            },
        ]

    return {
        "textStyle": {"fontFamily": FONT_FAMILY},
        "animationDuration": ANIMATION_UPDATE_MS,
        "animationDurationUpdate": ANIMATION_UPDATE_MS,
        "toolbox": make_data_zoom_toolbox(
            x_axis_index=[0],
            y_axis_index=[0],
        ),
        "title": {
            "text": "Tác động theo mức lương và thâm niên",
            "left": 0,
            "top": 0,
            "textStyle": {
                "fontSize": 13.5,
                "fontWeight": 600,
                "color": TEXT_PRIMARY,
                "fontFamily": FONT_FAMILY,
            },
        },
        "legend": legend,
        "tooltip": {
            **TOOLTIP_CHROME,
            "trigger": "item",
        },
        "grid": {
            "left": LEFT_COLUMN_GRID_LEFT,
            "right": LEFT_COLUMN_GRID_RIGHT,
            "top": 98 if selected_department else 78,
            "bottom": 42,
            "containLabel": False,
            "outerBoundsMode": "none",
        },
        "dataset": datasets,
        "xAxis": {
            "type": "value",
            "name": "Thâm niên (năm)",
            "nameLocation": "middle",
            "nameGap": 26,
            "nameTextStyle": {"color": TEXT_MUTED, "fontSize": 11.5},
            "axisLine": {"lineStyle": {"color": AXIS_LINE}},
            "axisTick": {"show": False},
            "splitLine": {"lineStyle": {"color": GRID_LINE, "type": "dashed"}},
            "axisLabel": {"color": TEXT_MUTED, "fontSize": 11},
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
                "fontSize": 11.5,
            },
            "axisLine": {"show": False},
            "axisTick": {"show": False},
            "splitLine": {"lineStyle": {"color": GRID_LINE, "type": "dashed"}},
            "axisLabel": {
                "formatter": "${value}",
                "color": TEXT_MUTED,
                "fontSize": 11,
            },
            "min": 0,
            "max": y_axis_max,
        },
        "series": series,
    }


def make_department_dual_chart(
    impact_by_department: pd.DataFrame,
    selected_department: Optional[str],
) -> dict[str, Any]:
    """Build a unified dual horizontal bar chart with shared department labels."""
    chart_data = impact_by_department.sort_values(
        ["annual_increase", "employees_impacted"],
        ascending=[False, False],
    )
    departments = chart_data[DEPARTMENT_COLUMN].tolist()
    costs = chart_data["annual_increase"].tolist()
    counts = chart_data["employees_impacted"].tolist()
    totals = chart_data["total_employees"].tolist()
    shares = chart_data["impacted_share"].tolist()

    y_axis_labels: list[dict[str, Any]] = []
    cost_items: list[dict[str, Any]] = []
    count_items: list[dict[str, Any]] = []

    for department, cost, count, total, share in zip(
        departments, costs, counts, totals, shares
    ):
        is_selected = bool(selected_department and department == selected_department)
        bar_color = (
            COLORS["affected_dark"]
            if is_selected
            else COLORS["affected_light"]
            if selected_department
            else COLORS["affected"]
        )
        value_color = (
            COLORS["affected_dark"]
            if is_selected
            else TEXT_MUTED
            if selected_department
            else TEXT_PRIMARY
        )
        y_axis_labels.append(
            {
                "value": department,
                "textStyle": {
                    "color": COLORS["affected_dark"]
                    if is_selected
                    else TEXT_MUTED
                    if selected_department
                    else TEXT_SECONDARY,
                    "fontWeight": 700 if is_selected else 500,
                },
            }
        )
        row_tooltip = (
            f"<b>{department}</b><br/>"
            f"Chi phí tăng / năm: <b>${cost:,.0f}</b><br/>"
            f"Nhân viên được tăng: <b>{int(count):,} / {int(total):,}</b> ({share:.1f}%)"
        )
        cost_items.append(
            {
                "value": round(float(cost), 2),
                "itemStyle": {
                    "color": bar_color,
                    "borderRadius": [0, 4, 4, 0],
                },
                "label": {
                    "fontWeight": 700 if is_selected else 500,
                    "color": value_color,
                },
                "tooltip": {"formatter": row_tooltip},
            }
        )
        count_items.append(
            {
                "value": int(count),
                "itemStyle": {
                    "color": bar_color,
                    "borderRadius": [0, 4, 4, 0],
                },
                "label": {
                    "fontWeight": 700 if is_selected else 500,
                    "color": value_color,
                },
                "tooltip": {"formatter": row_tooltip},
            }
        )

    max_cost = max((round(float(v), 2) for v in costs), default=0.0)
    max_count = max((int(v) for v in counts), default=0)
    cost_axis_max = max_cost * 1.15 if max_cost > 0 else 1

    return {
        "textStyle": {"fontFamily": FONT_FAMILY},
        "animationDuration": ANIMATION_UPDATE_MS,
        "animationDurationUpdate": ANIMATION_UPDATE_MS,
        "toolbox": make_data_zoom_toolbox(
            y_axis_index=[0],
        ),
        "dataZoom": [
            {
                "id": "department-category-zoom",
                "type": "inside",
                "yAxisIndex": [0, 1, 2],
                "filterMode": "filter",
                "disabled": True,
                "start": 0,
                "end": 100,
            }
        ],
        "tooltip": {
            **TOOLTIP_CHROME,
            "trigger": "item",
        },
        "axisPointer": {
            "link": [{"yAxisIndex": "all"}],
        },
        "grid": [
            {
                "left": "0%",
                "width": "100%",
                "top": 52,
                "bottom": 6,
                "containLabel": False,
            },
            {
                "left": "36%",
                "width": "18%",
                "top": 52,
                "bottom": 6,
                "containLabel": False,
            },
            {
                "left": "69%",
                "width": "22%",
                "top": 52,
                "bottom": 6,
                "containLabel": False,
            },
        ],
        "xAxis": [
            {"type": "value", "gridIndex": 0, "show": False, "min": 0, "max": 1},
            {
                "type": "value",
                "gridIndex": 1,
                "show": False,
                "min": 0,
                "max": cost_axis_max,
            },
            {
                "type": "value",
                "gridIndex": 2,
                "show": False,
                "min": 0,
                "max": max_count if max_count > 0 else 1,
            },
        ],
        "yAxis": [
            {
                "type": "category",
                "gridIndex": 0,
                "inverse": True,
                "data": y_axis_labels,
                "axisLine": {"show": False},
                "axisTick": {"show": False},
                "axisLabel": {
                    "inside": True,
                    "align": "left",
                    "margin": 2,
                    "fontSize": 12,
                    "width": 168,
                    "overflow": "truncate",
                    "fontFamily": FONT_FAMILY,
                },
            },
            {
                "type": "category",
                "gridIndex": 1,
                "inverse": True,
                "data": departments,
                "axisLine": {"show": False},
                "axisTick": {"show": False},
                "axisLabel": {"show": False},
            },
            {
                "type": "category",
                "gridIndex": 2,
                "inverse": True,
                "data": departments,
                "axisLine": {"show": False},
                "axisTick": {"show": False},
                "axisLabel": {"show": False},
            },
        ],
        "series": [
            {
                "name": "Phòng ban",
                "type": "bar",
                "xAxisIndex": 0,
                "yAxisIndex": 0,
                "data": [0] * len(departments),
                "silent": True,
                "itemStyle": {"opacity": 0},
                "tooltip": {"show": False},
            },
            {
                "name": "Chi phí tăng / năm",
                "type": "bar",
                "xAxisIndex": 1,
                "yAxisIndex": 1,
                "barMaxWidth": 18,
                "data": cost_items,
                "label": {
                    "show": True,
                    "position": "right",
                    "distance": 8,
                    "formatter": "$%,.0f",
                    "fontSize": 11.5,
                    "fontFamily": FONT_FAMILY,
                },
            },
            {
                "name": "Nhân viên được tăng",
                "type": "bar",
                "xAxisIndex": 2,
                "yAxisIndex": 2,
                "barMaxWidth": 18,
                "data": count_items,
                "label": {
                    "show": True,
                    "position": "right",
                    "distance": 8,
                    "formatter": "%,d",
                    "fontSize": 11.5,
                    "fontFamily": FONT_FAMILY,
                },
            },
        ],
    }


def make_distribution_chart(
    employees: pd.DataFrame,
    rate_column: str,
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
                "barCategoryGap": "18%",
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
                "areaStyle": {"color": "rgba(15, 23, 42, 0.035)"},
                "itemStyle": {"color": COLORS["line"]},
                "tooltip": {"show": False},
            }
        )

    dist_df = pd.DataFrame(dist_columns)

    dist_legend_style: dict[str, Any] = {
        "icon": "roundRect",
        "itemWidth": 10,
        "itemHeight": 10,
        "textStyle": {
            "fontSize": 11,
            "color": TEXT_MUTED,
            "fontFamily": FONT_FAMILY,
        },
    }
    if selected_department:
        dist_legend: list[dict[str, Any]] | dict[str, Any] = [
            {
                **dist_legend_style,
                "left": 0,
                "top": 2,
                "data": [f"Được tăng · {selected_department}"],
            },
            {
                **dist_legend_style,
                "left": "50%",
                "top": 2,
                "data": [f"Không tăng · {selected_department}"],
            },
            {
                **dist_legend_style,
                "left": 0,
                "top": 22,
                "data": ["Được tăng · Phòng ban khác"],
            },
            {
                **dist_legend_style,
                "left": "50%",
                "top": 22,
                "data": ["Không tăng · Phòng ban khác"],
            },
            {
                **dist_legend_style,
                "left": 0,
                "top": 42,
                "data": ["Đường phân phối tham chiếu"],
            },
        ]
    else:
        dist_legend = {
            **dist_legend_style,
            "left": 0,
            "top": 2,
            "itemGap": 14,
        }

    return {
        "textStyle": {"fontFamily": FONT_FAMILY},
        "animationDuration": ANIMATION_UPDATE_MS,
        "animationDurationUpdate": ANIMATION_UPDATE_MS,
        "toolbox": make_data_zoom_toolbox(x_axis_index=[0]),
        "legend": dist_legend,
        "tooltip": {
            **TOOLTIP_CHROME,
            "trigger": "axis",
            "axisPointer": {
                "type": "shadow",
                "shadowStyle": {"color": "rgba(37, 99, 235, 0.05)"},
            },
            "valueFormatter": "%,d nhân viên",
        },
        "grid": {
            "left": LEFT_COLUMN_GRID_LEFT,
            "right": LEFT_COLUMN_GRID_RIGHT,
            "top": 94 if selected_department else 58,
            "bottom": 42,
            "containLabel": False,
            "outerBoundsMode": "none",
        },
        "dataset": {"source": dist_df},
        "xAxis": {
            "type": "category",
            "name": "Khoảng lương theo giờ",
            "nameLocation": "middle",
            "nameGap": 26,
            "nameTextStyle": {"color": TEXT_MUTED, "fontSize": 11.5},
            "axisLine": {"lineStyle": {"color": AXIS_LINE}},
            "axisTick": {"show": False},
            "axisLabel": {"color": TEXT_MUTED, "fontSize": 11},
        },
        "yAxis": {
            "type": "value",
            "name": "Số nhân viên",
            "nameGap": 14,
            "nameTextStyle": {
                "align": "left",
                "color": TEXT_MUTED,
                "fontSize": 11.5,
            },
            "axisLine": {"show": False},
            "axisTick": {"show": False},
            "splitLine": {"lineStyle": {"color": GRID_LINE, "type": "dashed"}},
            "axisLabel": {"color": TEXT_MUTED, "fontSize": 11},
            "min": 0,
            "max": y_axis_max,
            "interval": y_axis_step,
        },
        "series": series,
    }


def scenario_color(index: int) -> str:
    """Return a consistent categorical color for a saved scenario index."""
    return SCENARIO_PALETTE[index % len(SCENARIO_PALETTE)]


def make_scenario_metric_comparison_chart(
    saved_scenarios: list[SavedScenario],
    metric: str,
    baseline_id: Optional[str] = None,
) -> dict[str, Any]:
    """Build vertical column chart comparing headline cost or headcount across scenarios."""
    is_cost = metric == "annual_cost"
    baseline = next(
        (item for item in saved_scenarios if item.id == baseline_id),
        saved_scenarios[0] if saved_scenarios else None,
    )

    labels: list[str] = []
    bar_items: list[dict[str, Any]] = []
    values: list[float] = []

    for idx, item in enumerate(saved_scenarios):
        color = scenario_color(idx)
        scope = item.config.selected_department or ALL_DEPARTMENTS_LABEL
        val = (
            round(float(item.kpis.annual_cost), 2)
            if is_cost
            else int(item.kpis.impacted_count)
        )
        values.append(float(val))
        labels.append(item.name)

        is_baseline = baseline is not None and item.id == baseline.id
        if baseline is None or is_baseline:
            delta_line = "Kịch bản mốc" if len(saved_scenarios) > 1 else ""
        elif is_cost:
            diff = item.kpis.annual_cost - baseline.kpis.annual_cost
            sign = "+" if diff > 0 else "-" if diff < 0 else ""
            delta_line = f"So với mốc: <b>{sign}${abs(round(diff)):,}</b>"
        else:
            diff_int = item.kpis.impacted_count - baseline.kpis.impacted_count
            sign = "+" if diff_int > 0 else "-" if diff_int < 0 else ""
            delta_line = f"So với mốc: <b>{sign}{abs(diff_int):,} nhân viên</b>"

        metric_line = (
            f"Chi phí tăng / năm: <b>${item.kpis.annual_cost:,.0f}</b> "
            f"(+{item.kpis.payroll_increase_pct:.1f}% quỹ lương)"
            if is_cost
            else f"Nhân viên được tăng: <b>{item.kpis.impacted_count:,} / "
            f"{item.kpis.total_employees:,}</b> ({item.kpis.impacted_share:.1f}%)"
        )
        tooltip_lines = [
            f"<b>{escape(item.name)}</b>",
            f"Phạm vi: {escape(scope)} · Sàn ${item.config.proposed_wage:.2f} · "
            f"≥ {item.config.required_service_years} năm",
            metric_line,
        ]
        if delta_line:
            tooltip_lines.append(delta_line)

        bar_items.append(
            {
                "value": val,
                "itemStyle": {
                    "color": color,
                    "borderRadius": [6, 6, 0, 0],
                },
                "tooltip": {"formatter": "<br/>".join(tooltip_lines)},
            }
        )

    max_value = max(values, default=0.0)
    series_entry: dict[str, Any] = {
        "name": "Chi phí tăng / năm" if is_cost else "Nhân viên được tăng",
        "type": "bar",
        "barMaxWidth": 52,
        "barMinHeight": 2,
        "data": bar_items,
        "label": {
            "show": True,
            "position": "top",
            "distance": 6,
            "formatter": "$%,.0f" if is_cost else "%,d",
            "color": TEXT_PRIMARY,
            "fontSize": 11.5,
            "fontWeight": 600,
            "fontFamily": FONT_FAMILY,
        },
    }

    if baseline is not None and len(saved_scenarios) >= 2:
        baseline_val = (
            round(float(baseline.kpis.annual_cost), 2)
            if is_cost
            else int(baseline.kpis.impacted_count)
        )
        series_entry["markLine"] = {
            "silent": True,
            "symbol": ["none", "none"],
            "lineStyle": {
                "color": TEXT_MUTED,
                "type": "dashed",
                "width": 1.25,
            },
            "label": {
                "formatter": "Mốc",
                "position": "insideEndTop",
                "color": TEXT_MUTED,
                "fontSize": 10.5,
                "fontWeight": 600,
                "fontFamily": FONT_FAMILY,
            },
            "data": [{"yAxis": baseline_val}],
        }

    many_scenarios = len(saved_scenarios) > 5

    return {
        "textStyle": {"fontFamily": FONT_FAMILY},
        "animationDuration": ANIMATION_UPDATE_MS,
        "animationDurationUpdate": ANIMATION_UPDATE_MS,
        "tooltip": {
            **TOOLTIP_CHROME,
            "trigger": "item",
        },
        "grid": {
            "left": 68 if is_cost else 48,
            "right": 20,
            "top": 34,
            "bottom": 58 if many_scenarios else 46,
            "containLabel": False,
        },
        "xAxis": {
            "type": "category",
            "data": labels,
            "axisLine": {"lineStyle": {"color": AXIS_LINE}},
            "axisTick": {"show": False},
            "axisLabel": {
                "interval": 0,
                "color": TEXT_SECONDARY,
                "fontSize": 11,
                "width": 96 if many_scenarios else 112,
                "overflow": "truncate",
                "ellipsis": "…",
                "rotate": 18 if many_scenarios else 0,
                "fontFamily": FONT_FAMILY,
            },
        },
        "yAxis": {
            "type": "value",
            "min": 0,
            "max": ceil(max_value * 1.18) if max_value > 0 else 10,
            "axisLine": {"show": False},
            "axisTick": {"show": False},
            "splitLine": {"lineStyle": {"color": GRID_LINE, "type": "dashed"}},
            "axisLabel": {
                "formatter": "${value}" if is_cost else "{value}",
                "color": TEXT_MUTED,
                "fontSize": 11,
            },
        },
        "series": [series_entry],
    }


def make_scenario_department_comparison_chart(
    departments: list[str],
    values_by_scenario_id: dict[str, list[float]],
    saved_scenarios: list[SavedScenario],
    metric: str,
) -> dict[str, Any]:
    """Build grouped horizontal bar chart comparing departments across saved scenarios."""
    is_cost = metric == "annual_increase"
    scenario_count = max(1, len(saved_scenarios))
    bar_max_width = max(6, min(14, int(28 / scenario_count)))

    series: list[dict[str, Any]] = []
    for idx, item in enumerate(saved_scenarios):
        color = scenario_color(idx)
        series.append(
            {
                "name": item.name,
                "type": "bar",
                "data": values_by_scenario_id.get(item.id, []),
                "barMaxWidth": bar_max_width,
                "barGap": "14%",
                "itemStyle": {
                    "color": color,
                    "borderRadius": [0, 4, 4, 0],
                },
                "emphasis": {"focus": "series"},
            }
        )

    return {
        "textStyle": {"fontFamily": FONT_FAMILY},
        "animationDuration": ANIMATION_UPDATE_MS,
        "animationDurationUpdate": ANIMATION_UPDATE_MS,
        "legend": {
            "type": "scroll",
            "top": 0,
            "left": 0,
            "icon": "circle",
            "itemWidth": 9,
            "itemHeight": 9,
            "itemGap": 14,
            "textStyle": {
                "fontSize": 11.5,
                "color": TEXT_SECONDARY,
                "fontFamily": FONT_FAMILY,
            },
        },
        "tooltip": {
            **TOOLTIP_CHROME,
            "trigger": "axis",
            "axisPointer": {
                "type": "shadow",
                "shadowStyle": {"color": "rgba(37, 99, 235, 0.05)"},
            },
            "valueFormatter": "$%,.0f" if is_cost else "%,d nhân viên",
        },
        "grid": {
            "left": 12,
            "right": 28,
            "top": 42,
            "bottom": 28,
            "containLabel": True,
        },
        "xAxis": {
            "type": "value",
            "min": 0,
            "axisLine": {"show": False},
            "axisTick": {"show": False},
            "splitLine": {"lineStyle": {"color": GRID_LINE, "type": "dashed"}},
            "axisLabel": {
                "formatter": "${value}" if is_cost else "{value}",
                "color": TEXT_MUTED,
                "fontSize": 11,
            },
        },
        "yAxis": {
            "type": "category",
            "inverse": True,
            "data": departments,
            "axisLine": {"lineStyle": {"color": AXIS_LINE}},
            "axisTick": {"show": False},
            "axisLabel": {
                "color": TEXT_SECONDARY,
                "fontSize": 12,
                "fontWeight": 500,
                "fontFamily": FONT_FAMILY,
            },
        },
        "series": series,
    }
