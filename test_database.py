
from backend.database import (
    insert_document,
    get_all_documents,
    update_document,
    delete_document
)


# ==================================================
# 1. INSERT OPERATION
# ==================================================

print("\n========== INSERT OPERATION ==========")

insert_document(
    "CRUD_Test_Resume.pdf",
    "C:/FileOrganizer_Test/CRUD_Test_Resume.pdf",
    "PDF",
    250000,
    "Documents"
)


# ==================================================
# 2. SELECT OPERATION
# ==================================================

print("\n========== SELECT OPERATION ==========")

documents = get_all_documents()

for document in documents:

    print("\nDocument ID:", document["document_id"])
    print("File Name:", document["file_name"])
    print("File Path:", document["file_path"])
    print("File Type:", document["file_type"])
    print("File Size:", document["file_size"])
    print("Category:", document["category"])
    print("Date Added:", document["date_added"])


# ==================================================
# FIND THE TEST DOCUMENT
# ==================================================

test_document = None

for document in documents:

    if document["file_path"] == "C:/FileOrganizer_Test/CRUD_Test_Resume.pdf":

        test_document = document
        break


# ==================================================
# 3. UPDATE OPERATION
# ==================================================

if test_document:

    document_id = test_document["document_id"]

    print("\n========== UPDATE OPERATION ==========")

    update_document(
        document_id,
        "Updated_Resume.pdf",
        "Important Documents"
    )


    # ==================================================
    # 4. DELETE OPERATION
    # ==================================================

    print("\n========== DELETE OPERATION ==========")

    delete_document(document_id)

else:

    print("\nTest document not found.")


# ==================================================
# 5. FINAL VERIFICATION
# ==================================================

print("\n========== FINAL VERIFICATION ==========")

final_documents = get_all_documents()

for document in final_documents:

    print(
        document["document_id"],
        document["file_name"],
        document["category"]
    )

print("\nCRUD Testing Completed!")
