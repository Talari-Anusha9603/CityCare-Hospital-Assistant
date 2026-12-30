
import json
import re
import os

from pathlib import Path
from datetime import date, datetime
from zoneinfo import ZoneInfo

from mcp.server import MCPServer


# ==================================================
# INITIALIZE MCP SERVER
# ==================================================

mcp = MCPServer("CityCare Hospital")

# Project structure:
# Medical Project/
# ├── clinic_data.json
# └── hospital_mcp/
#     ├── __init__.py
#     └── server.py

DATA_FILE = Path(__file__).resolve().parent.parent / "clinic_data.json"

TIMEZONE = ZoneInfo("Asia/Kolkata")


# ==================================================
# SHARED HELPER FUNCTIONS
# ==================================================

def load_data():
    """Load the CityCare hospital JSON dataset."""

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Hospital dataset not found: {DATA_FILE}"
        )

    with DATA_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def normalize(value):
    """Normalize text for case-insensitive matching."""

    return re.sub(
        r"\s+",
        " ",
        str(value).strip().lower()
    )


def get_doctors():
    """Return all doctors from the dataset."""

    doctors = load_data().get("doctors", [])

    return doctors if isinstance(doctors, list) else []


def get_departments():
    """Return all departments from the dataset."""

    departments = load_data().get("departments", [])

    return departments if isinstance(departments, list) else []


def find_doctors_by_department(department_name):
    """Find doctors belonging to a department."""

    return [
        doctor
        for doctor in get_doctors()
        if normalize(doctor.get("department_name", ""))
        == normalize(department_name)
    ]


def is_public_holiday(requested_date):
    """Check public holidays listed in the dataset."""

    data = load_data()

    holidays = (
        data.get("opd_information", {})
        .get("holiday_information", {})
        .get("public_holidays", [])
    )

    requested = (
        f"{requested_date.day} "
        f"{requested_date.strftime('%B')}"
    )

    return any(
        normalize(holiday) == normalize(requested)
        for holiday in holidays
    )


def department_details(department_name):
    """Find a department by its name."""

    for department in get_departments():

        if normalize(department.get("name", "")) == normalize(
            department_name
        ):
            return department

    return None


def get_doctor_information(doctor):
    """Return consistent doctor information."""

    return {
        "doctor_id": doctor.get("doctor_id"),
        "name": doctor.get("name"),
        "specialization": doctor.get("specialization"),
        "department": doctor.get("department_name"),
        "qualification": doctor.get("qualification"),

        "experience_years": doctor.get(
            "experience_years",
            "Not provided in the dataset"
        ),

        "available_days": doctor.get("available_days", []),

        "consultation_timings": doctor.get(
            "consultation_timings",
            {}
        ),

        "consultation_fee": doctor.get(
            "consultation_fee",
            {}
        )
    }


# ==================================================
# TOOL 1: LIST DEPARTMENTS
# ==================================================

@mcp.tool()
def list_departments() -> dict:
    """
    List all departments and their services.

    Returns department names, descriptions,
    services and available days.
    """

    departments = get_departments()

    return {
        "source": "CityCare fictional hospital dataset",

        "fictional_demo": True,

        "departments": [
            {
                "department_id": item.get("department_id"),
                "name": item.get("name"),
                "description": item.get("description"),
                "services": item.get("services", []),
                "available_days": item.get(
                    "available_days",
                    []
                )
            }
            for item in departments
        ]
    }


# ==================================================
# TOOL 2: SEARCH DOCTORS BY DEPARTMENT
# ==================================================

@mcp.tool()
def search_doctors(department_name: str) -> dict:
    """
    Find doctors belonging to a hospital department.

    Example:
    Cardiology
    General Medicine
    Neurology
    """

    matches = find_doctors_by_department(department_name)

    if not matches:
        return {
            "message": "No doctors found for that department.",
            "department": department_name,
            "doctors": []
        }

    return {
        "department": department_name,

        "doctors": [
            get_doctor_information(doctor)
            for doctor in matches
        ],

        "notice": (
            "Information is taken from the fictional "
            "CityCare demonstration dataset."
        )
    }


# ==================================================
# TOOL 3: RECOMMEND A DEPARTMENT
# ==================================================

CONDITION_DEPARTMENTS = {

    # Neurology
    "migraine": "Neurology",
    "headache": "Neurology",
    "seizure": "Neurology",
    "epilepsy": "Neurology",
    "nervous system": "Neurology",
    "memory problem": "Neurology",

    # Cardiology
    "heart": "Cardiology",
    "cardiac": "Cardiology",
    "palpitation": "Cardiology",

    # General Medicine
    "blood pressure": "General Medicine",
    "fever": "General Medicine",
    "cough": "General Medicine",

    # Orthopaedics
    "bone": "Orthopaedics",
    "joint": "Orthopaedics",
    "fracture": "Orthopaedics",
    "back pain": "Orthopaedics",
    "knee pain": "Orthopaedics",

    # Dermatology
    "skin": "Dermatology",
    "rash": "Dermatology",
    "acne": "Dermatology",
    "hair loss": "Dermatology",

    # ENT
    "ear": "ENT",
    "nose": "ENT",
    "throat": "ENT",
    "hearing": "ENT",

    # Obstetrics and Gynaecology
    "pregnancy": "Obstetrics and Gynaecology",
    "gynaecology": "Obstetrics and Gynaecology",
    "gynecology": "Obstetrics and Gynaecology",
    "women's health": "Obstetrics and Gynaecology",

    # Paediatrics
    "child": "Paediatrics",
    "baby": "Paediatrics",
    "newborn": "Paediatrics",
    "children": "Paediatrics"
}


@mcp.tool()
def recommend_department(concern: str) -> dict:
    """
    Suggest a hospital department based on a user's
    stated concern.

    This is department navigation guidance only.
    It is not medical diagnosis or treatment advice.
    """

    text = normalize(concern)

    # Check longer phrases first.
    for keyword in sorted(
        CONDITION_DEPARTMENTS,
        key=len,
        reverse=True
    ):

        pattern = r"\b" + re.escape(keyword) + r"\b"

        if re.search(pattern, text):

            department = CONDITION_DEPARTMENTS[keyword]

            matching_doctors = find_doctors_by_department(
                department
            )

            return {
                "concern": concern,

                "suggested_department": department,

                "department_information": department_details(
                    department
                ),

                "matching_doctors": [
                    get_doctor_information(doctor)
                    for doctor in matching_doctors
                ],

                "notice": (
                    "This is department navigation guidance only. "
                    "It is not a diagnosis or medical recommendation. "
                    "Please consult a qualified healthcare professional."
                )
            }

    # Default department
    department = "General Medicine"

    matching_doctors = find_doctors_by_department(
        department
    )

    return {
        "concern": concern,

        "suggested_department": department,

        "matching_doctors": [
            get_doctor_information(doctor)
            for doctor in matching_doctors
        ],

        "notice": (
            "No specific department mapping was found. "
            "General Medicine may be a starting point. "
            "This is not a diagnosis."
        )
    }


# ==================================================
# TOOL 4: GET INDIVIDUAL DOCTOR PROFILE
# ==================================================

@mcp.tool()
def get_doctor_profile(doctor_name: str) -> dict:
    """
    Find a doctor by name.

    Returns specialization, department, qualifications,
    schedule and consultation fee.
    """

    query = normalize(doctor_name)

    if not query:
        return {
            "error": "Please provide a doctor's name."
        }

    results = []

    for doctor in get_doctors():

        name = normalize(doctor.get("name", ""))

        if query in name:
            results.append(
                get_doctor_information(doctor)
            )

    if not results:
        return {
            "message": "No matching doctor was found.",
            "search_query": doctor_name
        }

    return {
        "doctors": results
    }


# ==================================================
# TOOL 5: CHECK DOCTOR SCHEDULE FOR A DATE
# ==================================================

@mcp.tool()
def check_doctor_availability(
    appointment_date: str,
    department_name: str = ""
) -> dict:
    """
    Check recurring weekly doctor schedules for a date.

    Date format: YYYY-MM-DD.

    Does not check actual appointment slots,
    doctor leave or booking records.
    """

    # Validate date
    try:
        requested_date = date.fromisoformat(
            appointment_date
        )

    except ValueError:
        return {
            "error": (
                "Enter a valid date in YYYY-MM-DD format."
            )
        }

    # Compare using Indian local date
    today = datetime.now(TIMEZONE).date()

    if requested_date < today:
        return {
            "error": "Please enter today or a future date."
        }

    requested_day = requested_date.strftime("%A")

    # Sunday closure
    if requested_day == "Sunday":

        return {
            "requested_date": appointment_date,
            "requested_day": requested_day,
            "message": "OPD is closed on Sundays.",
            "confirmed_booking": False
        }

    # Public holiday closure
    if is_public_holiday(requested_date):

        return {
            "requested_date": appointment_date,
            "requested_day": requested_day,

            "message": (
                "OPD is closed on this public holiday "
                "according to the dataset."
            ),

            "confirmed_booking": False
        }

    results = []

    for doctor in get_doctors():

        department = doctor.get("department_name", "")

        # Optional department filter
        if (
            department_name
            and normalize(department_name)
            not in normalize(department)
        ):
            continue

        available_days = [
            normalize(day)
            for day in doctor.get("available_days", [])
        ]

        if normalize(requested_day) in available_days:

            doctor_information = get_doctor_information(
                doctor
            )

            doctor_information.update({

                "date": appointment_date,

                "day": requested_day,

                "availability_status": (
                    "Listed in the recurring weekly schedule. "
                    "This does not confirm an actual appointment slot."
                )
            })

            results.append(doctor_information)

    return {
        "requested_date": appointment_date,

        "requested_day": requested_day,

        "department_filter": (
            department_name or "All departments"
        ),

        "listed_doctors": results,

        "confirmed_booking": False,

        "message": (
            "These results reflect recurring weekly schedules only. "
            "Doctor leave, live appointment slots and booking records "
            "are not checked. CityCare is a fictional demonstration "
            "hospital, so no real reception booking is available."
        ) if results else (
            "No matching doctors are listed for this date. "
            "Try another date or department."
        )
    }


# ==================================================
# TOOL 6: GET OPD INFORMATION
# ==================================================

@mcp.tool()
def get_opd_timings() -> dict:
    """
    Get OPD, registration and hospital working hours.
    """

    data = load_data()

    return {
        "opd_information": data.get(
            "opd_information",
            {}
        ),

        "hospital_working_hours": data.get(
            "hospital_information",
            {}
        ).get(
            "working_hours",
            {}
        ),

        "fictional_demo": True
    }


# ==================================================
# TOOL 7: SEARCH LABORATORY TESTS
# ==================================================

@mcp.tool()
def search_lab_tests(query: str = "") -> dict:
    """
    Search laboratory tests by name or keyword.

    Examples:
    CBC, thyroid, blood sugar, Vitamin D.

    Returns information from the hospital dataset.
    """

    data = load_data()

    laboratory = data.get("laboratory_information", {})

    tests = laboratory.get("available_tests", [])

    if not isinstance(tests, list):
        return {
            "message": "Laboratory test information is unavailable.",
            "tests": []
        }

    query = normalize(query)

    if query in ("", "all", "list", "all tests"):
        return {"tests": tests, "fictional_demo": True}

    results = []

    for test in tests:

        test_text = normalize(json.dumps(
            test,
            ensure_ascii=False
        ))

        if query in test_text:
            results.append(test)

    if not results:
        return {
            "message": f"No laboratory tests found matching '{query}'.",
            "tests": []
        }

    return {
        "query": query,
        "tests": lab_tests_with_preparation(results) if len(results) <= 4 else results,
        "notice": (
            "Laboratory preparation information is sample-only "
            "and has not been clinically verified. Follow your "
            "treating doctor's and laboratory's instructions. "
            "Never stop or change medication based on chatbot advice."
        ),
        "fictional_demo": True
    }


# ==================================================
# TOOL 8: EMERGENCY GUIDANCE
# ==================================================

@mcp.tool()
def get_emergency_guidance() -> dict:
    """
    Return general emergency contact guidance for India.

    Does not provide medical diagnosis or treatment.
    """

    return {
        "message": (
            "If this is a real emergency in India, call 112 "
            "for emergency assistance. In Karnataka, 108 "
            "is also used for ambulance services. Go to the "
            "nearest emergency department. Do not wait for "
            "a routine appointment."
        ),

        "national_emergency_number": "112",

        "ambulance_number_karnataka": "108",

        "fictional_hospital_numbers": (
            "The emergency and ambulance numbers in the "
            "CityCare dataset are fictional and do not connect."
        ),

        "fictional_demo": True
    }


# ==================================================
# DATASET SECTIONS
# ==================================================

HIDDEN_KEYS = {"contact", "contact_numbers", "emergency_contact",
               "booking_number", "email", "website"}


def scrub(value):
    """Remove fictional contact details before showing data."""
    if isinstance(value, dict):
        return {k: scrub(v) for k, v in value.items() if k not in HIDDEN_KEYS}
    if isinstance(value, list):
        return [scrub(v) for v in value]
    if isinstance(value, str):
        return re.sub(r"\+91-00000-\d{5}", "[fictional number]", value)
    return value


def section(name):
    return scrub(load_data().get(name, {}))


@mcp.tool()
def list_all_doctors() -> dict:
    """List every doctor with department, schedule and fee."""
    return {"doctors": [get_doctor_information(d) for d in get_doctors()]}


@mcp.tool()
def get_hospital_information() -> dict:
    """Get hospital address, working hours and languages."""
    return section("hospital_information")


@mcp.tool()
def get_facilities() -> dict:
    """Get facilities such as pharmacy, ICU, imaging, parking and cafeteria."""
    return section("medical_facilities")


@mcp.tool()
def get_insurance_information() -> dict:
    """Get accepted insurers, cashless process and documents. Never verifies cover."""
    return section("insurance_information")


@mcp.tool()
def get_hospital_policies() -> dict:
    """Get visitor, registration, cancellation, payment and records policies."""
    return section("hospital_policies")


@mcp.tool()
def search_faqs(query: str) -> dict:
    """Find hospital FAQs matching a few keywords."""
    words = [w for w in re.findall(r"\w+", normalize(query)) if len(w) > 2]
    scored = [
        (sum(w in normalize(f"{f.get('question')} {f.get('answer')}") for w in words), f)
        for f in load_data().get("hospital_faqs", [])
    ]
    scored.sort(key=lambda pair: -pair[0])
    return {"faqs": scrub([f for score, f in scored[:5] if score])}


def lab_tests_with_preparation(tests):
    prep = {p.get("test_id"): p for p in load_data().get("laboratory_test_preparation", [])}
    return [{**t, "preparation": prep.get(t.get("test_id"))} for t in tests]


# ==================================================
# START MCP SERVER
# ==================================================

if __name__ == "__main__":

    port = int(os.environ.get("PORT", "8000"))

    print("Starting CityCare Hospital MCP Server...")
    print(f"MCP endpoint: http://localhost:{port}/mcp")

    mcp.run(
        transport="streamable-http",
        host=os.environ.get("HOST", "127.0.0.1"),
        port=port
    )
