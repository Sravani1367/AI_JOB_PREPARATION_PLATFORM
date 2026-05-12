from transformers import pipeline

summarizer = pipeline(
    "summarization",
    model="t5-small"
)

def summarize_resume(text):

    text = text[:2000]

    summary = summarizer(
        text,
        max_length=120,
        min_length=40,
        do_sample=False
    )

    return summary[0]["summary_text"]