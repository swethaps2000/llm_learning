
import sys
import json
import pymongo
from pymongo import MongoClient
from datetime import datetime
import openpyxl
import os

def validate_data(MONGO_URL, db_name, data_model):
    """
    Validates MongoDB data against a given data model.
    """

    try:
        client = MongoClient(MONGO_URL)
        db = client[db_name]
        data_model = json.loads(data_model)
    except pymongo.errors.ConnectionFailure as e:
        print(f"Could not connect to MongoDB: {e}")
        return
    except json.JSONDecodeError as e:
        print(f"Invalid JSON data model: {e}")
        return

    report_data = []
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = f"output/{timestamp}"
    os.makedirs(output_dir, exist_ok=True)
    excel_filepath = os.path.join(output_dir, "validation_report.xlsx")


    for collection_spec in data_model["collections"]:
        collection_name = collection_spec["name"]
        collection = db[collection_name]

        if collection.count_documents({}) == 0:
            report_data.append([collection_name, "Collection", "Collection is empty", "", "No documents found"])
            continue

        try:
            if not collection.name:
                report_data.append([collection_name, "Collection", "Collection does not exist", "", "Collection not found in database."])
                continue
        except Exception as e:
            report_data.append([collection_name, "Collection", f"Error accessing collection: {e}", "", str(e)])
            continue

        for field_spec in collection_spec["fields"]:
            field_name = field_spec["name"]
            field_type = field_spec["type"]
            required = field_spec["required"]
            unique = field_spec["unique"]

            for doc in collection.find():
                doc_id = str(doc["_id"])

                if field_name not in doc:
                    if required:
                        report_data.append([collection_name, field_name, "Missing required field", doc_id, "Field is required but missing"])
                    else:
                        #check for default values if applicable (requires extension of data model)
                        continue
                else:
                    value = doc[field_name]
                    if field_type == "string":
                        if not isinstance(value, str):
                            report_data.append([collection_name, field_name, "Type mismatch", doc_id, f"Expected string, got {type(value)}"])
                    elif field_type == "number":
                        if not isinstance(value, (int, float)):
                            report_data.append([collection_name, field_name, "Type mismatch", doc_id, f"Expected number, got {type(value)}"])
                    elif field_type == "boolean":
                        if not isinstance(value, bool):
                            report_data.append([collection_name, field_name, "Type mismatch", doc_id, f"Expected boolean, got {type(value)}"])
                    elif field_type == "date":
                        try:
                            datetime.fromisoformat(str(value)) #Basic check, might need refinement
                        except ValueError:
                            report_data.append([collection_name, field_name, "Type mismatch", doc_id, f"Expected date, got {type(value)}"])
                    elif field_type == "object":
                        if not isinstance(value, dict):
                            report_data.append([collection_name, field_name, "Type mismatch", doc_id, f"Expected object, got {type(value)}"])
                        else:
                            #Nested object validation (recursive call would be ideal for deeper nesting)
                            pass
                    elif field_type == "array":
                        if not isinstance(value, list):
                            report_data.append([collection_name, field_name, "Type mismatch", doc_id, f"Expected array, got {type(value)}"])

            if unique:
                values = list(collection.distinct(field_name))
                if len(values) != collection.count_documents({}):
                    report_data.append([collection_name, field_name, "Uniqueness violation", "", "Duplicate values found"])

    #Create Excel report
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.append(["Collection", "Field", "Issue", "DocumentID", "Details"])
    for row in report_data:
        sheet.append(row)
    workbook.save(excel_filepath)
    print(f"Validation report saved to {excel_filepath}")
    client.close()

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python script.py <MONGO_URL> <Database_name>")
        sys.exit(1)

    MONGO_URL = sys.argv[1]
    db_name = sys.argv[2]
    data_model_json = """
    {
      "collections": [
        {
          "name": "Book",
          "fields": [
            {
              "name": "ISBN",
              "type": "string",
              "required": true,
              "unique": true
            },
            {
              "name": "Title",
              "type": "string",
              "required": true
            },
            {
              "name": "Author",
              "type": "object",
              "required": true,
              "fields": [
                {
                  "name": "FirstName",
                  "type": "string",
                  "required": true
                },
                {
                  "name": "LastName",
                  "type": "string",
                  "required": true
                }
              ]
            }
          ]
        },
        {
          "name": "User",
          "fields": [
            {
              "name": "CardNum",
              "type": "number",
              "required": true,
              "unique": true
            },
            {
              "name": "Name",
              "type": "string",
              "required": true
            },
            {
              "name": "Address",
              "type": "object",
              "required": true,
              "fields": [
                {
                  "name": "Street",
                  "type": "string",
                  "required": true
                },
                {
                  "name": "City",
                  "type": "string",
                  "required": true
                }
              ]
            },
            {
              "name": "BooksBorrowed",
              "type": "array",
              "required": false,
              "fields": [
                {
                  "name": "ISBN",
                  "type": "string",
                  "required": true
                },
                {
                  "name": "Title",
                  "type": "string",
                  "required": true
                },
                {
                  "name": "DueDate",
                  "type": "date",
                  "required": true
                }
              ]
            }
          ]
        }
      ]
    }
    """

    validate_data(MONGO_URL, db_name, data_model_json)
