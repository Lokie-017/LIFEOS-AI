from groq import Groq

from backend.config import settings


def analyze_decision(decision: str, context: str | None = None) -> str:
    if not settings.GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is missing")
    if not decision.strip():
        raise ValueError("Decision description cannot be empty")

    client = Groq(
        api_key=settings.GROQ_API_KEY,
        timeout=settings.GROQ_TIMEOUT_SECONDS,
    )
    prompt = f"""
Help the user analyze this decision. Do not make the decision for them.
Present options, benefits, risks, constraints, missing information,
short-term consequences, and long-term consequences.
Use clear, practical language and distinguish assumptions from facts.

Decision:
{decision.strip()}

Available context:
{context or "No additional context was provided."}
"""
    response = client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=[
            {
                "role": "system",
                "content": "You are LIFEOS decision support. Never claim certainty or make the final choice.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.3,
        max_completion_tokens=900,
    )
    answer = response.choices[0].message.content
    if not answer:
        raise RuntimeError("Groq returned an empty decision analysis.")
    return answer
