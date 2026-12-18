from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

import db
import backend


app = FastAPI(title="Project ECHO API")


class AskRequest(BaseModel):
    question: str


@app.post("/ask")
def ask(request: AskRequest):
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="question is required")
    try:
        result = backend.answer_question(question)
        return {
            "status": "success",
            "question": result["question"],
            "answer": result["answer"],
            "sources": [source["name"] for source in result["sources"]],
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Unable to process the request.") from exc


@app.get("/profile")
def profile():
    try:
        result = db.get_profile()
        if not result:
            raise HTTPException(status_code=404, detail="Profile not found")
        return result
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Unable to retrieve profile.") from exc
