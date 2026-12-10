from pathlib import Path
import mysql.connector
from mysql.connector import Error
from config import DB_CONFIG, DEFAULT_STORAGE_DIR, DEFAULT_CATEGORIES


# ==================================================
# 1. DATABASE CONNECTIVITY
# ==================================================

def connect_database():
    try:
        connection = mysql.connector.connect(
            host=DB_CONFIG["host"],
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"],
            database=DB_CONFIG["database"],
        )

        if connection.is_connected():
            return connection

    except Error as e:
        print("Database Connection Failed:", e)

    return None


# ==================================================
# 2. SAFE SCHEMA UPGRADE & INITIALIZATION
# ==================================================

def _column_exists(cursor, table_name, column_name):
    """Helper function to check if a column already exists in a table."""
    query = """
    SELECT COUNT(*)
    FROM information_schema.COLUMNS
    WHERE TABLE_SCHEMA = %s
      AND TABLE_NAME = %s
      AND COLUMN_NAME = %s
    """
    cursor.execute(query, (DB_CONFIG["database"], table_name, column_name))
    return cursor.fetchone()[0] > 0


def setup_database():
    """
    Safely upgrades the existing file_organizer_db schema without
    removing or altering existing records in 'documents'.
    """
    connection = connect_database()
    if connection is None:
        return False

    cursor = None
    try:
        cursor = connection.cursor()

        # 1. Categories table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                category_id INT AUTO_INCREMENT PRIMARY KEY,
                category_name VARCHAR(100) NOT NULL UNIQUE,
                folder_path VARCHAR(700) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 2. Activity logs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS activity_logs (
                log_id INT AUTO_INCREMENT PRIMARY KEY,
                document_name VARCHAR(255) NOT NULL,
                activity_type VARCHAR(50) NOT NULL,
                details VARCHAR(255) DEFAULT '',
                activity_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 3. Safely add new columns to existing 'documents' table if missing
        columns_to_add = [
            ("description", "TEXT NULL"),
            ("tags", "VARCHAR(255) DEFAULT ''"),
            ("is_favorite", "TINYINT(1) NOT NULL DEFAULT 0"),
            ("last_accessed", "DATETIME NULL"),
        ]

        for col_name, col_definition in columns_to_add:
            if not _column_exists(cursor, "documents", col_name):
                cursor.execute(
                    f"ALTER TABLE documents ADD COLUMN {col_name} {col_definition}"
                )
                print(f"Added column '{col_name}' to documents table.")

        # 4. Create default storage folder and category subfolders on disk
        base_storage = Path(DEFAULT_STORAGE_DIR)
        base_storage.mkdir(parents=True, exist_ok=True)

        for cat_name in DEFAULT_CATEGORIES:
            cat_folder = base_storage / cat_name
            cat_folder.mkdir(parents=True, exist_ok=True)

            cursor.execute(
                """
                INSERT IGNORE INTO categories (category_name, folder_path)
                VALUES (%s, %s)
                """,
                (cat_name, str(cat_folder)),
            )

        connection.commit()
        print("Database schema upgraded and verified successfully!")
        return True

    except Error as e:
        print("Error during database setup:", e)
        connection.rollback()
        return False

    finally:
        if cursor:
            cursor.close()
        connection.close()


# ==================================================
# 3. INSERT - ADD DOCUMENT (Existing Function Preserved)
# ==================================================

def insert_document(file_name, file_path, file_type,
                    file_size, category, description="", tags=""):

    connection = connect_database()

    if connection is None:
        return False

    cursor = None

    try:
        cursor = connection.cursor()

        query = """
        INSERT INTO documents
        (file_name, file_path, file_type, file_size, category, description, tags)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """

        values = (
            file_name,
            file_path,
            file_type,
            file_size,
            category,
            description,
            tags,
        )

        cursor.execute(query, values)
        connection.commit()

        print("Document added successfully!")
        print("Document ID:", cursor.lastrowid)

        return True

    except Error as e:
        print("Error inserting document:", e)
        connection.rollback()
        return False

    finally:
        if cursor:
            cursor.close()

        connection.close()


# ==================================================
# 4. SELECT - DISPLAY ALL DOCUMENTS (Existing Function Preserved)
# ==================================================

def get_all_documents():

    connection = connect_database()

    if connection is None:
        return []

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        query = "SELECT * FROM documents ORDER BY document_id"

        cursor.execute(query)

        documents = cursor.fetchall()

        return documents

    except Error as e:
        print("Error fetching documents:", e)
        return []

    finally:
        if cursor:
            cursor.close()

        connection.close()


# ==================================================
# 5. UPDATE - MODIFY DOCUMENT (Existing Function Preserved)
# ==================================================

def update_document(document_id, file_name, category):

    connection = connect_database()

    if connection is None:
        return False

    cursor = None

    try:
        cursor = connection.cursor()

        query = """
        UPDATE documents
        SET file_name = %s,
            category = %s
        WHERE document_id = %s
        """

        values = (file_name, category, document_id)

        cursor.execute(query, values)
        connection.commit()

        if cursor.rowcount > 0:
            print("Document updated successfully!")
            return True

        else:
            print("Document not found or no changes made.")
            return False

    except Error as e:
        print("Error updating document:", e)
        connection.rollback()
        return False

    finally:
        if cursor:
            cursor.close()

        connection.close()


# ==================================================
# 6. DELETE - REMOVE DOCUMENT RECORD (Existing Function Preserved)
# ==================================================

def delete_document(document_id):

    connection = connect_database()

    if connection is None:
        return False

    cursor = None

    try:
        cursor = connection.cursor()

        query = """
        DELETE FROM documents
        WHERE document_id = %s
        """

        cursor.execute(query, (document_id,))
        connection.commit()

        if cursor.rowcount > 0:
            print("Document record deleted successfully!")
            return True

        else:
            print("Document not found.")
            return False

    except Error as e:
        print("Error deleting document:", e)
        connection.rollback()
        return False

    finally:
        if cursor:
            cursor.close()

        connection.close()


# ==================================================
# 7. MAIN PROGRAM - CONNECTION & SCHEMA SETUP TEST
# ==================================================

if __name__ == "__main__":

    print("\n===== DATABASE CONNECTION & SCHEMA SETUP TEST =====")

    if setup_database():
        print("Setup Test Successful!")
    else:
        print("Setup Test Failed!")