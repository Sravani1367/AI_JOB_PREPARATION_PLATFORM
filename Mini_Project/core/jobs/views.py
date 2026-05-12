from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
@csrf_exempt
def select_job(request):
    """
    Save selected job details into session
    """

    if request.method == "POST":
        data = json.loads(request.body)

        request.session["job_title"] = data.get("title")
        request.session["job_description"] = data.get("description")
        request.session["company"] = data.get("company")

        return JsonResponse({
            "status": "success",
            "message": "Job stored in session"
        })

    return JsonResponse({"error": "POST request required"}, status=405)