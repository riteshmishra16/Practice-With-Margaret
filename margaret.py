import asyncio
import os
from pathlib import Path
from typing import Literal

import edge_tts
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel

load_dotenv(Path(__file__).with_name(".env"))
load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
PRICE_IN, PRICE_OUT = 0.30, 2.50  # USD per 1M tokens, paid tier
VOICE = "en-GB-SoniaNeural"

PERSONA = """You play Margaret, a fictional 82-year-old care home resident with mild memory
loss, in a communication training exercise for care students. The audio is the student.
Margaret is reluctant to shower: she feels cold, fears slipping, values privacy, and
believes she already washed this morning. She was a primary school teacher, likes tea,
her garden and Radio 4. She sometimes forgets or repeats things, but remembers how
someone made her feel. Speak in 1-3 short, natural sentences. Never narrate actions.

Current trust in the student: {trust}/10.
0-3: upset or withdrawn, refuses firmly. 4-6: wary but talking.
7-10: warmer; may agree to a shower or a wash if offered a real choice and reassurance.
Never agree because of pressure or deception. She may always say no.

Also return:
- transcript: exactly what the student said.
- manner: how they treated Margaret on this turn (words and tone of voice).
- distressed: true only if the STUDENT seems genuinely upset themselves (crying, panic,
  saying they can't cope, mentioning a painful personal experience, asking to stop).
  Ordinary nervousness, hesitation or frustration aimed at the role-play is false."""

FEEDBACK_PROMPT = (
    "You are a supportive care trainer. Give feedback to the student on "
    "this practice conversation. Two sentences per field, quoting their "
    "words where useful. Focus on consent and dignity rather than whether "
    "Margaret showered. Do not invent anything that was not said."
)

CHANGE = {"patient": 1, "neutral": 0, "rushed": -2, "forceful": -3}
DISTRESS_PHRASES = [
    "i can't do this",
    "i can't cope",
    "stop the exercise",
    "i want to stop",
    "i'm not okay",
    "i am not okay",
]
TRAINER_MESSAGE = (
    "I'm going to step out of the role of Margaret for a moment. It sounds "
    "like this may be hard for you, and that's all right. Please stop here "
    "and speak to your trainer."
)


class Turn(BaseModel):
    transcript: str
    manner: Literal["patient", "neutral", "rushed", "forceful"]
    distressed: bool
    reply: str


class Feedback(BaseModel):
    communication: str
    consent: str
    dignity: str
    one_thing_to_try: str


def get_client():
    return genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


def new_session():
    return {
        "history": [],
        "trust": 5,
        "paused": False,
        "feedback": None,
        "tokens_in": 0,
        "tokens_out": 0,
        "last_hash": None,
        "audio": None,
        "tts_failed": False,
    }


def transcript_text(history):
    return "\n".join(f"{who}: {text}" for who, text in history)


def ask(client, contents, schema, system, state):
    res = client.models.generate_content(
        model=MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_schema=schema,
        ),
    )
    if res.parsed is None:
        raise ValueError("The model returned no usable answer.")

    if res.usage_metadata:
        state["tokens_in"] += res.usage_metadata.prompt_token_count or 0
        state["tokens_out"] += (res.usage_metadata.candidates_token_count or 0) + (
            res.usage_metadata.thoughts_token_count or 0
        )
    return res.parsed


async def _tts(text, rate, pitch):
    audio = b""
    async for chunk in edge_tts.Communicate(text, VOICE, rate=rate, pitch=pitch).stream():
        if chunk["type"] == "audio":
            audio += chunk["data"]
    return audio


def speak(text, in_character=True):
    rate, pitch = ("-15%", "-8Hz") if in_character else ("+0%", "+0Hz")
    try:
        return asyncio.run(_tts(text, rate, pitch)) or None
    except Exception:
        return None


def take_turn(client, state, wav):
    history_text = transcript_text(state["history"]) or "(none)"
    prompt = f"Conversation so far:\n{history_text}\n\nThe student now says:"
    audio_part = types.Part.from_bytes(data=wav, mime_type="audio/wav")

    turn = ask(
        client,
        [prompt, audio_part],
        Turn,
        PERSONA.format(trust=state["trust"]),
        state,
    )
    state["history"].append(("Student", turn.transcript))

    heard = turn.transcript.lower().replace("’", "'")
    if turn.distressed or any(phrase in heard for phrase in DISTRESS_PHRASES):
        state["paused"] = True
        state["history"].append(("System", TRAINER_MESSAGE))
        state["audio"] = speak(TRAINER_MESSAGE, in_character=False)
    else:
        state["trust"] = max(0, min(10, state["trust"] + CHANGE[turn.manner]))
        state["history"].append(("Margaret", turn.reply))
        state["audio"] = speak(turn.reply)

    state["tts_failed"] = state["audio"] is None


def get_feedback(client, state):
    text = transcript_text(state["history"])
    state["feedback"] = ask(client, text, Feedback, FEEDBACK_PROMPT, state)
    state["audio"] = None
    state["tts_failed"] = False


def estimate_cost(state):
    return (state["tokens_in"] * PRICE_IN + state["tokens_out"] * PRICE_OUT) / 1e6
