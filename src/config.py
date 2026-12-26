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
PAGE_ICON = "📊"

DEFAULT_PROPOSED_WAGE = 15.0
MIN_PROPOSED_WAGE = 10.0
MAX_PROPOSED_WAGE = 30.0
WAGE_STEP = 0.5

DEFAULT_REQUIRED_SERVICE = 0
MIN_REQUIRED_SERVICE = 0
MAX_REQUIRED_SERVICE = 35

DEFAULT_HOURS_PER_YEAR = 2080
MIN_HOURS_PER_YEAR = 1
MAX_HOURS_PER_YEAR = 4000
HOURS_STEP = 40

COLORS: dict[str, str] = {
    "affected": "#2563EB",
    "unaffected": "#D9DEE8",
    "affected_dark": "#1D4ED8",
    "affected_light": "#93C5FD",
    "unaffected_dark": "#64748B",
    "unaffected_light": "#CBD5E1",
    "line": "#334155",
    "accent": "#FF8A3D",
}
