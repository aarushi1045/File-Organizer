from mysql.connector import Error
from backend.database import connect_database


def get_dashboard_data():
    """
    Fetches all summary metrics and recent document lists for the Dashboard.
    Returns a dictionary containing counts and lists.
    """
    data = {
        "total_documents": 0,
        "total_categories": 0,
        "total_favorites": 0,
        "by_file_type": [],
        "recently_added": [],
        "recently_accessed": [],
    }

    connection = connect_database()
    if connection is None:
        return data

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)

        # 1. Total documents count
        cursor.execute("SELECT COUNT(*) AS total FROM documents")
        row = cursor.fetchone()
        data["total_documents"] = row["total"] if row else 0

        # 2. Total categories count
        cursor.execute("SELECT COUNT(*) AS total FROM categories")
        row = cursor.fetchone()
        data["total_categories"] = row["total"] if row else 0

        # 3. Total favorites count
        cursor.execute("SELECT COUNT(*) AS total FROM documents WHERE is_favorite = 1")
        row = cursor.fetchone()
        data["total_favorites"] = row["total"] if row else 0

        # 4. Document counts grouped by file type
        cursor.execute("""
            SELECT
                COALESCE(NULLIF(UPPER(file_type), ''), 'UNKNOWN') AS file_type,
                COUNT(*) AS doc_count
            FROM documents
            GROUP BY file_type
            ORDER BY doc_count DESC, file_type ASC
        """)
        data["by_file_type"] = cursor.fetchall()

        # 5. Top 5 Recently Added documents
        cursor.execute("""
            SELECT document_id, file_name, file_type, category, date_added
            FROM documents
            ORDER BY date_added DESC, document_id DESC
            LIMIT 5
        """)
        data["recently_added"] = cursor.fetchall()

        # 6. Top 5 Recently Accessed documents
        cursor.execute("""
            SELECT document_id, file_name, file_type, category, last_accessed
            FROM documents
            WHERE last_accessed IS NOT NULL
            ORDER BY last_accessed DESC
            LIMIT 5
        """)
        data["recently_accessed"] = cursor.fetchall()

        return data

    except Error as e:
        print("Error loading dashboard data:", e)
        return data

    finally:
        if cursor:
            cursor.close()
        connection.close()