from django.urls import path
from . import views

urlpatterns = [
    path("select-job/", views.select_job, name="select_job"),
]