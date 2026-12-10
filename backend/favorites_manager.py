from mysql.connector import Error
from backend.database import connect_database


def toggle_favorite(document_id):
    """
    Toggles is_favorite between 0 and 1 for the specified document.
    Returns (success: bool, new_state: bool, message: str).
    """
    connection = connect_database()
    if connection is None:
        return False, False, "Could not connect to the database."

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT file_name, is_favorite FROM documents WHERE document_id = %s",
            (document_id,),
        )
        doc = cursor.fetchone()
        if not doc:
            return False, False, "Document record not found."

        new_val = 0 if doc["is_favorite"] else 1
        cursor.execute(
            "UPDATE documents SET is_favorite = %s WHERE document_id = %s",
            (new_val, document_id),
        )
        connection.commit()

        state_label = "added to Favorites" if new_val == 1 else "removed from Favorites"
        return True, bool(new_val), f"'{doc['file_name']}' {state_label}."

    except Error as e:
        connection.rollback()
        return False, False, f"Error updating favorite status: {e}"

    finally:
        if cursor:
            cursor.close()
        connection.close()


def get_favorite_documents():
    """Returns all documents marked as favorite (is_favorite = 1)."""
    connection = connect_database()
    if connection is None:
        return []

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT document_id, file_name, file_type, file_size, category, file_path, date_added
            FROM documents
            WHERE is_favorite = 1
            ORDER BY file_name ASC
        """)
        return cursor.fetchall()

    except Error as e:
        print("Error fetching favorite documents:", e)
        return []

    finally:
        if cursor:
            cursor.close()
        connection.close()


def get_recently_accessed_documents(limit=25):
    """Returns documents that have been opened, ordered by most recent access."""
    connection = connect_database()
    if connection is None:
        return []

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT document_id, file_name, file_type, category, file_path, last_accessed, is_favorite
            FROM documents
            WHERE last_accessed IS NOT NULL
            ORDER BY last_accessed DESC
            LIMIT %s
            """,
            (limit,),
        )
        return cursor.fetchall()

    except Error as e:
        print("Error fetching recently accessed documents:", e)
        return []

    finally:
        if cursor:
            cursor.close()
        connection.close()


def clear_recent_history():
    """Resets last_accessed to NULL for all documents without deleting any files or records."""
    connection = connect_database()
    if connection is None:
        return False, "Could not connect to the database."

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute("UPDATE documents SET last_accessed = NULL")
        connection.commit()
        return True, "Recently accessed history cleared."

    except Error as e:
        connection.rollback()
        return False, f"Error clearing history: {e}"

    finally:
        if cursor:
            cursor.close()
        connection.close()