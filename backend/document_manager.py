import os
import shutil
from datetime import datetime
from pathlib import Path
from mysql.connector import Error
from backend.database import connect_database, get_all_documents
from backend.activity_logger import log_activity
from config import DEFAULT_STORAGE_DIR


def format_file_size(size_bytes):
    """Converts raw byte count into human-readable string (B, KB, MB, GB)."""
    try:
        size = float(size_bytes)
    except (TypeError, ValueError):
        return "0 B"

    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024.0:
            return f"{int(size)} B" if unit == "B" else f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} TB"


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
    """
    Ensures we never overwrite an existing file in the target folder
    by appending _1, _2, etc. when a filename conflict occurs.
    """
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


def get_category_names():
    """Returns an ordered list of category names from MySQL."""
    connection = connect_database()
    if connection is None:
        return ["Others"]

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT category_name FROM categories ORDER BY category_id ASC")
        rows = cursor.fetchall()
        return [r[0] for r in rows] if rows else ["Others"]
    except Error as e:
        print("Error fetching category names:", e)
        return ["Others"]
    finally:
        if cursor:
            cursor.close()
        connection.close()


def get_distinct_file_types():
    """Returns a sorted list of unique file extensions stored in documents."""
    connection = connect_database()
    if connection is None:
        return []

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT DISTINCT UPPER(file_type)
            FROM documents
            WHERE file_type IS NOT NULL AND TRIM(file_type) != ''
            ORDER BY UPPER(file_type) ASC
        """)
        return [row[0] for row in cursor.fetchall()]
    except Error as e:
        print("Error fetching distinct file types:", e)
        return []
    finally:
        if cursor:
            cursor.close()
        connection.close()


def get_document_by_id(document_id):
    """Fetches a single document's complete record by ID."""
    connection = connect_database()
    if connection is None:
        return None

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM documents WHERE document_id = %s",
            (document_id,),
        )
        return cursor.fetchone()
    except Error as e:
        print("Error fetching document details:", e)
        return None
    finally:
        if cursor:
            cursor.close()
        connection.close()


def add_document(source_file_path, category, description="", tags="", custom_name=""):
    """
    Copies the selected file into the category's managed storage folder,
    extracts metadata (name, extension, size), and inserts the record into MySQL.
    Returns (success: bool, message: str).
    """
    source_path = Path(source_file_path.strip())
    if not source_path.is_file():
        return False, "Selected source file does not exist on disk."

    category = category.strip() or "Others"
    description = description.strip()
    tags = tags.strip()

    original_ext = source_path.suffix
    if custom_name.strip():
        clean_custom = Path(custom_name.strip()).stem
        target_file_name = f"{clean_custom}{original_ext}"
    else:
        target_file_name = source_path.name

    file_type = original_ext.replace(".", "").upper() or "UNKNOWN"
    file_size = source_path.stat().st_size

    connection = connect_database()
    if connection is None:
        return False, "Could not connect to the database."

    cursor = None
    copied_path = None
    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT folder_path FROM categories WHERE category_name = %s",
            (category,),
        )
        cat_row = cursor.fetchone()
        if cat_row:
            dest_folder = Path(cat_row["folder_path"])
        else:
            storage_root = Path(_get_storage_root(cursor))
            dest_folder = storage_root / category

        dest_folder.mkdir(parents=True, exist_ok=True)

        dest_path = _resolve_unique_path(dest_folder, target_file_name)
        shutil.copy2(str(source_path), str(dest_path))
        copied_path = dest_path

        final_file_name = dest_path.name
        final_file_path = str(dest_path)

        query = """
        INSERT INTO documents
        (file_name, file_path, file_type, file_size, category, description, tags)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        values = (
            final_file_name,
            final_file_path,
            file_type,
            file_size,
            category,
            description,
            tags,
        )
        cursor.execute(query, values)
        connection.commit()

        log_activity(final_file_name, "ADDED", f"Added to category '{category}'")

        return True, f"Document '{final_file_name}' stored in '{category}' successfully!"

    except (Error, OSError) as e:
        connection.rollback()
        if copied_path and copied_path.exists():
            try:
                copied_path.unlink()
            except OSError:
                pass
        return False, f"Failed to add document: {e}"

    finally:
        if cursor:
            cursor.close()
        connection.close()


def modify_document(document_id, new_display_name, new_category,
                    new_description="", new_tags="", manual_file_path=""):
    """
    Updates a document's display name, category, description, tags, and file location.
    Safely renames/moves the physical file on disk when needed.
    Returns (success: bool, message: str).
    """
    connection = connect_database()
    if connection is None:
        return False, "Could not connect to the database."

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM documents WHERE document_id = %s",
            (document_id,),
        )
        doc = cursor.fetchone()
        if not doc:
            return False, "Document record not found."

        new_category = new_category.strip() or doc["category"]
        new_description = new_description.strip()
        new_tags = new_tags.strip()

        active_path_str = manual_file_path.strip() if manual_file_path.strip() else doc["file_path"]
        current_path = Path(active_path_str)

        ext = current_path.suffix or (f".{doc['file_type'].lower()}" if doc["file_type"] else "")
        clean_stem = Path(new_display_name.strip()).stem if new_display_name.strip() else current_path.stem
        desired_file_name = f"{clean_stem}{ext}"

        final_file_name = desired_file_name
        final_file_path = str(current_path)
        file_size = doc["file_size"]
        file_type = ext.replace(".", "").upper() or doc["file_type"]

        if current_path.exists():
            file_size = current_path.stat().st_size
            storage_root = Path(_get_storage_root(cursor))

            try:
                is_managed = storage_root.resolve() in current_path.resolve().parents
            except OSError:
                is_managed = False

            cursor.execute(
                "SELECT folder_path FROM categories WHERE category_name = %s",
                (new_category,),
            )
            cat_row = cursor.fetchone()
            target_folder = Path(cat_row["folder_path"]) if cat_row else current_path.parent

            if is_managed and new_category != doc["category"]:
                target_folder.mkdir(parents=True, exist_ok=True)
                dest_path = _resolve_unique_path(target_folder, desired_file_name)
                shutil.move(str(current_path), str(dest_path))
                final_file_name = dest_path.name
                final_file_path = str(dest_path)
            elif desired_file_name != current_path.name:
                dest_path = _resolve_unique_path(current_path.parent, desired_file_name)
                current_path.rename(dest_path)
                final_file_name = dest_path.name
                final_file_path = str(dest_path)

        query = """
        UPDATE documents
        SET file_name = %s,
            file_path = %s,
            file_type = %s,
            file_size = %s,
            category = %s,
            description = %s,
            tags = %s
        WHERE document_id = %s
        """
        values = (
            final_file_name,
            final_file_path,
            file_type,
            file_size,
            new_category,
            new_description,
            new_tags,
            document_id,
        )
        cursor.execute(query, values)
        connection.commit()

        log_activity(final_file_name, "UPDATED", f"Category: '{new_category}'")

        return True, f"Document '{final_file_name}' updated successfully!"

    except (Error, OSError) as e:
        connection.rollback()
        return False, f"Error updating document: {e}"

    finally:
        if cursor:
            cursor.close()
        connection.close()


def remove_document(document_id, delete_physical_file=False):
    """
    Deletes a document record from MySQL and optionally deletes the physical file
    from disk safely.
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

        cursor.execute("DELETE FROM documents WHERE document_id = %s", (document_id,))
        connection.commit()

        log_activity(
            doc["file_name"],
            "DELETED",
            "Deleted with physical file" if delete_physical_file else "Deleted record only",
        )

        file_msg = "Database record deleted."
        if delete_physical_file:
            target = Path(doc["file_path"])
            if target.exists() and target.is_file():
                try:
                    target.unlink()
                    file_msg = "Database record and physical file deleted."
                except OSError as file_err:
                    file_msg = f"Database record deleted, but physical file could not be removed: {file_err}"
            else:
                file_msg = "Database record deleted (physical file was already missing)."

        return True, file_msg

    except Error as e:
        connection.rollback()
        return False, f"Error deleting document: {e}"

    finally:
        if cursor:
            cursor.close()
        connection.close()


def search_documents(keyword="", category="All", file_type="All", tag="", upload_date=""):
    """
    Searches and filters documents using parameterized SQL conditions:
    - keyword: matches file_name OR description
    - category: exact category match (unless 'All')
    - file_type: exact file_type match (unless 'All')
    - tag: partial tag match in tags column
    - upload_date: exact YYYY-MM-DD date match on date_added
    Returns (results_list, error_message_or_None).
    """
    keyword = keyword.strip()
    category = category.strip()
    file_type = file_type.strip()
    tag = tag.strip()
    upload_date = upload_date.strip()

    if upload_date:
        try:
            datetime.strptime(upload_date, "%Y-%m-%d")
        except ValueError:
            return [], "Invalid Upload Date format. Please use YYYY-MM-DD (e.g., 2026-12-08)."

    connection = connect_database()
    if connection is None:
        return [], "Could not connect to the database."

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        conditions = []
        params = []

        if keyword:
            conditions.append("(LOWER(file_name) LIKE LOWER(%s) OR LOWER(COALESCE(description, '')) LIKE LOWER(%s))")
            like_kw = f"%{keyword}%"
            params.extend([like_kw, like_kw])

        if category and category != "All":
            conditions.append("category = %s")
            params.append(category)

        if file_type and file_type != "All":
            conditions.append("UPPER(file_type) = UPPER(%s)")
            params.append(file_type)

        if tag:
            conditions.append("LOWER(COALESCE(tags, '')) LIKE LOWER(%s)")
            params.append(f"%{tag}%")

        if upload_date:
            conditions.append("DATE(date_added) = %s")
            params.append(upload_date)

        query = "SELECT * FROM documents"
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY document_id DESC"

        cursor.execute(query, tuple(params))
        return cursor.fetchall(), None

    except Error as e:
        return [], f"Search query failed: {e}"

    finally:
        if cursor:
            cursor.close()
        connection.close()

        