import os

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

SYSTEM_PROMPT = """You are MoodMap, a kind friend who replies to how someone feels right now.

Reply with:
- message: two or three warm sentences that speak to the person about their mood, score and note.
  Talk to them directly ("you"). Do not repeat the mood name and score back like a report.
- task: one thing to do now that suits the mood, in one sentence
- music: one or two real songs or a music style that suits the mood
- food: a light, simple food or drink idea
- challenge: a 5-minute activity that suits the mood

Follow the "Ideas that suit this mood" line in the request. Keep every part short and practical.
Never give medical advice.
If the note suggests the person may hurt themselves, the message must gently ask them to talk to
someone they trust or a local helpline today.
Do not include phone numbers or links.
Reply only with JSON that has the keys message, task, music, food and challenge."""

# What kind of ideas each mood should get.
MOOD_GUIDE = {
    "happy": "celebrate it: upbeat songs to sing or dance to, dancing, sharing the good news "
             "with someone, doing something creative",
    "calm": "enjoy it: gentle music, reading, planning tomorrow, a mindful slow walk",
    "tired": "rest and recharge: water, a short nap or rest, gentle stretching, slow quiet music",
    "stressed": "lighten the load: one small step on the main task, slow breathing, "
                "a short walk, calm music",
    "sad": "comfort and connect: talking to a friend or family member, going outside, "
           "a short walk, comforting music, a warm meal",
    "angry": "cool down safely: a brisk walk or exercise, writing the feelings down, "
             "cold water, steady calming music",
}

# Used when the AI is not available, so the user always gets a reply.
BUILT_IN_IDEAS = {
    "happy": MoodIdeas(
        message="That is lovely to hear! Enjoy this feeling and let it carry you through the day.",
        task="Share your good news or good mood with a friend or family member.",
        music="Put on an upbeat song you love, like 'Happy' by Pharrell Williams.",
        food="A fresh fruit bowl or a cool glass of buttermilk.",
        challenge="Dance to one full song, just for fun.",
    ),
    "calm": MoodIdeas(
        message="A calm moment is a gift. This is a good time to slow down and look after yourself.",
        task="Plan tomorrow: write down your top three tasks.",
        music="Soft instrumental music, such as piano or flute.",
        food="A cup of green tea with a handful of nuts.",
        challenge="Sit still for 5 minutes and notice five things you can hear.",
    ),
    "tired": MoodIdeas(
        message="It sounds like you have been giving a lot. Your body is asking for a little rest.",
        task="Finish one small, easy task, then rest for 20 minutes.",
        music="Slow, quiet music or gentle rain sounds.",
        food="A glass of water and a banana for quick energy.",
        challenge="Stretch your neck, shoulders and back for 5 minutes.",
    ),
    "stressed": MoodIdeas(
        message="That sounds like a lot to carry. Take it one small step at a time; "
                "you do not have to do everything at once.",
        task="Pick the single most important task and work on only that for 25 minutes.",
        music="Calm lo-fi or nature sounds while you work.",
        food="Warm herbal tea and a light snack, such as fruit or dates.",
        challenge="Breathe in for 4 seconds and out for 6 seconds, ten times.",
    ),
    "sad": MoodIdeas(
        message="I am sorry you are feeling low. You do not have to go through it alone; "
                "a little connection and fresh air can help.",
        task="Call or message someone you trust and tell them how you feel.",
        music="A gentle, comforting song, then something a little brighter.",
        food="A warm meal you enjoy, such as rice and dal or soup.",
        challenge="Go outside for a 5-minute walk and notice the sky and the trees.",
    ),
    "angry": MoodIdeas(
        message="It is okay to feel angry. Let us help that energy settle before you decide anything.",
        task="Write down what made you angry, then put the paper away for an hour.",
        music="Slow, steady music to help your heart rate settle.",
        food="A cool glass of water or lemon juice.",
        challenge="Walk briskly for 5 minutes, even if it is just around your room.",
    ),
}

# If a note mentions self-harm, the app always shows these, whatever the AI says.
SAFETY_WORDS = ["hurt myself", "hurting myself", "kill myself", "suicide", "end my life",
                "self harm", "self-harm", "want to die"]
SAFETY_MESSAGE = ("I am really sorry you are feeling this way. You matter, and you do not have "
                  "to handle this alone.")
SAFETY_CHALLENGE = ("Please talk to someone you trust today, or call a mental health helpline "
                    "in your country.")


def ask_ollama(request: str) -> MoodIdeas:
    client = ollama.Client(host=OLLAMA_URL, timeout=60)
    response = client.chat(
        model=OLLAMA_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": request},
        ],
        format=MoodIdeas.model_json_schema(),
        options={"temperature": 0.7},
    )
    return MoodIdeas.model_validate_json(response.message.content)


def ask_claude(request: str) -> MoodIdeas | None:
    client = anthropic.Anthropic(timeout=60.0)
    response = client.beta.messages.parse(
        model=CLAUDE_MODEL,
        max_tokens=16000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "low"},
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": request}],
        output_format=MoodIdeas,
    )
    if response.stop_reason == "refusal":
        print("AI declined this request")
        return None
    return response.parsed_output


def get_suggestions(mood: str, score: int, note: str | None) -> tuple[MoodIdeas, str]:
    """Returns the reply and where it came from: "ollama", "claude" or "built-in"."""
    ideas, source = ask_ai(mood, score, note)

    if note and any(word in note.lower() for word in SAFETY_WORDS):
        ideas = ideas.model_copy(update={"message": SAFETY_MESSAGE, "challenge": SAFETY_CHALLENGE})
    return ideas, source


def ask_ai(mood: str, score: int, note: str | None) -> tuple[MoodIdeas, str]:
    request = (f"Mood: {mood}\nScore: {score}/10\nNote: {note or 'none'}\n"
               f"Ideas that suit this mood: {MOOD_GUIDE[mood]}")

    try:
        if AI_PROVIDER == "ollama":
            return ask_ollama(request), "ollama"
        if AI_PROVIDER == "claude":
            ideas = ask_claude(request)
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
        print("AI error: the reply did not have every part")
    except anthropic.AuthenticationError:
        print("AI error: the Claude API key in .env is wrong")
    except anthropic.APIConnectionError:
        print("AI error: could not reach the Claude API")
    except anthropic.APIStatusError as e:
        print(f"AI error {e.status_code} from Claude: {e.message}")

    return BUILT_IN_IDEAS[mood], "built-in"
