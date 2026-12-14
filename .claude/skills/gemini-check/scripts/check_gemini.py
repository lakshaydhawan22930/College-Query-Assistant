# Checks the Gemini setup with ONE tiny request and explains any error in plain words (used by the gemini-check skill).
#   cd backend; .\venv\Scripts\python.exe ..\.claude\skills\gemini-check\scripts\check_gemini.py
import sys

sys.path.insert(0, ".")  # run from backend/ so "app" can be imported

from google import genai  # noqa: E402
from google.genai import types  # noqa: E402

from app import config  # noqa: E402

MEANINGS = {
    400: "The key is invalid, or the request was rejected. Copy the key again from https://aistudio.google.com/apikey",
    401: "The key is not accepted. Create a new one in AI Studio.",
    403: "This key's project isn't allowed to use this model. Check the key's project in AI Studio.",
    404: "This model name doesn't exist (or isn't available to you). Set GEMINI_MODEL to e.g. gemini-3.5-flash-lite.",
    429: "Free-tier limit reached. Wait (per-minute limits) or try after midnight Pacific time (daily limit). "
         "The chatbot keeps working with the plain reply meanwhile.",
}


def main():
    print(f"- API key set: {'yes' if config.GEMINI_API_KEY else 'NO'}")  # never print the key itself
    print(f"- Model: {config.GEMINI_MODEL}")
    if not config.GEMINI_API_KEY:
        print("RESULT: not configured. Put GEMINI_API_KEY=... in backend/.env (the chatbot uses the plain reply until then).")
        return

    try:
        client = genai.Client(api_key=config.GEMINI_API_KEY, http_options=types.HttpOptions(timeout=15_000))
        response = client.models.generate_content(model=config.GEMINI_MODEL, contents="Reply with the single word OK.")
        print(f"- Reply: {(response.text or '').strip()[:50]!r}")
        print("RESULT: working. The chatbot will use AI replies.")
    except Exception as error:
        code = getattr(error, "code", None)
        print(f"- Error: {type(error).__name__} {code or ''}")
        print(f"RESULT: not working. {MEANINGS.get(code, 'Network problem or Google outage. Check your internet and try again.')}")


if __name__ == "__main__":
    main()
