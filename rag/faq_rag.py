import math
from functools import lru_cache
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings

from config.settings import get_settings
from prompts.templates import RAG_SYSTEM_PROMPT

FAQ_PATH = Path(__file__).resolve().parent.parent / "data" / "faq_prices.txt"
EMBEDDING_MODEL = "gemini-embedding-001"


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Compute cosine similarity between two numeric vectors."""
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


@lru_cache(maxsize=1)
def _load_faq_index() -> tuple[list[str], list[list[float]]]:
    """Load FAQ lines and cache their embeddings in memory."""
    if not FAQ_PATH.exists():
        raise FileNotFoundError(f"FAQ file not found: {FAQ_PATH}")
    lines = [line.strip() for line in FAQ_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]
    settings = get_settings()
    embedder = GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL, google_api_key=settings.google_api_key)
    vectors = embedder.embed_documents(lines)
    return lines, vectors


def retrieve_faq_lines(question: str, top_k: int = 3) -> list[str]:
    """Return the top_k most relevant FAQ lines for the given question."""
    lines, vectors = _load_faq_index()
    settings = get_settings()
    embedder = GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL, google_api_key=settings.google_api_key)
    query_vec = embedder.embed_query(question)
    scored = sorted(
        zip(lines, vectors),
        key=lambda item: cosine_similarity(query_vec, item[1]),
        reverse=True,
    )
    return [line for line, _ in scored[:top_k]]


def answer_faq_question(question: str) -> str | None:
    """Answer a customer question from the FAQ, or return None if unknown."""
    try:
        top_lines = retrieve_faq_lines(question)
        context = "\n".join(f"- {line}" for line in top_lines)
        settings = get_settings()
        model = ChatGoogleGenerativeAI(model=settings.gemini_model, google_api_key=settings.google_api_key)
        messages = [
            SystemMessage(content=RAG_SYSTEM_PROMPT.format(context=context)),
            HumanMessage(content=question),
        ]
        reply = model.invoke(messages)
        text = str(reply.content[0]["text"] if isinstance(reply.content, list) else reply.content).strip()
        return None if "UNKNOWN" in text.upper() else text
    except Exception as exc:
        # Escalate to human on any RAG error instead of guessing.
        print(f"RAG error (escalating to human): {exc}")
        return None


if __name__ == "__main__":
    for q in ["What is the visiting charge?", "How much will the repair cost for my broken motor?"]:
        print(f"Q: {q}")
        print(f"A: {answer_faq_question(q)}\n")
