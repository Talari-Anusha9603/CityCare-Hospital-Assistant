from fastapi.testclient import TestClient

import chatbot
from backend.api import app
from hospital_mcp import server

client = TestClient(app)


def test_data_endpoints_hide_fictional_numbers():
    for path in ["departments", "doctors", "laboratory", "hospital-info"]:
        response = client.get(f"/api/{path}")
        assert response.status_code == 200
        assert "00000-" not in response.text


def test_safety_filter():
    check = chatbot.check_medical_safety
    for text in ["I am bleeding heavily", "My chest hurts badly", "I took too many pills",
                 "My father collapsed", "I have chest pain, which doctor?", "I want to die"]:
        assert check(text), text
    for text in ["Do you have a chest pain clinic?", "Which doctor handles stroke follow-ups?"]:
        assert not check(text), text


def test_chat_validation_and_history():
    bad = {"message": "hi", "history": [{"role": "system", "content": "x"}]}
    assert client.post("/api/chat", json=bad).status_code == 422
    assert client.post("/api/chat", json={"message": "  "}).status_code == 422


def test_chat_reports_outage(monkeypatch):
    monkeypatch.setattr(chatbot, "GROQ_API_KEY", "test-key")
    monkeypatch.setattr(chatbot, "MCP_SERVER_URL", "http://127.0.0.1:9/mcp")
    assert client.post("/api/chat", json={"message": "OPD timings?"}).status_code == 503


def test_lab_search():
    assert len(server.search_lab_tests("")["tests"]) == 17
    assert server.search_lab_tests("lipid")["tests"][0]["preparation"]


def test_unsupported_names_and_prices_are_rejected():
    facts = ['{"name": "Dr. Manjunath Hebbalkar", "amount": 500}']
    ok = chatbot.is_supported
    assert ok("Dr. Manjunath charges ₹500.", facts, "fees?")
    assert not ok("Dr. Sharma is available.", facts, "fees?")
    assert not ok("The fee is INR 900.", facts, "fees?")
