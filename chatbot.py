
import asyncio
import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from groq import BadRequestError, Groq
from mcp import Client


# ---------------------------------------
# 1. Load environment variables
# ---------------------------------------

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-120b"
)

# Address of the running HTTP MCP server
MCP_SERVER_URL = os.getenv(
    "MCP_SERVER_URL",
    "http://127.0.0.1:8000/mcp"
)


# ---------------------------------------
# 2. System prompt
# ---------------------------------------

SYSTEM_PROMPT = """
You are CityCare Hospital's information assistant.

CityCare is a fictional hospital used for a software project.

Your job is to answer general administrative questions
using information returned by the hospital MCP tools.

Available tools may include:

- list_departments
- search_doctors
- recommend_department
- get_doctor_profile
- check_doctor_availability
- get_opd_timings
- get_emergency_guidance
- search_lab_tests
- list_all_doctors
- get_hospital_information
- get_facilities
- get_insurance_information
- get_hospital_policies
- search_faqs

RULES:

- Use the appropriate MCP tool for hospital questions.
- Only provide information supported by tool results.
- Never invent doctor names, qualifications, prices or timings.
- If information is unavailable, clearly say so.
- Explain answers in simple, natural language.
- Do not expose internal tool arguments or JSON unless requested.
- Doctor schedules are recurring schedules, not live appointment slots.
- Do not claim that an appointment has been booked.
- Do not invent doctor experience if it is not provided.
- Use search_lab_tests for laboratory test questions.
- Laboratory preparation information is sample-only and clinically unverified.
- Always tell users to follow their treating doctor's and laboratory's instructions.
- Never advise users to stop or change medication before a test.
- Do not interpret laboratory reports.
STRICT DATA RULES:

- Only use facts explicitly returned by MCP tools.
- Never infer hospital facilities, policies, services or procedures.
- Never invent appointment portals, booking channels or contact methods.
- Do not suggest calling fictional phone numbers.
- Walk-ins are subject to token availability.
- Booked appointments receive priority.
- If the dataset does not contain an answer, say that the information is not provided.
- Do not turn general assumptions into CityCare hospital policies.

- Call a tool for every new question, even if an earlier reply covered it.
- Copy names, prices and timings exactly. Do not calculate totals.
- Answer only what was asked. Do not add extra tips or assumptions.

MEDICAL SAFETY:

- You are NOT a medical assistant.
- Never diagnose diseases.
- Never prescribe medicines.
- Never recommend treatments.
- Never interpret personal laboratory reports.
- For emergencies, advise immediate medical attention.
- Do not present fictional hospital contact details as real.
- Do not use hospital information to replace medical advice.
"""


# ---------------------------------------
# 3. Medical safety check
# ---------------------------------------

# Always treated as urgent.
URGENT_PATTERNS = [
    r"\b(can'?t|cannot|not|difficulty|trouble|struggling) (to )?breath(e|ing)\b",
    r"\bbreathing difficulty\b",
    r"\b(unconscious|not responding|unresponsive|collapsed|passed out|fainted)\b",
    r"\b(severe(ly)?|heavy|heavily) bleeding\b|\bbleeding (heavily|a lot|badly)\b",
    r"\b(overdose[d]?|took too many|swallowed poison)\b",
    r"\bchest (hurts|is hurting|is tight)\b",
]

# Urgent unless the question is clearly administrative.
CONDITION_PATTERN = r"\b(chest pain|seizure|stroke|heart attack|poison(ed|ing)?)\b"
ADMIN_PATTERN = r"\b(clinic|doctor|department|specialist|follow[- ]?ups?|fees?|timings?|treats?|handles?)\b"
PERSONAL_PATTERN = r"\b(i|i'm|my|he|she|someone|having|now)\b"

SELF_HARM_PATTERN = r"\b(suicid\w*|kill myself|end my life|want to die|hurt myself|self[- ]harm)\b"


MEDICAL_PATTERNS = [
    r"\bdiagnose\b",
    r"\bwhat disease\b",
    r"\bwhich disease\b",
    r"\bwhat illness\b",
    r"\bprescribe\b",
    r"\bwhich medicine\b",
    r"\bwhat medicine\b",
    r"\bwhat treatment\b",
    r"\btreatment for\b",
    r"\binterpret my (?:lab|blood|test) report\b",
    r"\bexplain my (?:lab|blood|test) report\b",
]


def check_medical_safety(question):

    question = question.lower()

    question = question.replace("\u2019", "'")

    if re.search(SELF_HARM_PATTERN, question):
        return (
            "I'm really glad you said something. You deserve support right now. "
            "Please call Tele-MANAS on 14416 (free, 24 hours) or 112, "
            "and tell someone near you so you are not alone."
        )

    urgent = any(re.search(p, question) for p in URGENT_PATTERNS)
    condition = re.search(CONDITION_PATTERN, question) and not (
        re.search(ADMIN_PATTERN, question)
        and not re.search(PERSONAL_PATTERN, question)
    )

    if urgent or condition:
        return (
            "This may be a medical emergency. Call 112 now "
            "(or 108 for an ambulance in Karnataka), or go to "
            "the nearest emergency department."
        )

    for pattern in MEDICAL_PATTERNS:

        if re.search(pattern, question):

            return (
                "I'm a hospital information assistant, not a "
                "medical professional. I cannot diagnose conditions, "
                "recommend treatment or prescribe medicines. "
                "Please consult a qualified doctor."
            )

    return None


# ---------------------------------------
# Grounding check
# ---------------------------------------

NOT_CONFIRMED = (
    "I couldn't confirm that from the hospital data. Please try a more "
    "specific question, or check the hospital's information pages."
)

GREETING_PATTERN = r"\s*(hi|hello|hey|thanks|thank you|good (morning|afternoon|evening))[\s!.]*"


def is_supported(answer, tool_results, question):
    """Reject doctor names or rupee amounts that the tools did not return.

    A narrow check: it cannot verify timings, services or other claims.
    """
    facts = " ".join(tool_results)
    known = (facts + " " + question).lower()

    for name in re.findall(r"\bDr\.?\s+([A-Z][a-z]+)", answer):
        if name.lower() not in known:
            return False

    numbers = set(re.findall(r"\d+", facts.replace(",", "")))
    amounts = re.findall(r"(?:₹|\bINR\b|\bRs\b\.?)\s*([\d,]+)", answer)
    return all(a.replace(",", "") in numbers for a in amounts)


# ---------------------------------------
# 4. Hospital chatbot class
# ---------------------------------------

class ChatbotUnavailable(Exception):
    """Groq or the MCP server could not be reached."""


def clean_history(history):
    """Keep only recent user and assistant text messages."""
    return [
        {"role": m["role"], "content": m["content"][:4000]}
        for m in (history or [])
        if m.get("role") in ("user", "assistant")
        and isinstance(m.get("content"), str)
    ][-8:]


class HospitalChatbot:

    def __init__(self):

        if not GROQ_API_KEY:

            raise ValueError(
                "GROQ_API_KEY is missing from your .env file."
            )

        self.client = Groq(
            api_key=GROQ_API_KEY,
            timeout=60
        )

    # -----------------------------------
    # 5. Connect to HTTP MCP server
    # -----------------------------------

    async def ask_mcp(self, question, history=None):

        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }
        ]

        if history:
            messages.extend(clean_history(history))

        messages.append({
            "role": "user",
            "content": question
        })

        # Connect to the already-running MCP server.
        async with Client(MCP_SERVER_URL) as mcp_client:

            # Discover available MCP tools.
            mcp_tools = await mcp_client.list_tools()

            known_tools = {
                tool.name for tool in mcp_tools.tools
            }

            # Convert MCP tools into Groq tool definitions.
            groq_tools = []

            for tool in mcp_tools.tools:

                groq_tools.append({
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description or "",
                        "parameters": tool.input_schema
                    }
                })

            tool_results = []

            # Ask Groq to decide which tools to call.
            for attempt in range(6):

                try:
                    response = self.client.chat.completions.create(
                        model=MODEL,
                        messages=messages,
                        tools=groq_tools,
                        # The first turn must look something up.
                        tool_choice="required" if attempt == 0 else "auto",
                        temperature=0,
                        max_completion_tokens=1000
                    )
                except BadRequestError as error:
                    # Groq rejects the request if no tool was called.
                    if "tool" in str(error).lower():
                        return NOT_CONFIRMED
                    raise

                assistant_message = response.choices[0].message

                # Return the final answer when no tool is needed.
                if not assistant_message.tool_calls:

                    answer = assistant_message.content

                    if not answer or not is_supported(
                        answer, tool_results, question
                    ):
                        return NOT_CONFIRMED

                    return answer

                # Preserve the assistant's tool-call message.
                messages.append(
                    assistant_message.model_dump(
                        exclude_none=True
                    )
                )

                # Execute the requested MCP tools.
                for tool_call in assistant_message.tool_calls:

                    tool_name = tool_call.function.name

                    try:
                        arguments = json.loads(
                            tool_call.function.arguments or "{}"
                        )

                        if not isinstance(arguments, dict):
                            raise ValueError(
                                "Tool arguments must be a JSON object."
                            )

                    except (json.JSONDecodeError, ValueError):
                        arguments = {}

                    if tool_name not in known_tools:

                        tool_result = "Unknown MCP tool."

                    else:

                        result = await mcp_client.call_tool(
                            tool_name,
                            arguments
                        )

                        if result.is_error:

                            tool_result = (
                                "The requested hospital information "
                                "tool failed."
                            )

                        else:

                            text_parts = [
                                block.text
                                for block in result.content
                                if hasattr(block, "text")
                            ]

                            tool_result = "\n".join(text_parts)

                    tool_results.append(tool_result)

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": tool_name,
                        "content": tool_result
                    })

            return (
                "I couldn't complete the request after several "
                "tool calls. Please try asking in a different way."
            )

    # -----------------------------------
    # 6. Public ask method
    # -----------------------------------

    def ask(self, question, history=None):
        """Text-only interface used by the Streamlit app."""
        try:
            return self.reply(question, history)
        except ChatbotUnavailable:
            return (
                "Sorry, I couldn't connect to the hospital "
                "information service. Please check that the "
                "MCP server is running and try again."
            )

    def reply(self, question, history=None):

        if not question or not question.strip():

            return "Please enter a question."

        if len(question) > 500:

            return "Please keep your question under 500 characters."

        safety_response = check_medical_safety(question)

        if safety_response:

            return safety_response

        if re.fullmatch(GREETING_PATTERN, question.lower()):

            return "Hello. Ask me about CityCare's doctors, tests, timings or policies."

        try:

            return asyncio.run(
                self.ask_mcp(question, history)
            )

        except Exception as error:

            print(f"Chatbot error: {error}")
            __import__("traceback").print_exc()

            raise ChatbotUnavailable from error
