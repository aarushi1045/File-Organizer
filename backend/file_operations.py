import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from mysql.connector import Error
from backend.database import connect_database
from backend.activity_logger import log_activity
from config import DEFAULT_STORAGE_DIR, AUTO_ORGANIZE_MAP


def _get_storage_root(cursor):
    """Fetches the configured storage root folder from app_settings."""
    cursor.execute(
        "SELECT setting_value FROM app_settings WHERE setting_key = %s",
        ("storage_folder",),
    )
    row = cursor.fetchone()
    if row:
        return row["setting_value"] if isinstance(row, dict) else row[0]
    return DEFAULT_STORAGE_DIR


def _resolve_unique_path(dest_folder, file_name):
    """Prevents overwriting existing files by appending _1, _2, etc."""
    dest_path = Path(dest_folder) / file_name
    if not dest_path.exists():
        return dest_path

    stem = dest_path.stem
    suffix = dest_path.suffix
    counter = 1
    while True:
        candidate = Path(dest_folder) / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def classify_extension(file_path):
    """
    Maps a file extension to one of: PDF, Word, Excel, Images, or Others
    using AUTO_ORGANIZE_MAP from config.py.
    """
    ext = Path(file_path).suffix.lower()
    for folder_name, extensions in AUTO_ORGANIZE_MAP.items():
        if ext in extensions:
            return folder_name
    return "Others"


def open_document_file(document_id):
    """
    Opens the document in the system's default application and updates
    last_accessed timestamp in MySQL.
    Returns (success: bool, message: str).
    """
    connection = connect_database()
    if connection is None:
        return False, "Could not connect to the database."

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT document_id, file_name, file_path FROM documents WHERE document_id = %s",
            (document_id,),
        )
        doc = cursor.fetchone()
        if not doc:
            return False, "Document record not found."

        file_path = Path(doc["file_path"])
        if not file_path.is_file():
            return False, f"File does not exist at:\n{file_path}"

        os.startfile(str(file_path))

        cursor.execute(
            "UPDATE documents SET last_accessed = %s WHERE document_id = %s",
            (datetime.now(), document_id),
        )
        connection.commit()

        log_activity(doc["file_name"], "OPENED", "Opened in default application")

        return True, f"Opened '{doc['file_name']}'."

    except (Error, OSError) as e:
        connection.rollback()
        return False, f"Unable to open file: {e}"

    finally:
        if cursor:
            cursor.close()
        connection.close()


def open_containing_folder(document_id):
    """
    Opens Windows File Explorer at the document's folder and selects the file if present.
    Returns (success: bool, message: str).
    """
    connection = connect_database()
    if connection is None:
        return False, "Could not connect to the database."

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT file_path FROM documents WHERE document_id = %s",
            (document_id,),
        )
        doc = cursor.fetchone()
        if not doc:
            return False, "Document record not found."

        file_path = Path(doc["file_path"])
        if file_path.is_file():
            subprocess.run(["explorer", "/select,", str(file_path)])
            return True, "Opened containing folder."
        elif file_path.parent.is_dir():
            os.startfile(str(file_path.parent))
            return True, "File is missing, opened its parent folder."
        else:
            return False, f"Neither the file nor its folder exists:\n{file_path}"

    except (Error, OSError) as e:
        return False, f"Could not open folder: {e}"

    finally:
        if cursor:
            cursor.close()
        connection.close()


def copy_document_to_folder(document_id, target_folder_str):
    """
    Copies the physical file to a user-chosen destination folder without altering
    the managed database record.
    Returns (success: bool, message: str).
    """
    target_folder = Path(target_folder_str.strip())
    if not target_folder.is_dir():
        return False, "Selected destination folder does not exist."

    connection = connect_database()
    if connection is None:
        return False, "Could not connect to the database."

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT file_name, file_path FROM documents WHERE document_id = %s",
            (document_id,),
        )
        doc = cursor.fetchone()
        if not doc:
            return False, "Document record not found."

        source_path = Path(doc["file_path"])
        if not source_path.is_file():
            return False, f"Source file is missing on disk:\n{source_path}"

        dest_path = _resolve_unique_path(target_folder, source_path.name)
        shutil.copy2(str(source_path), str(dest_path))
        return True, f"Copied '{source_path.name}' to:\n{dest_path}"

    except (Error, OSError) as e:
        return False, f"Error copying file: {e}"

    finally:
        if cursor:
            cursor.close()
        connection.close()


def move_document_to_folder(document_id, target_folder_str):
    """
    Moves the physical file to a new destination folder and updates file_path in MySQL.
    Returns (success: bool, message: str).
    """
    target_folder = Path(target_folder_str.strip())
    if not target_folder.is_dir():
        return False, "Selected destination folder does not exist."

    connection = connect_database()
    if connection is None:
        return False, "Could not connect to the database."

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT file_name, file_path FROM documents WHERE document_id = %s",
            (document_id,),
        )
        doc = cursor.fetchone()
        if not doc:
            return False, "Document record not found."

        source_path = Path(doc["file_path"])
        if not source_path.is_file():
            return False, f"Source file is missing on disk:\n{source_path}"

        if source_path.parent.resolve() == target_folder.resolve():
            return False, "File is already inside that folder."

        dest_path = _resolve_unique_path(target_folder, source_path.name)
        shutil.move(str(source_path), str(dest_path))

        cursor.execute(
            "UPDATE documents SET file_path = %s, file_name = %s WHERE document_id = %s",
            (str(dest_path), dest_path.name, document_id),
        )
        connection.commit()

        log_activity(dest_path.name, "MOVED", f"Moved to '{target_folder}'")

        return True, f"Moved '{dest_path.name}' to:\n{dest_path}"

    except (Error, OSError) as e:
        connection.rollback()
        return False, f"Error moving file: {e}"

    finally:
        if cursor:
            cursor.close()
        connection.close()


def auto_organize_documents():
    """
    Automatically organizes existing documents on disk into type-based folders:
    <storage_root>/Organized_By_Type/<PDF | Word | Excel | Images | Others>/
    and updates every moved file's path in MySQL.
    Designed to be called from a background worker thread.
    Returns (success: bool, summary_message: str).
    """
    connection = connect_database()
    if connection is None:
        return False, "Could not connect to the database."

    cursor = None
    moved_count = 0
    skipped_count = 0
    missing_count = 0

    try:
        cursor = connection.cursor(dictionary=True)
        storage_root = Path(_get_storage_root(cursor))
        organized_base = storage_root / "Organized_By_Type"

        for folder_name in ["PDF", "Word", "Excel", "Images", "Others"]:
            (organized_base / folder_name).mkdir(parents=True, exist_ok=True)

        cursor.execute("SELECT document_id, file_name, file_path FROM documents")
        docs = cursor.fetchall()

        for doc in docs:
            current_path = Path(doc["file_path"])
            if not current_path.is_file():
                missing_count += 1
                continue

            type_folder_name = classify_extension(current_path)
            target_folder = organized_base / type_folder_name

            if current_path.parent.resolve() == target_folder.resolve():
                skipped_count += 1
                continue

            dest_path = _resolve_unique_path(target_folder, current_path.name)
            shutil.move(str(current_path), str(dest_path))

            cursor.execute(
                "UPDATE documents SET file_path = %s, file_name = %s WHERE document_id = %s",
                (str(dest_path), dest_path.name, doc["document_id"]),
            )
            moved_count += 1

        connection.commit()
        summary = (
            f"Automatic File Organization Complete!\n\n"
            f"• Files Organized & Moved: {moved_count}\n"
            f"• Already Organized (Skipped): {skipped_count}\n"
            f"• Missing on Disk: {missing_count}\n\n"
            f"Location: {organized_base}"
        )
        return True, summary

    except (Error, OSError) as e:
        connection.rollback()
        return False, f"Error during automatic organization: {e}"

    finally:
        if cursor:
            cursor.close()
        connection.close()