from langchain_google_genai import ChatGoogleGenerativeAI

from config.settings import Settings, get_settings


def validate_api_keys(settings: Settings) -> None:
    """Ensure required API keys are present before calling external services."""
    if not settings.google_api_key or settings.google_api_key == "your_google_api_key_here":
        raise ValueError("Missing GOOGLE_API_KEY in .env file.")
    if settings.langchain_tracing_v2.lower() == "true" and (
        not settings.langchain_api_key
        or settings.langchain_api_key == "your_langsmith_api_key_here"
    ):
        raise ValueError("LANGCHAIN_TRACING_V2 is true, but LANGCHAIN_API_KEY is missing in .env.")


def test_llm_connection() -> None:
    """Send a single greeting to Gemini to verify model access and LangSmith tracing."""
    settings = get_settings()
    validate_api_keys(settings)

    model = ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        google_api_key=settings.google_api_key,
        temperature=0,
    )
    response = model.invoke("Reply with: Connection successful!")
    print("Model reply:", response.content)
    print("LangSmith project:", settings.langchain_project)


if __name__ == "__main__":
    try:
        test_llm_connection()
    except Exception as exc:
        print(f"Setup check failed: {exc}")
        raise SystemExit(1)
