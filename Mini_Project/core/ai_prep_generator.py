import json
import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))


class PrepGenerationError(Exception):
    def __init__(self, message, original=None):
        super().__init__(message)
        self.message = message
        self.original = original


def _build_prompt(job_title, job_description, resume_summary, skills):
    skills_str = ", ".join(skills) if skills else "Not specified"
    return f"""You are an expert technical interview coach.

JOB TITLE: {job_title}
JOB DESCRIPTION: {job_description}
RESUME SUMMARY: {resume_summary}
SKILLS: {skills_str}

Generate exactly 10 multiple choice quiz questions AND exactly 8 mock interview questions.

Return ONLY valid JSON. No explanation. No text before or after.

{{
  "quiz": [
    {{
      "id": 1,
      "question": "...",
      "options": ["A. ...", "B. ...", "C. ...", "D. ..."],
      "correct": "A",
      "explanation": "..."
    }}
  ],
  "interview": [
    "Question 1",
    "Question 2"
  ]
}}"""


def _call_groq(prompt: str) -> str:
    print("\n🚀 CALLING GROQ API...")
    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": "You are a technical quiz and interview question generator. Always respond with valid JSON only. No markdown, no explanation."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=3000,
        )
        result = response.choices[0].message.content
        print("✅ GROQ RESPONSE RECEIVED")
        print("📥 Raw (first 300 chars):\n", result[:300])
        return result
    except Exception as e:
        print("❌ GROQ API ERROR:", str(e))
        raise PrepGenerationError("AI generation failed", original=e)


def call_groq_feedback(job_title: str, skills: list, question: str, answer: str) -> str:
    print("\n💬 CALLING GROQ FOR FEEDBACK...")
    prompt = (
        f"You are an expert interview coach for a {job_title} role.\n"
        f"Candidate skills: {', '.join(skills)}\n\n"
        f"Evaluate this answer in 2-3 sentences: what was strong, what to improve, and rate it Excellent/Good/Needs Improvement.\n\n"
        f"Question: {question}\n"
        f"Answer: {answer}\n\n"
        f'Return ONLY this JSON: {{ "feedback": "<your evaluation>" }}'
    )
    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": "You are an interview coach. Always respond with valid JSON only. No markdown."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=300,
        )
        return response.choices[0].message.content
    except Exception as e:
        print("❌ GROQ FEEDBACK ERROR:", str(e))
        raise PrepGenerationError("Feedback generation failed", original=e)


def _safe_call(prompt):
    for attempt in range(3):
        print(f"🔁 Attempt {attempt+1}/3")
        try:
            return _call_groq(prompt)
        except Exception as e:
            print("⚠️ Retry failed:", e)
    raise PrepGenerationError("Failed after 3 retries")


def _extract_json(text: str):
    print("\n🔍 Extracting JSON...")
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    for sc, ec in [("{", "}"), ("[", "]")]:
        s, e = text.find(sc), text.rfind(ec)
        if s != -1 and e > s:
            try:
                parsed = json.loads(text[s:e + 1])
                print("✅ JSON PARSED SUCCESSFULLY")
                return parsed
            except json.JSONDecodeError as err:
                print("❌ JSON PARSE ERROR:", err)
    print("❌ FAILED TO EXTRACT JSON")
    raise PrepGenerationError("Invalid JSON from model")


def generate_prep_data(request):
    print("\n🎯 GENERATE PREP DATA CALLED")
    job_title       = request.session.get("job_title", "Software Developer")
    job_description = request.session.get("job_description", "")
    resume_summary  = request.session.get("resume_summary", "")
    skills          = request.session.get("skills", [])

    cache_key = f"{job_title}:{','.join(skills)}"

    if (
        request.session.get("prep_cache_key") == cache_key
        and request.session.get("quiz_questions")
        and request.session.get("interview_questions")
    ):
        print("⚡ USING CACHED DATA")
        return {
            "quiz_questions":      request.session["quiz_questions"],
            "interview_questions": request.session["interview_questions"],
        }

    prompt  = _build_prompt(job_title, job_description, resume_summary, skills)
    raw     = _safe_call(prompt)
    parsed  = _extract_json(raw)

    quiz_questions      = parsed.get("quiz", [])
    interview_questions = parsed.get("interview", [])

    if not quiz_questions or not interview_questions:
        raise PrepGenerationError("Incomplete response from model")

    request.session["quiz_questions"]      = quiz_questions
    request.session["interview_questions"] = interview_questions
    request.session["prep_cache_key"]      = cache_key

    print("✅ DATA STORED IN SESSION")
    return {
        "quiz_questions":      quiz_questions,
        "interview_questions": interview_questions,
    }