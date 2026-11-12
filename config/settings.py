import os
from dotenv import load_dotenv

load_dotenv()

PMS_BASE_URL = os.getenv("PMS_BASE_URL")
PMS_USERNAME = os.getenv("PMS_USERNAME")
PMS_PASSWORD = os.getenv("PMS_PASSWORD")

ISSUES_URL = f"{PMS_BASE_URL}/projects/codemagen/issues"

AUTH_FILE = "browser/.auth/state.json"
NEW_ISSUE_URL = f"{ISSUES_URL}/new"

# Initial default filters
DEFAULT_FILTERS = {
    "assigned_to_id": "me",
    "fixed_version_id": "68"
}

CURRENT_SPRINT_NAME = "Sprint2026 - W46"
CURRENT_SPRINT_ID = DEFAULT_FILTERS["fixed_version_id"]

# Default ticket values
DEFAULT_TICKET = {
    "tracker": "Task",
    "status": "Open / New",
    "priority": "High",
    "assignee": "<< me >>",
    "client": "Generic",
    "layer": "Backend",
    "product": "Generic"
}

# PMS status pipeline
STATUS_PIPELINE = [
    "Open / New",
    "Develop In Progress",
    "Testing In-progress",
    "QA Verified",
    "Closed"
]

# Status aliases the LLM may map to the actual PMS option names
STATUS_ALIASES = {
    "open": "Open / New",
    "new": "Open / New",
    "development": "Develop In Progress",
    "develop": "Develop In Progress",
    "develop in progress": "Develop In Progress",
    "testing": "Testing In-progress",
    "testing/qa": "Testing In-progress",
    "testing in-progress": "Testing In-progress",
    "qa": "QA Verified",
    "qa verified": "QA Verified",
    "closed": "Closed"
}

# Standard Redmine field selectors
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

# IMPORTANT:
# Replace these three selectors with the actual IDs/names
# found in your PMS HTML if the label locators do not work.
CUSTOM_FIELD_SELECTORS = {
    "client": "#issue_custom_field_values_16",
    "layer": "#issue_custom_field_values_23",
    "product": "#issue_custom_field_values_31"
}