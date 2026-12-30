# CityCare Multispeciality Hospital Chatbot

An AI-powered hospital information chatbot built using Python, Streamlit, Groq API, and the Model Context Protocol (MCP). The chatbot provides information about hospital departments, doctors, consultation fees, OPD timings, laboratory tests, and general hospital facilities using a structured JSON dataset.

> **Note:** CityCare Multispeciality Hospital is a fictional demonstration project. The hospital information and contact details are for educational and testing purposes only.

## Features

- **Department Information:** View available hospital departments.
- **Doctor Search:** Find doctors based on their departments.
- **Doctor Profiles:** Retrieve doctor qualifications and consultation fees.
- **Department Recommendation:** Get general department suggestions based on user concerns. This is not a medical diagnosis.
- **Doctor Availability:** Check recurring doctor schedules for a selected date. This does not represent live appointment availability.
- **OPD Timings:** Get outpatient department operating hours.
- **Laboratory Information:** Search for available laboratory tests and related information.
- **Emergency Guidance:** Display general emergency guidance.
- **Conversational Interface:** Ask questions and follow up through a Streamlit chat interface.

## Technologies Used

- Python
- Streamlit
- Groq API
- MCP (Model Context Protocol)
- JSON
- Python-dotenv

## Project Structure

```text
Medical Project/
│
├── app.py
├── chatbot.py
├── clinic_data.json
├── requirements.txt
├── README.md
├── .env
│
└── hospital_mcp/
    ├── __init__.py
    └── server.py
```

## Prerequisites

- Python 3.12
- pip
- Groq API key
- Internet connection

## Installation and Setup

### 1. Clone or Download the Project

Download the project folder or clone the repository:

```bash
git clone <repository-url>
```

Navigate to the project directory:

```bash
cd "Medical Project"
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root directory.

Add your Groq API key:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
```

Replace `your_groq_api_key` with your own API key.

**Important:** Never share your actual `.env` file or API key. Each team member should configure their own key.

## Running the Application

The application requires two separate terminals.

### Terminal 1: Start the MCP Server

From the project root directory, run:

```bash
python -m hospital_mcp.server
```

The MCP server runs at:

```text
http://localhost:8000/mcp
```

Keep this terminal running.

### Terminal 2: Start the Streamlit Application

Open another terminal, activate the virtual environment, and run:

```bash
streamlit run app.py
```

The application will open in your default browser.

## Data Source

The chatbot uses `clinic_data.json` as its structured information source.

The dataset contains information about:

- Hospital details
- Departments
- Doctors and qualifications
- Consultation fees
- Doctor schedules
- OPD information
- Laboratory tests
- Medical facilities
- Insurance information
- Hospital FAQs
- Hospital policies

## Architecture

```text
                 User
                   |
                   v
          Streamlit Chat Interface
                   |
                   v
              chatbot.py
                   |
             Groq API (LLM)
                   |
                   v
              MCP Client
                   |
                   v
             MCP Server
                   |
                   v
           clinic_data.json
```

## Important Limitations

- The chatbot provides hospital information, not professional medical advice.
- It cannot diagnose diseases or prescribe medicines.
- Doctor schedules are recurring schedules, not real-time availability.
- It cannot confirm or guarantee appointments.
- Individual insurance coverage cannot be verified.
- Laboratory preparation information should always be confirmed with the treating doctor or laboratory.
- CityCare is fictional; its contact details and services are not real.

## Team Collaboration

1. Each team member should install the project dependencies.
2. Each member should create their own `.env` file.
3. Keep the MCP server running while testing the chatbot.
4. Do not commit API keys, virtual environments, or generated database files.
5. Report bugs and unexpected chatbot responses to the team.

## Author

Developed as a Python-based AI hospital information chatbot project.

**Project:** CityCare Multispeciality Hospital Chatbot

## API for the web frontend

With the MCP server running, start the API from the project root:

```bash
uvicorn backend.api:app --port 8001
```

Interactive docs: http://127.0.0.1:8001/docs

Tests: `pip install pytest httpx`, then `python -m pytest tests`

## React frontend

Needs Node.js 20.19 or newer. Start the MCP server and API first, then:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173
