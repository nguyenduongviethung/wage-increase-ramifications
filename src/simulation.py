"""Wage increase simulation and aggregation logic."""

from dataclasses import dataclass
from math import ceil
from typing import Optional

import pandas as pd

from src.config import (
    ALL_DEPARTMENTS_LABEL,
    ANNUAL_INCREASE_COLUMN,
    DEFAULT_HOURS_PER_YEAR,
    DEPARTMENT_COLUMN,
    IMPACTED_COLUMN,
    PROJECTED_RATE_COLUMN,
    RATE_COLUMN,
    SERVICE_COLUMN,
)


@dataclass(frozen=True)
class ScenarioConfig:
    """User-selected parameters for a wage increase scenario."""

    selected_department: Optional[str]
    proposed_wage: float
    required_service_years: int
    hours_per_year: float


@dataclass(frozen=True)
class ScenarioKPIs:
    """Headline KPI values and executive sub-metrics for the active scope."""

    annual_cost: float
    impacted_count: int
    total_employees: int
    impacted_share: float
    avg_increase_per_impacted: float
    payroll_increase_pct: float
    metric_scope: str


@dataclass(frozen=True)
class DistributionAxis:
    """Shared axis settings for current vs. projected wage distribution charts."""

    wage_bands: list[int]
    y_axis_max: int
    y_axis_step: int


@dataclass(frozen=True)
class SavedScenario:
    """Snapshot of a saved scenario configuration and its computed headline KPIs."""

    id: str
    name: str
    config: ScenarioConfig
    kpis: ScenarioKPIs


def simulate_increase(
    employees: pd.DataFrame,
    proposed_wage: float,
    required_service_years: int,
    hours_per_year: float,
) -> pd.DataFrame:
    """Compute per-employee wage impact under the proposed scenario."""
    result = employees.copy()
    result[IMPACTED_COLUMN] = (
        result[RATE_COLUMN].lt(proposed_wage)
        & result[SERVICE_COLUMN].ge(required_service_years)
    )
    result[PROJECTED_RATE_COLUMN] = result[RATE_COLUMN].where(
        ~result[IMPACTED_COLUMN], proposed_wage
    )
    result[ANNUAL_INCREASE_COLUMN] = (
        result[PROJECTED_RATE_COLUMN] - result[RATE_COLUMN]
    ).clip(lower=0) * hours_per_year
    return result


def summarize_department_impact(scenario: pd.DataFrame) -> pd.DataFrame:
    """Aggregate annual cost increase and impacted headcount by department."""
    summary = (
        scenario.groupby(DEPARTMENT_COLUMN, as_index=False)
        .agg(
            annual_increase=(ANNUAL_INCREASE_COLUMN, "sum"),
            employees_impacted=(IMPACTED_COLUMN, "sum"),
            total_employees=(IMPACTED_COLUMN, "size"),
        )
        .sort_values("annual_increase", ascending=False)
    )
    total_budget = float(summary["annual_increase"].sum())
    summary["impacted_share"] = (
        summary["employees_impacted"] / summary["total_employees"].clip(lower=1) * 100.0
    )
    summary["budget_share"] = (
        summary["annual_increase"] / total_budget * 100.0
        if total_budget > 0
        else 0.0
    )
    return summary


def compute_kpis(
    scenario: pd.DataFrame,
    impact_by_department: pd.DataFrame,
    selected_department: Optional[str],
    hours_per_year: float = DEFAULT_HOURS_PER_YEAR,
) -> ScenarioKPIs:
    """Compute displayed annual cost, headcount, and context metrics for the active scope."""
    if selected_department:
        scope_df = scenario.loc[
            scenario[DEPARTMENT_COLUMN].eq(selected_department)
        ]
        selected_impact = impact_by_department.loc[
            impact_by_department[DEPARTMENT_COLUMN].eq(selected_department)
        ].iloc[0]
        annual_cost = float(selected_impact["annual_increase"])
        impacted_count = int(selected_impact["employees_impacted"])
        metric_scope = f" · {selected_department}"
    else:
        scope_df = scenario
        annual_cost = float(scenario[ANNUAL_INCREASE_COLUMN].sum())
        impacted_count = int(scenario[IMPACTED_COLUMN].sum())
        metric_scope = ""

    total_employees = len(scope_df)
    impacted_share = (
        impacted_count / total_employees * 100.0 if total_employees > 0 else 0.0
    )
    avg_increase_per_impacted = (
        annual_cost / impacted_count if impacted_count > 0 else 0.0
    )
    current_annual_payroll = float(scope_df[RATE_COLUMN].sum()) * hours_per_year
    payroll_increase_pct = (
        annual_cost / current_annual_payroll * 100.0
        if current_annual_payroll > 0
        else 0.0
    )

    return ScenarioKPIs(
        annual_cost=annual_cost,
        impacted_count=impacted_count,
        total_employees=total_employees,
        impacted_share=impacted_share,
        avg_increase_per_impacted=avg_increase_per_impacted,
        payroll_increase_pct=payroll_increase_pct,
        metric_scope=metric_scope,
    )


def compute_distribution_axis(scenario: pd.DataFrame) -> DistributionAxis:
    """Calculate shared wage bands and y-axis bounds for distribution charts."""
    minimum_band = int(
        min(scenario[RATE_COLUMN].min(), scenario[PROJECTED_RATE_COLUMN].min())
    )
    maximum_band = int(
        max(scenario[RATE_COLUMN].max(), scenario[PROJECTED_RATE_COLUMN].max())
    )
    wage_bands = list(range(minimum_band, maximum_band + 1))

    current_max_count = int(scenario[RATE_COLUMN].astype(int).value_counts().max())
    projected_max_count = int(
        scenario[PROJECTED_RATE_COLUMN].astype(int).value_counts().max()
    )
    y_axis_step = max(
        1, ceil(max(current_max_count, projected_max_count) * 1.1 / 5)
    )
    y_axis_max = y_axis_step * 5
    return DistributionAxis(
        wage_bands=wage_bands,
        y_axis_max=y_axis_max,
        y_axis_step=y_axis_step,
    )


def build_saved_scenario(
    employees: pd.DataFrame,
    config: ScenarioConfig,
    name: str,
    scenario_id: str,
) -> SavedScenario:
    """Evaluate a scenario configuration and package it as a SavedScenario."""
    scenario = simulate_increase(
        employees,
        config.proposed_wage,
        config.required_service_years,
        config.hours_per_year,
    )
    impact_by_department = summarize_department_impact(scenario)
    kpis = compute_kpis(
        scenario,
        impact_by_department,
        config.selected_department,
        config.hours_per_year,
    )
    return SavedScenario(
        id=scenario_id,
        name=name,
        config=config,
        kpis=kpis,
    )


def _format_signed_currency(delta: float) -> str:
    """Format a currency delta with explicit +/- sign."""
    rounded = round(delta)
    if rounded > 0:
        return f"+${rounded:,}"
    if rounded < 0:
        return f"-${abs(rounded):,}"
    return "$0"


def _format_signed_int(delta: int) -> str:
    """Format an integer delta with explicit +/- sign."""
    if delta > 0:
        return f"+{delta:,}"
    if delta < 0:
        return f"-{abs(delta):,}"
    return "0"


def build_comparison_table(
    saved_scenarios: list[SavedScenario],
    baseline_id: Optional[str] = None,
) -> pd.DataFrame:
    """Build a summary comparison table across saved scenarios with baseline deltas."""
    baseline = next(
        (item for item in saved_scenarios if item.id == baseline_id),
        saved_scenarios[0] if saved_scenarios else None,
    )

    rows: list[dict[str, object]] = []
    for item in saved_scenarios:
        is_baseline = baseline is not None and item.id == baseline.id
        if baseline is None or is_baseline:
            cost_delta_label = "Mốc"
            headcount_delta_label = "Mốc"
        else:
            cost_delta_label = _format_signed_currency(
                item.kpis.annual_cost - baseline.kpis.annual_cost
            )
            headcount_delta_label = _format_signed_int(
                item.kpis.impacted_count - baseline.kpis.impacted_count
            )

        rows.append(
            {
                "name": f"{item.name} (Mốc)" if is_baseline and len(saved_scenarios) > 1 else item.name,
                "scope": item.config.selected_department or ALL_DEPARTMENTS_LABEL,
                "proposed_wage": item.config.proposed_wage,
                "required_service_years": item.config.required_service_years,
                "hours_per_year": item.config.hours_per_year,
                "annual_cost": item.kpis.annual_cost,
                "cost_delta": cost_delta_label,
                "payroll_increase_pct": item.kpis.payroll_increase_pct,
                "impacted_count": item.kpis.impacted_count,
                "headcount_delta": headcount_delta_label,
                "impacted_share": item.kpis.impacted_share,
                "avg_increase_per_impacted": item.kpis.avg_increase_per_impacted,
            }
        )

    return pd.DataFrame(rows)


def build_department_comparison_data(
    employees: pd.DataFrame,
    saved_scenarios: list[SavedScenario],
    metric: str,
) -> tuple[list[str], dict[str, list[float]]]:
    """Compute per-department impact across all saved scenarios for a given metric."""
    all_departments = sorted(employees[DEPARTMENT_COLUMN].unique().tolist())
    raw_by_scenario: dict[str, dict[str, float]] = {}

    for item in saved_scenarios:
        scenario = simulate_increase(
            employees,
            item.config.proposed_wage,
            item.config.required_service_years,
            item.config.hours_per_year,
        )
        summary = summarize_department_impact(scenario)
        raw_by_scenario[item.id] = {
            str(row[DEPARTMENT_COLUMN]): float(row[metric])
            for _, row in summary.iterrows()
        }

    first_id = saved_scenarios[0].id if saved_scenarios else None
    ordered_departments = sorted(
        all_departments,
        key=lambda dept: (
            max(
                (raw_by_scenario[item.id].get(dept, 0.0) for item in saved_scenarios),
                default=0.0,
            ),
            raw_by_scenario[first_id].get(dept, 0.0) if first_id else 0.0,
            dept,
        ),
        reverse=True,
    )

    values_by_scenario_id = {
        item.id: [
            round(raw_by_scenario[item.id].get(dept, 0.0), 2)
            if metric == "annual_increase"
            else int(round(raw_by_scenario[item.id].get(dept, 0.0)))
            for dept in ordered_departments
        ]
        for item in saved_scenarios
    }
    return ordered_departments, values_by_scenario_id
