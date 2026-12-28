"""Application configuration, constants, and color palette."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = PROJECT_ROOT / "data" / "wage_data.csv"

RATE_COLUMN = "Hrly Rate"
SERVICE_COLUMN = "Service Time in Years"
DEPARTMENT_COLUMN = "Budget Area"

IMPACTED_COLUMN = "Impacted"
PROJECTED_RATE_COLUMN = "Projected Rate"
ANNUAL_INCREASE_COLUMN = "Annual Increase"

ALL_DEPARTMENTS_LABEL = "Toàn công ty"

PAGE_TITLE = "Mô phỏng kịch bản tăng lương"
PAGE_ICON = ":material/analytics:"

DEFAULT_PROPOSED_WAGE = 15.0
MIN_PROPOSED_WAGE = 10.0
MAX_PROPOSED_WAGE = 30.0
WAGE_STEP = 0.5

DEFAULT_REQUIRED_SERVICE = 0
MIN_REQUIRED_SERVICE = 0
MAX_REQUIRED_SERVICE = 35

DEFAULT_HOURS_PER_YEAR = 2667.77264
MIN_HOURS_PER_YEAR = 1.0
MAX_HOURS_PER_YEAR = 4000.0
HOURS_STEP = 40.0

COLORS: dict[str, str] = {
    "affected": "#2563EB",
    "unaffected": "#DCE3EE",
    "affected_dark": "#1E40AF",
    "affected_light": "#93C5FD",
    "unaffected_dark": "#475569",
    "unaffected_light": "#E2E8F0",
    "line": "#1E293B",
    "accent": "#EA580C",
    "zone_fill": "rgba(37, 99, 235, 0.055)",
}

SCENARIO_PALETTE: tuple[str, ...] = (
    "#2563EB",
    "#0F766E",
    "#EA580C",
    "#6366F1",
    "#0284C7",
    "#D97706",
    "#DC2626",
    "#64748B",
)
