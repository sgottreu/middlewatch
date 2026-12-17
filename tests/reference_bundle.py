"""Stand-in narration and shot plans for the reference bundle.

`stories/amberlight/the-cracked-beam` is tracked as text only: `.gitignore`
keeps every story's `audio/` and `images/` out of git, and the real
`NN.timeline.json` and `images/scenes.json` exist only on the machine that
recorded the story. Tests that need narration or shots get these instead,
built from the tracked chapter text, so a fresh checkout and Scott's own run the
same suite against the same data.

The timeline goes through the actor's own `_plan` and `announcement`, so it
carries the same units, heading, chapter hash and casting that `record` checks
for staleness. Only the timings are made up: every word lasts `MS_PER_WORD`,
which is the pipeline's assumed 150 wpm, plus the actor's gap at a change of
voice and its silence at a scene break.
"""
from __future__ import annotations

import json
import re

from story_pipeline.agents import actor
from story_pipeline.bundle import Bundle

MS_PER_WORD = 400            # 150 wpm
SENTENCE_END = re.compile(r"(?<=[.!?…”])\s+")


def timeline(cfg: dict, b: Bundle, n: int) -> dict:
    """What `actor.record_chapter` would write for chapter n, without the audio."""
    gap_ms = cfg["casting"]["gap_ms"]
    break_ms = cfg["casting"].get("break_ms", 2000)
    voices = b.pinned("voices")
    solo = actor.solo_voice(cfg, voices)
    said = actor.announcement(cfg, b, n)
    plan = actor._plan({**b.chapter(n), "_announcement": said}, 2400, solo=solo)

    sentences: list[dict] = []
    cursor = 0
    chars = 0
    for i, unit in enumerate(plan):
        if unit["speaker"] == actor.BREAK:
            cursor += break_ms
            continue
        voice = solo or voices.get(unit["speaker"], voices["narrator"])
        chars += len(unit["text"])
        for text in SENTENCE_END.split(unit["text"].strip()):
            length = MS_PER_WORD * len(text.split())
            sentences.append({"start_ms": cursor, "end_ms": cursor + length, "text": text,
                              "speaker": unit["speaker"], "voice": voice})
            cursor += length
        nxt = plan[i + 1] if i + 1 < len(plan) else None
        if nxt and nxt["speaker"] not in (unit["speaker"], actor.BREAK):
            cursor += gap_ms

    return {"n": n, "chapter_hash": b.chapter_hash(n), "announcement": said,
            "duration_ms": cursor, "billed_units": chars, "unit": "characters",
            "provider": "elevenlabs", "voices": voices, "sentences": sentences}


def write_timelines(cfg: dict, b: Bundle) -> None:
    """Every chapter's timeline, plus an empty stand-in mp3 beside it."""
    for n in b.chapter_numbers():
        b.timeline_path(n).parent.mkdir(parents=True, exist_ok=True)
        b.timeline_path(n).write_text(json.dumps(timeline(cfg, b, n), indent=2) + "\n")
        b.audio_path(n).write_bytes(b"x")


def write_scenes(cfg: dict, b: Bundle) -> None:
    """`images/scenes.json` as `design` leaves it: one cached shot plan a chapter.

    `scenes_per_chapter` shots, spread evenly over the chapter's sentences and
    stamped with its chapter hash, so `design` keeps them instead of planning
    again. No images: those are drawn by the test's fake Gemini client.
    """
    k = b.pinned("scenes_per_chapter") or cfg["gemini"].get("scenes_per_chapter") or 4
    scenes = {}
    for n in b.chapter_numbers():
        t = timeline(cfg, b, n)
        last = len(t["sentences"]) - 1
        shots = []
        for i in range(k):
            idx = round(i * last / max(k - 1, 1)) if i else 0
            s = t["sentences"][idx]
            shots.append({"sentence_index": idx, "at_ms": s["start_ms"],
                          "prompt": f"Chapter {n}, shot {i + 1}: {s['text'][:80]}",
                          "image": str(b.scene_image(n, i).relative_to(b.root))})
        scenes[str(n)] = {"n": n, "chapter_hash": t["chapter_hash"], "shots": shots}
    b.scenes_path.parent.mkdir(parents=True, exist_ok=True)
    b.scenes_path.write_text(json.dumps(scenes, indent=2) + "\n")
