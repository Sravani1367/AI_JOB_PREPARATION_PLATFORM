from django.urls import path
from . import views

urlpatterns = [
    path('', views.quiz_page, name='quiz'),
    path('api/questions/', views.get_quiz_questions, name='get_quiz_questions'),
    path('api/submit/', views.submit_quiz, name='submit_quiz'),
]