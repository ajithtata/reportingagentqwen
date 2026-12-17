from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import requests
import ssl
import traceback
import os
from dotenv import load_dotenv
from qwen_dax_service import generate_dax

#from gemini_dax_service import generate_dax
from python_api_service import execute_dax

app = FastAPI()

class Question(BaseModel):
    question: str

@app.post("/ask")
def ask(question: Question):
    try:
        print(question.question)

        dax_query = generate_dax(question.question)
        powerbi_results = execute_dax(dax_query)
        print(powerbi_results)
        return {
            "success": "true",
            "question": question.question,
            "dax": dax_query,
            "results": powerbi_results
        }

    except Exception as e:
        traceback.print_exc()

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
    
# Main Run
if __name__ == "__main__":

    while True:
        user_query = input("\nEnter your query (or type 'exit'): ")

        if user_query.lower() == "exit":
            break

        result = generate_dax(user_query)
        print("\n Generated DAX:\n")
        print(result)