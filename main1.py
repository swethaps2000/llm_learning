import os
from io import BytesIO
from pyexpat import model
from click import prompt
from dotenv import load_dotenv
from PIL import Image
import google.generativeai as genai
from pymongo import MongoClient
import subprocess
import sys,json
import datetime

# Load environment variables
load_dotenv()
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))


mongo_url = "mongodb://localhost:27017/"
db_name = "students"
collection_names = ["Book", "User"]

run_id = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")


def describe_image(image_path):
    try:
        # Read and open the image file
        image = Image.open(image_path)

#         desc = '''You are given an ER diagram. Analyze it and output the MongoDB data model specification in structured JSON.

# The JSON must strictly follow this structure:

# {
#   "collections": [
#     {
#       "name": "CollectionName",
#       "fields": [
#         {
#           "name": "fieldName",
#           "type": "string|number|boolean|date|array|object",
#           "required": true/false,
#           "unique": true/false,
#           "default": "value_if_any"
#         }
#       ],
#       "indexes": ["fieldName_if_any"],
#       "references": [
#         {"field": "fieldName", "refersTo": "OtherCollection._id"}
#       ]
#     }
#   ]
# }


# Instructions:
# - Treat entities as collections.
# - Use the **exact entity name from the ER diagram** for collection names. Do not pluralize or change casing.
# - Treat attributes as fields inside collections.
# - Always include type, required, unique, and default if known (otherwise assume).
# - Use "references" only if a field points to another collection's _id.
# - If a relationship suggests embedding, represent the embedded structure inside "fields" as "type": "object" or "array".
# - Do not output explanations — return valid JSON only.
# - If something is uncertain, make a reasonable assumption and include "assumption": true in that field object.
# '''

        desc = '''You are given an ER diagram. Analyze it and output the MongoDB data model specification in structured JSON.

        The JSON must strictly follow this structure:

        {
        "collections": [
            {
            "name": "CollectionName",
            "fields": [
                {
                "name": "fieldName",
                "type": "string|number|boolean|date|array|object",
                "required": true/false,
                "unique": true/false,
                "default": "value_if_any",
                "fields": [ ... ] OR "items": { "fields": [ ... ] }   # for nested object/array
                }
            ],
            "indexes": ["fieldName_if_any"],
            "references": [
                {"field": "fieldName", "refersTo": "OtherCollection._id"}
            ]
            }
        ]
        }

        Instructions:
        - Treat entities as collections.
        - Use the exact entity name from the ER diagram (do not pluralize or change casing).
        - For nested objects, represent their attributes under `"fields": [ ... ]`.
        - For arrays, represent their structure under `"items": { "fields": [ ... ] }`.
        - Always include "type", "required", "unique", and "default" (default can be null if not known).
        - Do not output explanations — return valid JSON only.
        - If something is uncertain, make a reasonable assumption and include "assumption": true.
        '''


        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content([image, desc])
        description = response.text
        
        datamodel_json = json.loads(description.replace("```json", "").replace("```", "").strip())
        if run_id not in os.listdir("output"):
            os.mkdir(f"output/{run_id}")
        with open(f"output/{run_id}/data_model.json", "w") as f:
            json.dump(datamodel_json, f, indent=4)
        
        
        
        # generate code for db inspection
        prompt = f'''

You are given a MongoDB data model specification and a MongoDB connection URL. 

Your task is to generate Python code that:
1. Connects to the MongoDB instance using the provided URL.
2. Accepts command-line arguments:
   - sys.argv[1] = MONGO_URL
   - sys.argv[2] = Database name
3. Parse the provided data_model JSON (do not hardcode collection names).
4. For each collection in the specification:
   - Verify the collection exists.
   - For each field, check if it exists in documents.
   - Validate field type (string, number, boolean, date, object, array).
   - Check if required fields are always present.
   - Check if unique fields are unique across documents.
   - Check if default values are applied when field is missing.
5. For each "references" entry in the data model:
   - Verify that the referenced field exists in the target collection.
   - Verify that each value in the referencing field actually exists in the target collection (i.e., foreign key consistency).
   - Report missing or invalid references.
6. Print a report of all mismatches, violations, or broken references.
7. Create detailed excel report of findings with columns: Collection, Field, Issue, DocumentID, Details.
8. Store the excel report as "validation_report.xlsx" in the output/{run_id}/ directory.

### Important:
- Use pymongo for database connection and queries.
- The code should run standalone and accept two inputs:
  - MONGO_URL = "{mongo_url}"
  - Database name = "{db_name}"
  - data_model = """{description}"""
- Parse data_model with json.loads.
- The code should be production-ready, readable, and cover edge cases.


Now generate the full Python script.'''
        response2 = model.generate_content(prompt)
        print("_______response2", response2.text)
        code = response2.text.replace("```python", "").replace("```json", "").replace("```", "")
        # with open("sample1.py", "w") as f:
        #     f.write(code)
        with open(f"output/{run_id}/sample1.py", "w") as f:
            f.write(code)

        sample1_output = None
        if description:
            result = subprocess.run(
                [sys.executable, f"output/{run_id}/sample1.py", mongo_url, db_name],
                capture_output=True,
                text=True,
                timeout=10 
            )
            sample1_output = result.stdout.strip() 

        return {
            "description": description,
            "sample1_output": sample1_output
        }

    except subprocess.TimeoutExpired:
        print("Error: sample1.py execution timed out")
        return None
    except Exception as e:
        print(f"Error: {str(e)}")
        return None

if __name__ == "__main__":
    # Add your image path here
    image_path = "student_er.png"  # Replace with your actual image path
    
    if not os.path.exists(image_path):
        print(f"Error: Image file '{image_path}' not found!")
        sys.exit(1)
    
    print("Processing image...")
    result = describe_image(image_path)
    
    if result:
        print("\n" + "="*50)
        print("DESCRIPTION:")
        print("="*50)
        print(result["description"])
        
        if result["sample1_output"]:
            print("\n" + "="*50)
            print("SAMPLE1 OUTPUT:")
            print("="*50)
            print(result["sample1_output"])
    else:
        print("Failed to process image.")