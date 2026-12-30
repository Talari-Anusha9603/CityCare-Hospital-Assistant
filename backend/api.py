"""HTTP API for the React frontend."""
import socket
from functools import lru_cache
from typing import Literal
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import chatbot
from hospital_mcp import server as hospital

app = FastAPI(title="CityCare API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=4000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    history: list[Message] = Field(default_factory=list, max_length=50)


@lru_cache
def get_bot():
    return chatbot.HospitalChatbot()


def data(name):
    try:
        return hospital.section(name)
    except (OSError, ValueError) as error:
        raise HTTPException(503, "Hospital data is unavailable.") from error


@app.get("/api/health")
def health():
    url = urlparse(chatbot.MCP_SERVER_URL)
    try:
        socket.create_connection((url.hostname, url.port or 80), timeout=1).close()
        mcp_up = True
    except OSError:
        mcp_up = False
    key = bool(chatbot.GROQ_API_KEY)
    # Reports reachability and configuration; it does not call Groq.
    return {"api": True, "mcp_reachable": mcp_up, "groq_key_set": key}


@app.post("/api/chat")
def chat(request: ChatRequest):
    message = request.message.strip()
    if not message:
        raise HTTPException(422, "Please enter a question.")
    # Safety replies must work even when Groq or MCP is down.
    safety = chatbot.check_medical_safety(message)
    if safety:
        return {"response": safety, "success": True}
    try:
        history = [m.model_dump() for m in request.history]
        return {"response": get_bot().reply(message, history), "success": True}
    except (ValueError, chatbot.ChatbotUnavailable) as error:
        raise HTTPException(503, "The assistant is unavailable right now.") from error


@app.get("/api/departments")
def departments():
    return data("departments")


@app.get("/api/doctors")
def doctors():
    return data("doctors")


@app.get("/api/laboratory")
def laboratory():
    info = data("laboratory_information")
    info["available_tests"] = hospital.scrub(
        hospital.lab_tests_with_preparation(info.get("available_tests", []))
    )
    return info


@app.get("/api/hospital-info")
def hospital_info():
    keys = ["hospital_information", "opd_information", "medical_facilities",
            "insurance_information", "hospital_policies", "hospital_faqs"]
    return {key: data(key) for key in keys}
