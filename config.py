
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# ==================================================
# APPLICATION INFO
# ==================================================

APP_NAME = "File Organizer & Document Management System"
APP_VERSION = "1.0.0"


# ==================================================
# MYSQL DATABASE CONFIGURATION
# ==================================================

DB_CONFIG = {
    "host": os.environ.get("FO_DB_HOST", "localhost"),
    "user": os.environ.get("FO_DB_USER", "root"),
    "password": os.environ.get("FO_DB_PASSWORD"),
    "database": os.environ.get("FO_DB_NAME", "file_organizer_db")
}


# ==================================================
# DEFAULT STORAGE FOLDER & CATEGORIES
# ==================================================

DEFAULT_STORAGE_DIR = str(
    Path.home() / "Documents" / "FileOrganizer_Storage"
)

DEFAULT_CATEGORIES = [
    "Education",
    "Personal",
    "Work",
    "Financial",
    "Projects",
    "Others",
]


# ==================================================
# AUTOMATIC FILE ORGANIZATION
# ==================================================

AUTO_ORGANIZE_MAP = {
    "PDF": [".pdf"],
    "Word": [".doc", ".docx"],
    "Excel": [".xls", ".xlsx", ".csv"],
    "Images": [".jpg", ".jpeg", ".png"],
}
