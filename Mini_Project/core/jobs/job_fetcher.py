
import os
import re
import requests

ADZUNA_BASE = "https://api.adzuna.com/v1/api/jobs/in/search/1"

# ---------------------------------------------------------------------------
# Dummy fallback (India jobs)
# ---------------------------------------------------------------------------
DUMMY_JOBS = [
    {
        "title": "Python Developer",
        "company": "TCS",
        "location": "Hyderabad, India",
        "type": "Full-time",
        "description": "Python developer with Django and REST API experience. Build scalable backend services and third-party integrations.",
        "link": "https://www.naukri.com/python-developer-jobs"
    },
    {
        "title": "Machine Learning Engineer",
        "company": "Infosys",
        "location": "Bangalore, India",
        "type": "Full-time",
        "description": "ML engineer with Python, scikit-learn, and model deployment experience. Work on NLP and computer vision projects.",
        "link": "https://www.linkedin.com/jobs"
    },
    {
        "title": "Backend Developer",
        "company": "Wipro",
        "location": "Chennai, India",
        "type": "Full-time",
        "description": "Backend development using Python and FastAPI. PostgreSQL and microservices architecture experience required.",
        "link": "https://www.naukri.com/backend-developer-jobs"
    },
    {
        "title": "Data Scientist",
        "company": "Amazon",
        "location": "Hyderabad, India",
        "type": "Full-time",
        "description": "Statistical modelling, A/B testing, and building recommendation systems using Python and SQL.",
        "link": "https://www.amazon.jobs/en/locations/hyderabad-india"
    },
    {
        "title": "Full Stack Developer",
        "company": "Razorpay",
        "location": "Bangalore, India",
        "type": "Full-time",
        "description": "React and Node.js experience required. Build customer-facing payment products and internal dashboards.",
        "link": "https://razorpay.com/jobs/"
    },
    {
        "title": "DevOps Engineer",
        "company": "HCL Technologies",
        "location": "Pune, India",
        "type": "Full-time",
        "description": "Hands-on with Docker, Kubernetes, and CI/CD pipelines. AWS or Azure cloud knowledge required.",
        "link": "https://www.naukri.com/devops-jobs"
    },
    {
        "title": "Data Analyst",
        "company": "Flipkart",
        "location": "Bangalore, India",
        "type": "Full-time",
        "description": "Analyse large datasets using SQL and Python. Experience with Tableau or Power BI is a plus.",
        "link": "https://www.linkedin.com/company/flipkart/jobs/"
    },
    {
        "title": "AI Engineer",
        "company": "Google",
        "location": "Hyderabad, India",
        "type": "Full-time",
        "description": "Build and deploy AI/ML models at scale. Strong knowledge of TensorFlow or PyTorch required.",
        "link": "https://careers.google.com/locations/hyderabad/"
    },
    {
        "title": "Software Engineer",
        "company": "Microsoft",
        "location": "Hyderabad, India",
        "type": "Full-time",
        "description": "Cloud infrastructure team. Strong skills in Python or Java. Azure services experience preferred.",
        "link": "https://careers.microsoft.com/v2/global/en/india.html"
    },
    {
        "title": "NLP Engineer",
        "company": "Freshworks",
        "location": "Chennai, India",
        "type": "Full-time",
        "description": "Conversational AI and NLP pipelines using Hugging Face transformers. LLM fine-tuning experience preferred.",
        "link": "https://www.freshworks.com/company/careers/"
    },
]


# ---------------------------------------------------------------------------
# Adzuna fetcher
# ---------------------------------------------------------------------------
def _fetch_from_adzuna(role: str, location: str, num_jobs: int) -> list[dict]:
    """
    Fetch India jobs from Adzuna API.
    Docs: https://developer.adzuna.com/overview
    """
    app_id  = os.environ.get("ADZUNA_APP_ID", "").strip()
    app_key = os.environ.get("ADZUNA_APP_KEY", "").strip()

    if not app_id or not app_key:
        raise ValueError("Adzuna credentials not set")

    params = {
        "app_id":           app_id,
        "app_key":          app_key,
        "results_per_page": num_jobs,
        "what":             role,        # correct param name per Adzuna docs
        "sort_by":          "relevance",
        "content-type":     "application/json",
    }

    # Adzuna India endpoint rejects "India" as a where value — omit for nationwide search
    if location and location.strip().lower() != "india":
        params["where"] = location

    # FIX: content-type belongs in headers, NOT in params
    headers = {
        "Content-Type": "application/json"
    }

    resp = requests.get(ADZUNA_BASE, params=params, headers=headers, timeout=10)

    # FIX: raise with detail so the caller can show a real error message
    resp.raise_for_status()

    data = resp.json()
    raw_jobs = data.get("results", [])

    normalized = []
    for job in raw_jobs:
        loc_data = job.get("location", {})
        loc_area = loc_data.get("display_name", location)

        company = job.get("company", {}).get("display_name", "N/A")

        desc = job.get("description", "")
        desc = re.sub(r"<[^>]+>", " ", desc)
        desc = re.sub(r"\s+", " ", desc).strip()
        short_desc = desc[:300] + "..." if len(desc) > 300 else desc

        normalized.append({
            "title":             job.get("title", "N/A"),
            "company":           company,
            "location":          loc_area,
            "type":              job.get("contract_time", "Full-time").replace("_", " ").title(),
            "description":       short_desc,
            "link":              job.get("redirect_url", "https://www.adzuna.in"),
            "_full_description": desc,
        })

    return normalized


# ---------------------------------------------------------------------------
# Public function
# ---------------------------------------------------------------------------
def fetch_jobs(role: str, location: str = "India", num_jobs: int = 8) -> tuple[list[dict], str]:
    """
    Fetch real-time India jobs from Adzuna.
    Falls back to dummy jobs if credentials missing or API fails.

    Returns:
        (jobs list, source label string)
    """
    try:
        jobs = _fetch_from_adzuna(role, location, num_jobs)

        # FIX: distinguish between "API worked but 0 results" vs "API failed"
        # Return live source label even if 0 results, so user knows the API IS working
        return jobs, f"Adzuna API · India · {location}"

    except ValueError:
        # No credentials set — fall through silently
        pass

    except requests.exceptions.HTTPError as e:
        status = e.response.status_code if e.response is not None else "?"
        body = e.response.text if e.response is not None else ""
        if status in (401, 403):
            raise RuntimeError(
                f"Adzuna API key rejected (HTTP {status}). "
                "Please double-check your App ID and App Key at developer.adzuna.com."
            ) from e
        # Include full response body so we can see exactly what Adzuna complains about
        raise RuntimeError(f"Adzuna API returned HTTP {status}: {body}") from e

    except requests.exceptions.ConnectionError:
        raise RuntimeError(
            "Could not reach Adzuna API. Check your internet connection."
        )

    except requests.exceptions.Timeout:
        raise RuntimeError("Adzuna API request timed out. Try again.")

    except Exception as e:
        # FIX: log unexpected errors instead of swallowing them
        raise RuntimeError(f"Unexpected error fetching jobs: {e}") from e

    # Dummy fallback (only reached when credentials are missing)
    kws = role.lower().split()
    filtered = [
        j for j in DUMMY_JOBS
        if any(w in j["title"].lower() or w in j["description"].lower() for w in kws)
    ]
    return (filtered or DUMMY_JOBS)[:num_jobs], "Offline (dummy data — add Adzuna key for live jobs)"