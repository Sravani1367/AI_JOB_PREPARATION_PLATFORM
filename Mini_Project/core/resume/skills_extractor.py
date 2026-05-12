import spacy
from spacy.matcher import PhraseMatcher

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

from .skills_dataset import SKILLS


nlp = spacy.load("en_core_web_sm")

matcher = PhraseMatcher(nlp.vocab, attr="LOWER")

patterns = [nlp.make_doc(skill) for skill in SKILLS]

matcher.add("SKILLS", patterns)

# semantic model
model = SentenceTransformer("all-MiniLM-L6-v2")


def phrase_match_skills(text):

    doc = nlp(text)

    matches = matcher(doc)

    skills = set()

    for match_id, start, end in matches:
        skill = doc[start:end].text.lower()
        skills.add(skill)

    return skills


def semantic_skill_match(text):

    text_embedding = model.encode([text])[0]

    skill_embeddings = model.encode(SKILLS)

    scores = cosine_similarity([text_embedding], skill_embeddings)[0]

    detected = []

    for i, score in enumerate(scores):

        if score > 0.35:
            detected.append(SKILLS[i])

    return set(detected)


def extract_skills(text):

    phrase_skills = phrase_match_skills(text)

    semantic_skills = semantic_skill_match(text)

    all_skills = phrase_skills.union(semantic_skills)

    return sorted(list(all_skills))