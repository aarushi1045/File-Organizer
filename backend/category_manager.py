import os
import shutil
from pathlib import Path
from mysql.connector import Error
from backend.database import connect_database
from backend.activity_logger import log_activity
from config import DEFAULT_STORAGE_DIR, DEFAULT_CATEGORIES


def _get_storage_root(cursor):
    """Fetches the active storage folder path from app_settings."""
    cursor.execute(
        "SELECT setting_value FROM app_settings WHERE setting_key = %s",
        ("storage_folder",),
    )
    row = cursor.fetchone()
    if row:
        return row["setting_value"] if isinstance(row, dict) else row[0]
    return DEFAULT_STORAGE_DIR


def _resolve_unique_destination(dest_folder, file_name):
    """Avoids overwriting existing files by appending _1, _2, etc. if needed."""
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


def get_all_categories():
    """
    Returns all categories along with how many documents belong to each category.
    """
    connection = connect_database()
    if connection is None:
        return []

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        query = """
        SELECT
            c.category_id,
            c.category_name,
            c.folder_path,
            c.created_at,
            COUNT(d.document_id) AS doc_count
        FROM categories c
        LEFT JOIN documents d ON c.category_name = d.category
        GROUP BY c.category_id, c.category_name, c.folder_path, c.created_at
        ORDER BY c.category_id ASC
        """
        cursor.execute(query)
        return cursor.fetchall()

    except Error as e:
        print("Error fetching categories:", e)
        return []

    finally:
        if cursor:
            cursor.close()
        connection.close()


def create_category(category_name):
    """
    Creates a new category in MySQL and creates its matching folder on disk.
    Returns (success: bool, message: str).
    """
    clean_name = category_name.strip()
    if not clean_name:
        return False, "Category name cannot be empty."

    invalid_chars = '<>:"/\\|?*'
    if any(ch in clean_name for ch in invalid_chars):
        return False, f"Category name cannot contain any of: {invalid_chars}"

    connection = connect_database()
    if connection is None:
        return False, "Could not connect to the database."

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT category_id FROM categories WHERE LOWER(category_name) = LOWER(%s)",
            (clean_name,),
        )
        if cursor.fetchone():
            return False, f"Category '{clean_name}' already exists."

        storage_root = Path(_get_storage_root(cursor))
        new_folder = storage_root / clean_name
        new_folder.mkdir(parents=True, exist_ok=True)

        cursor.execute(
            """
            INSERT INTO categories (category_name, folder_path)
            VALUES (%s, %s)
            """,
            (clean_name, str(new_folder)),
        )
        connection.commit()
        return True, f"Category '{clean_name}' created successfully!"

    except (Error, OSError) as e:
        connection.rollback()
        return False, f"Failed to create category: {e}"

    finally:
        if cursor:
            cursor.close()
        connection.close()


def rename_category(category_id, new_name):
    """
    Renames an existing custom category, renames its folder on disk,
    and updates all matching documents in MySQL.
    Returns (success: bool, message: str).
    """
    clean_new = new_name.strip()
    if not clean_new:
        return False, "New category name cannot be empty."

    invalid_chars = '<>:"/\\|?*'
    if any(ch in clean_new for ch in invalid_chars):
        return False, f"Category name cannot contain any of: {invalid_chars}"

    connection = connect_database()
    if connection is None:
        return False, "Could not connect to the database."

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT category_id, category_name, folder_path FROM categories WHERE category_id = %s",
            (category_id,),
        )
        existing = cursor.fetchone()
        if not existing:
            return False, "Selected category was not found."

        old_name = existing["category_name"]
        if old_name == clean_new:
            return False, "New name is identical to the current category name."

        cursor.execute(
            """
            SELECT category_id FROM categories
            WHERE LOWER(category_name) = LOWER(%s) AND category_id != %s
            """,
            (clean_new, category_id),
        )
        if cursor.fetchone():
            return False, f"Another category named '{clean_new}' already exists."

        old_folder = Path(existing["folder_path"])
        new_folder = old_folder.parent / clean_new

        if old_folder.exists() and not new_folder.exists():
            old_folder.rename(new_folder)
        else:
            new_folder.mkdir(parents=True, exist_ok=True)

        cursor.execute(
            """
            UPDATE categories
            SET category_name = %s, folder_path = %s
            WHERE category_id = %s
            """,
            (clean_new, str(new_folder), category_id),
        )

        cursor.execute(
            "SELECT document_id, file_path FROM documents WHERE category = %s",
            (old_name,),
        )
        docs = cursor.fetchall()
        old_prefix = str(old_folder)
        new_prefix = str(new_folder)

        for doc in docs:
            updated_path = doc["file_path"]
            if updated_path.startswith(old_prefix):
                updated_path = new_prefix + updated_path[len(old_prefix):]

            cursor.execute(
                """
                UPDATE documents
                SET category = %s, file_path = %s
                WHERE document_id = %s
                """,
                (clean_new, updated_path, doc["document_id"]),
            )

        connection.commit()
        return True, f"Renamed '{old_name}' to '{clean_new}' successfully!"

    except (Error, OSError) as e:
        connection.rollback()
        return False, f"Error renaming category: {e}"

    finally:
        if cursor:
            cursor.close()
        connection.close()


def delete_category(category_id):
    """
    Deletes a non-default category and reassigns any of its documents to 'Others'.
    Returns (success: bool, message: str).
    """
    connection = connect_database()
    if connection is None:
        return False, "Could not connect to the database."

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT category_id, category_name, folder_path FROM categories WHERE category_id = %s",
            (category_id,),
        )
        cat = cursor.fetchone()
        if not cat:
            return False, "Category not found."

        cat_name = cat["category_name"]
        if cat_name in DEFAULT_CATEGORIES:
            return False, f"'{cat_name}' is a built-in default category and cannot be deleted."

        cursor.execute(
            "SELECT folder_path FROM categories WHERE category_name = %s",
            ("Others",),
        )
        others_row = cursor.fetchone()
        others_folder = Path(others_row["folder_path"]) if others_row else Path(DEFAULT_STORAGE_DIR) / "Others"
        others_folder.mkdir(parents=True, exist_ok=True)

        cursor.execute(
            "SELECT document_id, file_name, file_path FROM documents WHERE category = %s",
            (cat_name,),
        )
        docs = cursor.fetchall()

        for doc in docs:
            current_path = Path(doc["file_path"])
            new_path_str = doc["file_path"]

            if current_path.exists() and str(current_path.parent) == cat["folder_path"]:
                dest_path = _resolve_unique_destination(others_folder, current_path.name)
                shutil.move(str(current_path), str(dest_path))
                new_path_str = str(dest_path)

            cursor.execute(
                """
                UPDATE documents
                SET category = %s, file_path = %s
                WHERE document_id = %s
                """,
                ("Others", new_path_str, doc["document_id"]),
            )

        cursor.execute("DELETE FROM categories WHERE category_id = %s", (category_id,))
        connection.commit()

        old_folder = Path(cat["folder_path"])
        if old_folder.exists() and not any(old_folder.iterdir()):
            old_folder.rmdir()

        return True, f"Category '{cat_name}' deleted. Any documents were moved to 'Others'."

    except (Error, OSError) as e:
        connection.rollback()
        return False, f"Error deleting category: {e}"

    finally:
        if cursor:
            cursor.close()
        connection.close()


def get_documents_by_category(category_name):
    """Fetches all documents assigned to a specific category."""
    connection = connect_database()
    if connection is None:
        return []

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT document_id, file_name, file_type, file_size, category, file_path, date_added
            FROM documents
            WHERE category = %s
            ORDER BY document_id DESC
            """,
            (category_name,),
        )
        return cursor.fetchall()

    except Error as e:
        print("Error fetching category documents:", e)
        return []

    finally:
        if cursor:
            cursor.close()
        connection.close()


def move_document_to_category(document_id, target_category_name):
    """
    Moves a document to another category, moving the physical file into the
    target category folder if it resides inside managed storage.
    Returns (success: bool, message: str).
    """
    connection = connect_database()
    if connection is None:
        return False, "Could not connect to the database."

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT document_id, file_name, file_path, category FROM documents WHERE document_id = %s",
            (document_id,),
        )
        doc = cursor.fetchone()
        if not doc:
            return False, "Document not found."

        if doc["category"] == target_category_name:
            return False, f"Document is already in '{target_category_name}'."

        cursor.execute(
            "SELECT folder_path FROM categories WHERE category_name = %s",
            (target_category_name,),
        )
        target_cat = cursor.fetchone()
        if not target_cat:
            return False, f"Target category '{target_category_name}' does not exist."

        target_folder = Path(target_cat["folder_path"])
        target_folder.mkdir(parents=True, exist_ok=True)

        storage_root = Path(_get_storage_root(cursor))
        current_path = Path(doc["file_path"])
        new_path_str = doc["file_path"]

        if current_path.exists():
            try:
                is_managed = storage_root.resolve() in current_path.resolve().parents
            except OSError:
                is_managed = False

            if is_managed:
                dest_path = _resolve_unique_destination(target_folder, current_path.name)
                shutil.move(str(current_path), str(dest_path))
                new_path_str = str(dest_path)

        cursor.execute(
            """
            UPDATE documents
            SET category = %s, file_path = %s
            WHERE document_id = %s
            """,
            (target_category_name, new_path_str, document_id),
        )
        connection.commit()

        log_activity(doc["file_name"], "MOVED", f"Moved to category '{target_category_name}'")

        return True, f"Moved '{doc['file_name']}' to '{target_category_name}'."

    except (Error, OSError) as e:
        connection.rollback()
        return False, f"Error moving document: {e}"

    finally:
        if cursor:
            cursor.close()
        connection.close()