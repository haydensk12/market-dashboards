"""Claude writes the video: title, description, tags and narrated scenes with footage searches."""
import json
from pathlib import Path

import anthropic
from pydantic import BaseModel, Field

from .config import CLAUDE_MODEL


class Scene(BaseModel):
    narration: str = Field(description="What the voiceover says during this scene: 1-2 short spoken sentences.")
    footage_queries: list[str] = Field(
        description="2-3 stock-video search phrases (2-4 plain English words each) for literal, "
                    "filmable visuals, most specific first, e.g. 'octopus underwater', 'coral reef'.")


class VideoScript(BaseModel):
    title: str = Field(description="Curiosity-driven YouTube title under 70 characters, no hashtags.")
    description: str = Field(description="1-2 sentence description for the post, no hashtags.")
    hashtags: list[str] = Field(description="3-5 relevant hashtags without the # sign.")
    scenes: list[Scene] = Field(description="5-7 scenes in order.")


SYSTEM = """You write scripts for faceless vertical short-form videos (YouTube Shorts, TikTok, Reels) \
narrated by a text-to-speech voice over free stock footage.

Rules:
- Total narration 95-130 words, so the video lands around 35-50 seconds.
- Scene 1 is the hook: a surprising claim or question that makes people stay. No greetings, no "in this video".
- Plain spoken English, short sentences, no emojis, no stage directions, nothing in brackets. \
Write numbers the way they should be spoken.
- Only state things that are true. Do not invent statistics or quotes.
- End with a punchy final line (a twist, payoff or question), not "like and subscribe".
- Footage queries must describe common, literal visuals a free stock video site would have. \
Favour nature, animals, places, objects and processes; avoid queries centred on recognisable \
people, brands or logos."""


def write_script(prompt: str) -> VideoScript:
    client = anthropic.Anthropic()
    response = client.beta.messages.parse(
        model=CLAUDE_MODEL,
        max_tokens=16000,
        system=SYSTEM,
        messages=[{"role": "user", "content": f"Video idea: {prompt}"}],
        output_format=VideoScript,
        output_config={"effort": "medium"},
        # If a request is ever declined by a safety check, the API retries it on a fallback model.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if response.stop_reason != "end_turn" or response.parsed_output is None:
        raise RuntimeError(f"Claude did not return a usable script (stop_reason={response.stop_reason})")
    return response.parsed_output


def task_brief(prompt: str, out_path: str) -> str:
    """Instructions for Claude Code (subscription, no API key) to write the script file itself."""
    schema = json.dumps(VideoScript.model_json_schema(), indent=2)
    return f"""{SYSTEM}

Video idea: {prompt}

Write the script as a single JSON object to the file `{out_path}`, matching this JSON Schema exactly \
(no extra keys, no comments, no markdown fences). Write only that file; do not change any other file.

{schema}
"""


def load_script(path: Path) -> VideoScript:
    """Use a script someone (or a Claude Code task) already wrote, instead of calling the API."""
    return VideoScript.model_validate(json.loads(path.read_text(encoding="utf-8")))
