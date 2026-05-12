import pdfplumber
from django.shortcuts import render

from .skills_extractor import extract_skills
from .resume_summarizer import summarize_resume

from jobs.job_fetcher import fetch_jobs
from jobs.job_ranker import rank_jobs


def upload_resume(request):

    context = {}

    if request.method == "POST":

        pdf_file = request.FILES["resume"]

        text = ""

        with pdfplumber.open(pdf_file) as pdf:
            for page in pdf.pages:
                if page.extract_text():
                    text += page.extract_text()

        # Extract skills
        skills = extract_skills(text)

        # Generate AI summary
        resume_summary = summarize_resume(text)

        # Use first skill for job search
        role = skills[0] if skills else "software engineer"

        # Get selected locations
        locations = request.POST.getlist("locations")

        all_jobs = []

        for loc in locations:
            jobs, source = fetch_jobs(role, loc, 10)
            all_jobs.extend(jobs)

        if len(all_jobs) > 0:
            ranked_jobs = rank_jobs(text, all_jobs)
            context["jobs"] = ranked_jobs[:10]
        else:
            context["jobs"] = []

        context["skills"] = skills
        context["resume_summary"] = resume_summary

        # ── Save to session so interview & quiz pages can access the data ──
        request.session["resume_summary"] = resume_summary
        request.session["skills"] = list(skills)
        request.session["resume_text"] = text[:3000]  # store first 3000 chars

        # Pick the top job for interview/quiz context
        if context["jobs"]:
            top_job = context["jobs"][0]
            request.session["job_title"] = top_job.get("title", "Software Engineer")
            request.session["job_description"] = top_job.get(
                "_full_description", top_job.get("description", "")
            )
        else:
            request.session["job_title"] = role.title()
            request.session["job_description"] = ""

    return render(request, "upload_resume.html", context)
