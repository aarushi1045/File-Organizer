import os

from backend.database import (
    insert_document,
    get_all_documents,
    update_document,
    delete_document
)


# ADD DOCUMENT
def add_document(file_path, category):

    if not os.path.isfile(file_path):
        print("File does not exist.")
        return False

    file_name = os.path.basename(file_path)

    file_type = os.path.splitext(file_name)[1].replace(".", "").upper()

    file_size = os.path.getsize(file_path)

    return insert_document(
        file_name,
        file_path,
        file_type,
        file_size,
        category
    )


# DISPLAY ALL DOCUMENTS
def display_documents():

    documents = get_all_documents()

    if not documents:
        print("No documents found.")
        return

    for document in documents:

        print("\n----------------------------")
        print("Document ID:", document["document_id"])
        print("File Name:", document["file_name"])
        print("File Type:", document["file_type"])
        print("File Size:", document["file_size"], "bytes")
        print("Category:", document["category"])
        print("File Path:", document["file_path"])
        print("Date Added:", document["date_added"])


# UPDATE DOCUMENT
def modify_document(document_id, file_name, category):

    return update_document(
        document_id,
        file_name,
        category
    )


# DELETE DOCUMENT
def remove_document(document_id):

    return delete_document(document_id)