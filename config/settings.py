
import os

from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

load_dotenv()

PMS_BASE_URL = os.getenv("PMS_BASE_URL")
PMS_USERNAME = os.getenv("PMS_USERNAME")
PMS_PASSWORD = os.getenv("PMS_PASSWORD")

ISSUES_URL = f"{PMS_BASE_URL}/projects/codemagen/issues"
AUTH_FILE = "browser/.auth/state.json"
NEW_ISSUE_URL = f"{ISSUES_URL}/new"

TIMEZONE = ZoneInfo("Asia/Kolkata")


# Week 46 of 2026 starts on 9 November 2026.
# Its configured PMS sprint ID is 68.
SPRINT_ANCHOR_DATE = date(2026, 11, 9)
SPRINT_ANCHOR_ID = 68


def get_current_sprint():

    today = datetime.now(TIMEZONE).date()

    current_monday = today - timedelta(days=today.weekday())

    weeks_difference = (
        current_monday - SPRINT_ANCHOR_DATE
    ).days // 7

    sprint_id = SPRINT_ANCHOR_ID + weeks_difference

    iso_year, iso_week, _ = today.isocalendar()

    sprint_name = f"Sprint{iso_year} - W{iso_week:02d}"

    return sprint_id, sprint_name


CURRENT_SPRINT_ID, CURRENT_SPRINT_NAME = get_current_sprint()


# Default filters applied to every ticket search.
DEFAULT_FILTERS = {
    "assigned_to_id": "me",
    "fixed_version_id": str(CURRENT_SPRINT_ID)
}


# Default ticket values.
DEFAULT_TICKET = {
    "tracker": "Task",
    "status": "Open / New",
    "priority": "High",
    "assignee": "<< me >>",
    "client": "Generic",
    "layer": "Backend",
    "product": "Generic"
}


# PMS status pipeline.
STATUS_PIPELINE = [
    "Open / New",
    "Develop In Progress",
    "Testing In-progress",
    "QA Verified",
    "Closed"
]


STATUS_ALIASES = {
    "open": "Open / New",
    "new": "Open / New",
    "open/new": "Open / New",

    "development": "Develop In Progress",
    "develop": "Develop In Progress",
    "develop in progress": "Develop In Progress",

    "testing": "Testing In-progress",
    "testing/qa": "Testing In-progress",
    "testing in-progress": "Testing In-progress",
    "testing in progress": "Testing In-progress",

    "qa": "QA Verified",
    "qa verified": "QA Verified",

    "closed": "Closed",
    "completed": "Closed"
}


ISSUE_FIELDS = {
    "tracker": "#issue_tracker_id",
    "subject": "#issue_subject",
    "description": "#issue_description",
    "status": "#issue_status_id",
    "priority": "#issue_priority_id",
    "assignee": "#issue_assigned_to_id",
    "target_version": "#issue_fixed_version_id",
    "estimated_hours": "#issue_estimated_hours",
    "due_date": "#issue_due_date",
    "done_ratio": "#issue_done_ratio"
}


CUSTOM_FIELD_SELECTORS = {
    "client": "#issue_custom_field_values_16",
    "layer": "#issue_custom_field_values_23",
    "product": "#issue_custom_field_values_31"
}
