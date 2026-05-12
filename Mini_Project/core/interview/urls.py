from django.urls import path
from . import views

urlpatterns = [
    path('', views.interview_page, name='interview'),
    path('api/next-question/', views.get_next_question, name='get_next_question'),
]