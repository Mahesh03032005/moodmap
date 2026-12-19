import anthropic
from dotenv import load_dotenv

from app.schemas import SuggestionOut

load_dotenv()

client = anthropic.Anthropic(timeout=60.0)

MODEL = "claude-opus-5-5"

SYSTEM_PROMPT = """You are MoodMap, a kind helper that suggests small, practical next steps \
based on how someone feels right now.

Give exactly four suggestions, each one or two short sentences:
- task: one useful thing to do in about 25 minutes or less
- music: a style of music or a well-known song that fits the mood
- food: a light, simple food or drink idea
- challenge: a 5-minute wellbeing challenge (breathing, stretching, writing, a short walk)

Match the mood and score: calm and gentle for low scores, energising for high ones.
Use the person's note if there is one. Never give medical advice.
If the note suggests the person may hurt themselves, make the challenge to reach out
to someone they trust or a local helpline today."""


def get_suggestions(mood: str, score: int, note: str | None) -> SuggestionOut | None:
    message = f"Mood: {mood}\nScore: {score}/10\nNote: {note or 'none'}"

    try:
        response = client.beta.messages.parse(
            model=MODEL,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "low"},
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": message}],
            output_format=SuggestionOut,
        )
    except anthropic.APIConnectionError:
        print("AI error: no internet connection")
        return None
    except anthropic.AuthenticationError:
        print("AI error: the API key in .env is wrong")
        return None
    except anthropic.APIStatusError as e:
        print(f"AI error {e.status_code}: {e.message}")
        return None

    if response.stop_reason == "refusal":
        print("AI declined this request")
        return None
    return response.parsed_output
