from django.contrib import admin
from django.urls import path, include
from interview.views import interview_page

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("resume.urls")),
    path("jobs/", include("jobs.urls")),
    path("interview/", include("interview.urls")),
    path("mock-interview/", interview_page, name="mock_interview"),
    path("quiz/", include("quiz.urls")),
]
