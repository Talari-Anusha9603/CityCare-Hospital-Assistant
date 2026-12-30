import os
import requests

from mcp.server import MCPServer

# Create the MCP server
mcp = MCPServer("CityCare Public Health Data")

# Common HTTP settings
HEADERS = {
    "User-Agent": "CityCarePublicMCP/1.0 (educational project)"
}

TIMEOUT = 20


def find_list(data, keys):
    """Find a list-valued field by one of the supplied keys."""

    if not isinstance(data, dict):
        return None

    for key in keys:
        value = data.get(key)
        if isinstance(value, list):
            return value

    for value in data.values():
        if isinstance(value, dict):
            found = find_list(value, keys)
            if found is not None:
                return found
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    found = find_list(item, keys)
                    if found is not None:
                        return found

    return None


def load_data():
    """Load the local hospital directory data when available."""

    data_url = os.environ.get("HOSPITAL_DATA_URL")
    if data_url:
        return get_json(data_url)

    data_path = os.environ.get("HOSPITAL_DATA_PATH")
    if data_path:
        candidate_paths = [data_path]
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        candidate_paths = [
            os.path.join(base_dir, "hospital_data.json"),
            os.path.join(base_dir, "hospital_directory.json"),
            os.path.join(base_dir, "data", "hospital_directory.json"),
            os.path.join(base_dir, "data", "hospitals.json")
        ]

    for path in candidate_paths:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as data_file:
                import json
                return json.load(data_file)

    return {}


def get_json(url, params=None):
    """Make a safe HTTP request and return JSON."""

    response = requests.get(
        url,
        params=params,
        headers=HEADERS,
        timeout=TIMEOUT
    )

    response.raise_for_status()

    return response.json()

# ----------------------------------------
# TOOL 1: PubMed research search
# ----------------------------------------

@mcp.tool()
def search_pubmed(query: str) -> dict:
    """
    Search PubMed for medical research articles.

    Example: diabetes research, heart disease.
    Returns article titles, authors and publication details.
    """

    search_url = (
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
        "esearch.fcgi"
    )

    search_data = get_json(
        search_url,
        {
            "db": "pubmed",
            "term": query,
            "retmode": "json",
            "retmax": 5
        }
    )

    ids = search_data.get(
        "esearchresult", {}
    ).get("idlist", [])

    if not ids:
        return {
            "message": "No research articles found."
        }

    summary_url = (
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
        "esummary.fcgi"
    )

    summary_data = get_json(
        summary_url,
        {
            "db": "pubmed",
            "id": ",".join(ids),
            "retmode": "json"
        }
    )

    results = []

    for article_id in ids:

        article = summary_data.get(
            "result", {}
        ).get(article_id, {})

        results.append({
            "pmid": article_id,
            "title": article.get("title"),
            "authors": [
                author.get("name")
                for author in article.get("authors", [])
            ],
            "publication_date": article.get("pubdate"),
            "journal": article.get("fulljournalname"),
            "url": (
                f"https://pubmed.ncbi.nlm.nih.gov/{article_id}/"
            )
        })

    return {
        "source": "PubMed",
        "query": query,
        "results": results
    }

# ----------------------------------------
# TOOL 2: Clinical trials search
# ----------------------------------------

@mcp.tool()
def search_clinical_trials(query: str) -> dict:
    """
    Search ClinicalTrials.gov for registered studies.

    Example: diabetes, cancer, cardiovascular disease.
    """

    url = "https://clinicaltrials.gov/api/v2/studies"

    data = get_json(
        url,
        {
            "query.term": query,
            "pageSize": 5,
            "format": "json"
        }
    )

    results = []

    for study in data.get("studies", []):

        protocol = study.get(
            "protocolSection", {}
        )

        identification = protocol.get(
            "identificationModule", {}
        )

        status = protocol.get(
            "statusModule", {}
        )

        results.append({
            "study_id": identification.get(
                "nctId"
            ),
            "title": identification.get(
                "briefTitle"
            ),
            "status": status.get(
                "overallStatus"
            ),
            "start_date": status.get(
                "startDateStruct", {}
            ).get("date"),
            "url": (
                "https://clinicaltrials.gov/study/"
                + identification.get("nctId", "")
            )
        })

    return {
        "source": "ClinicalTrials.gov",
        "query": query,
        "results": results
    }

# ----------------------------------------
# TOOL 3: OpenFDA drug label search
# ----------------------------------------

@mcp.tool()
def search_drug_labels(query: str) -> dict:
    """
    Search public FDA drug-label records.

    Returns label information only.
    This tool must not be used to recommend medicines.
    """

    url = "https://api.fda.gov/drug/label.json"

    try:

        data = get_json(
            url,
            {
                "search": (
                    f'openfda.brand_name:"{query}"'
                ),
                "limit": 5
            }
        )

    except requests.HTTPError as error:

        if error.response is not None and error.response.status_code == 404:
            return {
                "message": "No matching drug labels found."
            }

        raise

    results = []

    for item in data.get("results", []):

        openfda = item.get("openfda", {})

        results.append({
            "brand_name": openfda.get(
                "brand_name", []
            ),
            "generic_name": openfda.get(
                "generic_name", []
            ),
            "manufacturer": openfda.get(
                "manufacturer_name", []
            ),
            "purpose": item.get(
                "purpose", []
            ),
            "warnings": item.get(
                "warnings", []
            )
        })

    return {
        "source": "OpenFDA",
        "query": query,
        "results": results,
        "notice": (
            "US FDA labeling data is not a medical "
            "recommendation or a substitute for advice "
            "from a qualified healthcare professional."
        )
    }

# ----------------------------------------
# TOOL 4: Open-Meteo weather
# ----------------------------------------

@mcp.tool()
def get_weather(latitude: float, longitude: float) -> dict:
    """
    Retrieve current weather for geographic coordinates.

    Example: Bengaluru coordinates 12.9716, 77.5946.
    """

    url = "https://api.open-meteo.com/v1/forecast"

    data = get_json(
        url,
        {
            "latitude": latitude,
            "longitude": longitude,
            "current": (
                "temperature_2m,"
                "relative_humidity_2m,"
                "apparent_temperature,"
                "wind_speed_10m"
            )
        }
    )

    return {
        "source": "Open-Meteo",
        "location": {
            "latitude": latitude,
            "longitude": longitude
        },
        "current_weather": data.get("current", {})
    }

# ----------------------------------------
# Start hosted MCP server
# ----------------------------------------

if __name__ == "__main__":

    port = int(os.environ.get("PORT", "8000"))

    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=port
    )
import re

CONDITION_DEPARTMENTS = {
    "migraine": "Neurology",
    "headache": "Neurology",
    "seizure": "Neurology",
    "epilepsy": "Neurology",
    "heart": "Cardiology",
    "chest": "Cardiology",
    "joint": "Orthopaedics",
    "bone": "Orthopaedics",
    "fracture": "Orthopaedics",
    "skin": "Dermatology",
    "rash": "Dermatology",
    "ear": "ENT",
    "nose": "ENT",
    "throat": "ENT",
    "pregnancy": "Obstetrics and Gynaecology",
    "child": "Paediatrics",
    "baby": "Paediatrics"
}


@mcp.tool()
def recommend_department(concern: str) -> dict:
    """
    Suggest a hospital department based on a user's
    stated health concern. This is navigation guidance,
    not medical diagnosis.
    """

    text = concern.lower()

    matches = [
        department
        for keyword, department in CONDITION_DEPARTMENTS.items()
        if re.search(
            r"\b" + re.escape(keyword) + r"\b",
            text
        )
    ]

    if not matches:
        return {
            "message": (
                "No specific department mapping was found. "
                "General Medicine may be a suitable starting "
                "point. Please confirm with hospital reception."
            ),
            "department": "General Medicine"
        }

    department = matches[0]

    return {
        "concern": concern,
        "suggested_department": department,
        "notice": (
            "This is department navigation guidance, "
            "not a diagnosis."
        )
    }
@mcp.tool()
def get_doctor_profile(doctor_name: str) -> dict:
    """
    Find a doctor and return verified profile information,
    including qualifications and experience when available.
    """

    data = load_data()

    doctors = find_list(data, {"doctors"}) or []

    results = []

    for doctor in doctors:

        name = doctor.get("name", "")

        if doctor_name.lower() in name.lower():

            results.append({
                "name": name,
                "specialization": doctor.get("specialization"),
                "department": doctor.get("department_name"),
                "qualification": doctor.get("qualification"),
                "experience_years": doctor.get(
                    "experience_years"
                ),
                "available_days": doctor.get("available_days"),
                "consultation_timings": doctor.get(
                    "consultation_timings"
                ),
                "consultation_fee": doctor.get(
                    "consultation_fee"
                )
            })

    if not results:
        return {
            "message": "No matching doctor was found."
        }

    return {
        "doctors": results
    }
from datetime import date


@mcp.tool()
def check_doctor_availability(
    appointment_date: str,
    department_name: str = ""
) -> dict:
    """
    Check whether doctors are listed as working on a date.

    Date format: YYYY-MM-DD.

    This checks recurring weekly availability only.
    It does not confirm appointment slots or bookings.
    """

    try:
        requested_date = date.fromisoformat(appointment_date)

    except ValueError:
        return {
            "error": "Please provide the date as YYYY-MM-DD."
        }

    requested_day = requested_date.strftime("%A")

    data = load_data()

    doctors = find_list(data, {"doctors"}) or []

    results = []

    for doctor in doctors:

        department = doctor.get("department_name", "")

        if (
            department_name
            and department_name.lower() not in department.lower()
        ):
            continue

        available_days = doctor.get("available_days", [])

        if requested_day.lower() in [
            str(day).lower()
            for day in available_days
        ]:

            results.append({
                "doctor_name": doctor.get("name"),
                "department": department,
                "date": appointment_date,
                "day": requested_day,
                "consultation_timings": doctor.get(
                    "consultation_timings"
                ),
                "availability_status": (
                    "Listed as available on this weekday. "
                    "Confirm the actual slot with reception."
                )
            })

    return {
        "requested_date": appointment_date,
        "requested_day": requested_day,
        "listed_doctors": results,
        "confirmed_booking": False,
        "message": (
            "These results reflect recurring weekly schedules "
            "only. They do not confirm that a slot is available."
        ) if results else (
            "No matching doctors are listed for this weekday. "
            "Please check another date or contact reception."
        )
    }
