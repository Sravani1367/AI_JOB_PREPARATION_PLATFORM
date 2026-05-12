import json
import os
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from dotenv import load_dotenv

from ai_prep_generator import generate_prep_data, call_groq_feedback, PrepGenerationError
load_dotenv()


def _extract_json(text):
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    for sc, ec in [("{", "}"), ("[", "]")]:
        s, e = text.find(sc), text.rfind(ec)
        if s != -1 and e > s:
            try:
                return json.loads(text[s:e + 1])
            except json.JSONDecodeError:
                continue
    return {"feedback": text}  # fallback


def interview_page(request):
    resume_summary = request.session.get("resume_summary", "")
    skills         = request.session.get("skills", [])
    job_title      = request.session.get("job_title", "")
    job_desc       = request.session.get("job_description", "")
    no_data        = not resume_summary and not skills

    # Pre-warm cache so questions are ready before the user clicks Start
    if not no_data:
        try:
            generate_prep_data(request)
        except PrepGenerationError:
            pass  # non-fatal; surfaces when user clicks Start

    return render(request, "interview/interview.html", {
        "resume_summary":  resume_summary,
        "skills":          skills,
        "job_title":       job_title,
        "job_description": job_desc,
        "no_data":         no_data,
    })


@csrf_exempt
def get_next_question(request):
    """
    Serves pre-generated interview questions from session.
    Uses Groq for feedback on each answer.
    """
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        body         = json.loads(request.body)
        user_answer  = body.get("answer", "").strip()
        question_num = int(body.get("question_num", 0))

        job_title = request.session.get("job_title", "Software Developer")
        skills    = request.session.get("skills", [])

        interview_questions = request.session.get("interview_questions", [])

        # Generate if not cached yet
        if not interview_questions:
            try:
                data = generate_prep_data(request)
                interview_questions = data["interview_questions"]
            except PrepGenerationError as e:
                return JsonResponse({"error": e.message}, status=503)

        TOTAL = min(len(interview_questions), 8)

        # ── First turn: return question 1, no feedback yet ────────────────
        if not user_answer:
            return JsonResponse({
                "feedback":     "",
                "question":     interview_questions[0],
                "question_num": 1,
                "done":         False,
            })

        # ── Get feedback via Groq ─────────────────────────────────────────
        current_q = interview_questions[question_num - 1] if 0 < question_num <= TOTAL else ""

        raw      = call_groq_feedback(job_title, skills, current_q, user_answer)
        parsed   = _extract_json(raw)
        feedback = parsed.get("feedback", raw)

        # ── Last answer → done ────────────────────────────────────────────
        if question_num >= TOTAL:
            return JsonResponse({"feedback": feedback, "done": True})

        # ── Return next pre-generated question ────────────────────────────
        next_q_num = question_num + 1
        return JsonResponse({
            "feedback":     feedback,
            "question":     interview_questions[next_q_num - 1],
            "question_num": next_q_num,
            "done":         False,
        })

    except PrepGenerationError as e:
        return JsonResponse({"error": e.message}, status=503)

    except Exception as exc:
        import traceback; traceback.print_exc()
        return JsonResponse({"error": str(exc)}, status=500)