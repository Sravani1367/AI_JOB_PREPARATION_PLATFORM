from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

model = SentenceTransformer("all-MiniLM-L6-v2")


def rank_jobs(resume_text, jobs):

    descriptions = []

    for job in jobs:
        descriptions.append(job["_full_description"])

    if len(descriptions) == 0:
        return []

    texts = [resume_text] + descriptions

    embeddings = model.encode(texts)

    resume_embedding = embeddings[0]
    job_embeddings = embeddings[1:]

    scores = cosine_similarity([resume_embedding], job_embeddings)[0]

    for i in range(len(jobs)):
        jobs[i]["score"] = float(scores[i])

    jobs.sort(key=lambda x: x["score"], reverse=True)

    return jobs