import os
import random

import anthropic
import httpx
import ollama
from dotenv import load_dotenv
from pydantic import ValidationError

from app.schemas import MoodIdeas

load_dotenv()

# Which AI to use: "ollama" (free, runs on this computer) or "claude" (paid API).
AI_PROVIDER = os.getenv("AI_PROVIDER", "ollama").lower()

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
CLAUDE_MODEL = "claude-opus-5-5"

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
to someone they trust or a local helpline today.
Do not include phone numbers or links.
Reply only with JSON that has the keys task, music, food and challenge."""

# If a note mentions self-harm, the app always shows this challenge, whatever the AI says.
SAFETY_WORDS = ["hurt myself", "hurting myself", "kill myself", "suicide", "end my life",
                "self harm", "self-harm", "want to die"]
SAFETY_CHALLENGE = ("Please talk to someone you trust today, or call a mental health helpline "
                    "in your country. You do not have to handle this alone.")

# Used when the AI is not available, so the user always gets some ideas.
BUILT_IN_IDEAS = {
    "happy": MoodIdeas(
        task="Use this energy on one task you have been putting off, for 25 minutes.",
        music="Upbeat songs you love, to keep the good mood going.",
        food="A fresh fruit bowl or a glass of buttermilk.",
        challenge="Send a short thank-you message to someone who helped you recently.",
    ),
    "calm": MoodIdeas(
        task="Plan tomorrow: write down your top three tasks.",
        music="Soft instrumental music, such as piano or flute.",
        food="A cup of green tea with a handful of nuts.",
        challenge="Sit still for 5 minutes and notice five things you can hear.",
    ),
    "tired": MoodIdeas(
        task="Do one small, easy task, then rest for 20 minutes.",
        music="Slow, quiet music or gentle rain sounds.",
        food="A glass of water and a banana for quick energy.",
        challenge="Stretch your neck, shoulders and back for 5 minutes.",
    ),
    "stressed": MoodIdeas(
        task="Pick the single most important task and work on only that for 25 minutes.",
        music="Calm lo-fi or nature sounds while you work.",
        food="Warm herbal tea and a light snack, such as fruit or dates.",
        challenge="Breathe in for 4 seconds and out for 6 seconds, ten times.",
    ),
    "sad": MoodIdeas(
        task="Tidy one small space, like your desk, for 15 minutes.",
        music="Gentle songs that comfort you, then something a little brighter.",
        food="A warm meal you enjoy, such as rice and dal or soup.",
        challenge="Call or message one person you trust and tell them how you feel.",
    ),
    "angry": MoodIdeas(
        task="Write down what made you angry, then put the paper away for an hour.",
        music="Slow, steady music to help your heart rate settle.",
        food="A cool glass of water or lemon juice.",
        challenge="Walk briskly for 5 minutes, even if it is just around your room.",
    ),
}


def ask_ollama(message: str) -> MoodIdeas:
    client = ollama.Client(host=OLLAMA_URL, timeout=60)
    response = client.chat(
        model=OLLAMA_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": message},
        ],
        format=MoodIdeas.model_json_schema(),
        options={"temperature": 0.7},
    )
    return MoodIdeas.model_validate_json(response.message.content)


def ask_claude(message: str) -> MoodIdeas | None:
    client = anthropic.Anthropic(timeout=60.0)
    response = client.beta.messages.parse(
        model=CLAUDE_MODEL,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "low"},
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": message}],
        output_format=MoodIdeas,
    )
    if response.stop_reason == "refusal":
        print("AI declined this request")
        return None
    return response.parsed_output


def get_suggestions(mood: str, score: int, note: str | None) -> tuple[MoodIdeas, str]:
    """Returns the four ideas and where they came from: "ollama", "claude" or "built-in"."""
    ideas, source = ask_ai(mood, score, note)

    if note and any(word in note.lower() for word in SAFETY_WORDS):
        ideas = ideas.model_copy(update={"challenge": SAFETY_CHALLENGE})
    return ideas, source


def ask_ai(mood: str, score: int, note: str | None) -> tuple[MoodIdeas, str]:
    message = f"Mood: {mood}\nScore: {score}/10\nNote: {note or 'none'}"

    try:
        if AI_PROVIDER == "ollama":
            return ask_ollama(message), "ollama"
        if AI_PROVIDER == "claude":
            ideas = ask_claude(message)
            if ideas is not None:
                return ideas, "claude"
        else:
            print(f"AI_PROVIDER '{AI_PROVIDER}' is not known. Use 'ollama' or 'claude'.")
    except ConnectionError:
        print("AI error: Ollama is not running. Start the Ollama app.")
    except ollama.ResponseError as e:
        print(f"AI error from Ollama: {e.error}")
    except (ollama.RequestError, httpx.HTTPError) as e:
        print(f"AI error: could not reach Ollama ({e})")
    except ValidationError:
        print("AI error: the reply did not have all four ideas")
    except anthropic.AuthenticationError:
        print("AI error: the Claude API key in .env is wrong")
    except anthropic.APIConnectionError:
        print("AI error: could not reach the Claude API")
    except anthropic.APIStatusError as e:
        print(f"AI error {e.status_code} from Claude: {e.message}")

    return BUILT_IN_IDEAS[mood], "built-in"
