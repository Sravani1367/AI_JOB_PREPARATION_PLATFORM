"""
recommender.py

Ranks jobs against a resume using TF-IDF cosine similarity.
No LLM, no external API, no heavy model downloads.
Uses _full_description (if available) for richer ranking.
"""

import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def rank_jobs(resume_text: str, jobs: list[dict]) -> list[dict]:
    """
    Rank jobs by TF-IDF cosine similarity to the resume.

    Args:
        resume_text: Full extracted resume text
        jobs: List of job dicts with 'description' (and optionally '_full_description')

    Returns:
        Jobs sorted by match score descending, each with 'score' and 'matched_skills'.
    """
    if not jobs:
        return []

    # Prefer full description for ranking if available
    descriptions = [
        job.get("_full_description") or job.get("description", "")
        for job in jobs
    ]

    corpus = [resume_text] + descriptions
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    tfidf_matrix = vectorizer.fit_transform(corpus)

    resume_vec = tfidf_matrix[0]
    job_vecs   = tfidf_matrix[1:]
    scores     = cosine_similarity(resume_vec, job_vecs)[0]

    # Top terms from resume for matched skill display
    feature_names = vectorizer.get_feature_names_out()
    resume_arr    = resume_vec.toarray()[0]
    top_indices   = resume_arr.argsort()[::-1][:40]
    resume_terms  = set(feature_names[i] for i in top_indices if resume_arr[i] > 0)

    for i, job in enumerate(jobs):
        job["score"] = float(scores[i])
        job_text = (job.get("_full_description") or job.get("description", "")).lower()
        job["matched_skills"] = [
            t for t in resume_terms
            if t in job_text and len(t) > 2
        ][:6]

    jobs.sort(key=lambda x: x["score"], reverse=True)
    return jobs