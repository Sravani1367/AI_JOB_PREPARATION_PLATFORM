import requests

APP_ID = "1cd6dde9"
APP_KEY = "ee9795e7ade85e1c7a40a4eeaa17dbfd"

url = "https://api.adzuna.com/v1/api/jobs/in/search/1"

params = {
    "app_id": APP_ID,
    "app_key": APP_KEY,
    "results_per_page": 5,
    "what": "python developer",
    "where": "India",
    "sort_by": "relevance"
}

response = requests.get(url, params=params)

data = response.json()

print("Total jobs:", data.get("count"))
print()

for job in data.get("results", []):

    print("Title:", job.get("title"))
    print("Company:", job.get("company", {}).get("display_name"))
    print("Location:", job.get("location", {}).get("display_name"))
    print("Apply Link:", job.get("redirect_url"))
    print("Description:", job.get("description")[:200])
    print("-"*50)