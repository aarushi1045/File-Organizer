from mysql.connector import Error
from backend.database import connect_database


def log_activity(document_name, activity_type, details=""):
    """
    Records a lightweight activity event in the 'activity_logs' table.
    activity_type examples: 'ADDED', 'UPDATED', 'DELETED', 'OPENED', 'MOVED'
    """
    connection = connect_database()
    if connection is None:
        return False

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO activity_logs (document_name, activity_type, details)
            VALUES (%s, %s, %s)
            """,
            (document_name.strip(), activity_type.strip().upper(), details.strip()),
        )
        connection.commit()
        return True

    except Error as e:
        print("Error logging activity:", e)
        connection.rollback()
        return False

    finally:
        if cursor:
            cursor.close()
        connection.close()


def get_activity_logs(activity_type="All", limit=200):
    """
    Fetches activity logs ordered from newest to oldest.
    Optionally filters by activity_type ('ADDED', 'UPDATED', 'DELETED', 'OPENED', 'MOVED').
    """
    connection = connect_database()
    if connection is None:
        return []

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        if activity_type and activity_type != "All":
            cursor.execute(
                """
                SELECT log_id, document_name, activity_type, details, activity_time
                FROM activity_logs
                WHERE UPPER(activity_type) = UPPER(%s)
                ORDER BY activity_time DESC, log_id DESC
                LIMIT %s
                """,
                (activity_type, limit),
            )
        else:
            cursor.execute(
                """
                SELECT log_id, document_name, activity_type, details, activity_time
                FROM activity_logs
                ORDER BY activity_time DESC, log_id DESC
                LIMIT %s
                """,
                (limit,),
            )
        return cursor.fetchall()

    except Error as e:
        print("Error fetching activity logs:", e)
        return []

    finally:
        if cursor:
            cursor.close()
        connection.close()


def clear_activity_logs():
    """Deletes all records from activity_logs."""
    connection = connect_database()
    if connection is None:
        return False, "Could not connect to the database."

    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM activity_logs")
        connection.commit()
        return True, "Activity logs cleared successfully."

    except Error as e:
        connection.rollback()
        return False, f"Error clearing activity logs: {e}"

    finally:
        if cursor:
            cursor.close()
        connection.close()