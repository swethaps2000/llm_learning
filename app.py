
# import os
# from io import BytesIO
# from pyexpat import model
# from click import prompt
# from fastapi import FastAPI, File, UploadFile, HTTPException
# from fastapi.responses import JSONResponse
# from dotenv import load_dotenv
# from PIL import Image
# import google.generativeai as genai
# from pymongo import MongoClient
# import subprocess
# import sys

# load_dotenv()
# genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

# mongo_client = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017/"))

# mongo_url ="mongodb://localhost:27017/"

# db_name ="books_db"
# collection_names = ["Book", "User"]
# db = mongo_client["image_descriptions"]
# collection = db["images"]

# app = FastAPI(title="Image → Description API")


# @app.post("/describe-image/")
# async def describe_image(file: UploadFile = File(...)):
#     try:
#         contents = await file.read()
#         image = Image.open(BytesIO(contents))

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
# - Treat attributes as fields inside collections.
# - Always include type, required, unique, and default if known (otherwise assume).
# - Use "references" only if a field points to another collection’s _id.
# - If a relationship suggests embedding, represent the embedded structure inside "fields" as "type": "object" or "array".
# - Do not output explanations — return valid JSON only.
# - If something is uncertain, make a reasonable assumption and include "assumption": true in that field object.'''


#         model = genai.GenerativeModel("gemini-1.5-flash")
#         response = model.generate_content([image, desc])
#         # print("######response",response.text)
#         description = response.text
        
#         # generate code for db inspection
#         prompt = f'''

# You are given a MongoDB data model specification and a MongoDB connection URL. 

# Your task is to generate Python code that:
# 1. Connects to the MongoDB instance using the provided URL.
# 2. Accepts command-line arguments:
#    - sys.argv[1] = MONGO_URL
#    - sys.argv[2] = Database name
#    - sys.argv[3:] = List of collection names (e.g., Book User)
# 3. Parse the provided data_model JSON (do not hardcode collection names).
# 4. For each collection in the specification:
#    - Verify the collection exists.
#    - For each field, check if it exists in documents.
#    - Validate field type (string, number, boolean, date, object, array).
#    - Check if required fields are always present.
#    - Check if unique fields are unique across documents.
#    - Check if default values are applied when field is missing.
#    - Check that the 'id' field in each document follows the format "<CollectionName>_<number>", where <CollectionName> is the exact collection name (case-sensitive) such as "Book" or "User".Examples: "Book_123", "User_466".
#    - For references, verify that the referenced document id exists in the target collection.
# 5. Print a report of all mismatches or violations.
# 6. Create and save a detailed excel report of findings with columns: Collection, Field, Issue, DocumentID, Details.


# ### Important:
# - Use pymongo for database connection and queries.
# - The code should run standalone and accept two inputs:
#   - MONGO_URL = "{mongo_url}"
#   - Database name = "{db_name}"
#   - data_model = """{description}"""
# - Parse data_model with json.loads.
# - The code should be production-ready, readable, and cover edge cases.

# Now generate the full Python script.'''
#         response2 = model.generate_content(prompt)
#         print("_______response2",response2.text)
#         code = response2.text.replace("```python","").replace("```json","").replace("```","")
#         with open("sample1.py", "w") as f:
#             f.write(code)



#         sample1_output = None
#         if description:
#             result = subprocess.run(
#                  [sys.executable, "sample1.py", mongo_url, db_name, *collection_names],
#                 capture_output=True,
#                 text=True,
#                 timeout=10 
#             )
#             sample1_output = result.stdout.strip() 

#         return JSONResponse(content={
#             "description": description,
#             "sample1_output": sample1_output
#         })

#     except subprocess.TimeoutExpired:
#         raise HTTPException(status_code=500, detail="sample1.py execution timed out")
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))

# ////



import os
from io import BytesIO
from pyexpat import model
from click import prompt
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from PIL import Image
import google.generativeai as genai
from pymongo import MongoClient
import subprocess
import sys

load_dotenv()
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

mongo_client = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017/"))

mongo_url ="mongodb://localhost:27017/"

db_name ="books_db"
db = mongo_client["image_descriptions"]
collection = db["images"]

app = FastAPI(title="Image → Description API")


@app.post("/describe-image/")
async def describe_image(file: UploadFile = File(...)):
    try:
        contents = await file.read()
        image = Image.open(BytesIO(contents))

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
          "default": "value_if_any"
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
- Treat attributes as fields inside collections.
- Always include type, required, unique, and default if known (otherwise assume).
- Use "references" only if a field points to another collection’s _id.
- If a relationship suggests embedding, represent the embedded structure inside "fields" as "type": "object" or "array".
- Do not output explanations — return valid JSON only.
- If something is uncertain, make a reasonable assumption and include "assumption": true in that field object.'''


        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content([image, desc])
        # print("######response",response.text)
        description = response.text
        
        # generate code for db inspection
        prompt = f'''

You are given a MongoDB data model specification and a MongoDB connection URL. 

Your task is to generate Python code that:
1. Connects to the MongoDB instance using the provided URL.
2. For each collection in the specification:
   - Verify the collection exists.
   - For each field, check if it exists in documents.
   - Validate field type (string, number, boolean, date, object, array).
   - Check if required fields are always present.
   - Check if unique fields are unique across documents.
   - Check if default values are applied when field is missing.
   - For references, verify that the referenced document _id exists in the target collection.
3. Print a report of all mismatches or violations.
4. Create detailed excel report of findings with columns: Collection, Field, Issue, DocumentID, Details.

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
        print("_______response2",response2.text)
        code = response2.text.replace("```python","").replace("```json","").replace("```","")
        with open("sample1.py", "w") as f:
            f.write(code)



        sample1_output = None
        if description:
            result = subprocess.run(
                ["python", "sample1.py", description],
                capture_output=True,
                text=True,
                timeout=10 
            )
            sample1_output = result.stdout.strip() 

        return JSONResponse(content={
            "description": description,
            "sample1_output": sample1_output
        })

    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=500, detail="sample1.py execution timed out")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
