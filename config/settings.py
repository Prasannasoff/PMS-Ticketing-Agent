import os
from dotenv import load_dotenv

load_dotenv()

PMS_BASE_URL = os.getenv("PMS_BASE_URL")
PMS_USERNAME = os.getenv("PMS_USERNAME")
PMS_PASSWORD = os.getenv("PMS_PASSWORD")

ISSUES_URL = f"{PMS_BASE_URL}/projects/codemagen/issues"

# Initial default filters
DEFAULT_FILTERS = {
    "assigned_to_id": "me",
    "fixed_version_id": "67"
}