import json
import os
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from dotenv import load_dotenv

from ai_prep_generator import generate_prep_data, PrepGenerationError

load_dotenv()


# ───────────────────────────────────────────────────────────────
# Quiz Page
# ───────────────────────────────────────────────────────────────

def quiz_page(request):
    """
    Renders quiz page. Checks session has job data before proceeding.
    """
    if not request.session.get("job_title"):
        return render(request, "interview/quiz.html", {"no_data": True})

    return render(request, "interview/quiz.html")


# ───────────────────────────────────────────────────────────────
# Get Quiz Questions
# ───────────────────────────────────────────────────────────────

@csrf_exempt
def get_quiz_questions(request):
    print("\n📥 /quiz/api/questions/ HIT")

    if request.method != "GET":
        return JsonResponse({"error": "GET required"}, status=405)

    try:
        data = generate_prep_data(request)
        print("✅ QUESTIONS SENT:", len(data["quiz_questions"]))
        return JsonResponse({"questions": data["quiz_questions"]})

    except PrepGenerationError as e:
        print("❌ ERROR:", e.message)
        return JsonResponse({"error": e.message}, status=503)

    except Exception as e:
        print("💥 UNEXPECTED ERROR:", str(e))
        return JsonResponse({"error": str(e)}, status=500)


# ───────────────────────────────────────────────────────────────
# Submit Quiz
# ───────────────────────────────────────────────────────────────

@csrf_exempt
def submit_quiz(request):
    """
    Evaluates user answers and returns score + explanations.
    """
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        body = json.loads(request.body)
        user_answers = body.get("answers", {})  # { "1": "A", "2": "C", ... }

        quiz_questions = request.session.get("quiz_questions", [])

        if not quiz_questions:
            return JsonResponse({"error": "No quiz found. Please reload the page."}, status=400)

        score = 0
        results = []

        for q in quiz_questions:
            qid = str(q["id"])
            correct = q["correct"]
            user_ans = user_answers.get(qid)

            is_correct = user_ans == correct
            if is_correct:
                score += 1

            results.append({
                "id": qid,
                "question": q["question"],
                "correct_answer": correct,
                "your_answer": user_ans,
                "is_correct": is_correct,
                "explanation": q.get("explanation", "")
            })

        total = len(quiz_questions)

        return JsonResponse({
            "score": score,
            "total": total,
            "percentage": round((score / total) * 100, 2),
            "results": results
        })

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)