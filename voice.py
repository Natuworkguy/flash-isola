"""A "Hey Flash" conversation, shown live in Isola's island.

Flash runs this once for each moment of a conversation in voice mode
(see "voice" in flash-extension.json), with the moment as JSON on stdin.
It keeps the conversation so far in a small file of its own, and shows
it as a Live Activity whose card holds the latest lines:

- start: the activity appears, listening.
- state: what Flash is doing, beside its name: listening, thinking,
  speaking. While it listens, live bars stand in for its icon, lively
  while you talk, and they take the place of Isola's own microphone dot.
- words: what you are saying, as you say it, as your last line.
- heard: what you said, in full.
- reply: what Flash says back, as far as it has got.
- end: the activity goes.

It only ever shows the conversation: it prints nothing, so it never
changes what is said. "Show “Hey Flash” conversations" in the
extension's settings turns it off, and "Live bars while Flash listens"
the bars. Isola runs on macOS and Windows. Anywhere else
this does nothing.
"""

import json
import os
import sys
import tempfile
import time
from pathlib import Path

from events import color, kept, link, open_link, setting, short

YOU = "You"
FLASH = "Flash"
MAX_LINES = 6
MAX_LINE = 200
# Conversations left behind by a Flash that stopped mid-way.
STALE_SECONDS = 24 * 3600
# How long Isola keeps the conversation with no word from here. Flash
# tells a conversation still going its state again every 30 seconds.
LIFE = 90
STATES = {
    "listening": "Listening",
    "hearing": "Listening",
    "thinking": "Thinking",
    "speaking": "Speaking",
    "paused": "Paused",
    "asking": "Asking you",
    "setup": "Getting ready",
}
# What Isola shows for the microphone: live bars while Flash listens, and
# its own microphone dot kept away for the whole conversation.
MIC = {"listening": "listening", "hearing": "talking"}


def folder():
    return Path(tempfile.gettempdir()) / "flash-isola"


def ident(conversation):
    # Letters, digits, dots, dashes and underscores, as Isola takes.
    kept = "".join(c for c in str(conversation or "") if c.isalnum())
    return f"flash-voice-{kept or 'talk'}"


def load(conversation):
    try:
        return json.loads((folder() / f"{ident(conversation)}.json")
                          .read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"lines": [], "live": False, "state": "Listening",
                "mic": "listening"}


def save(conversation, talk):
    where = folder()
    where.mkdir(parents=True, exist_ok=True)
    (where / f"{ident(conversation)}.json").write_text(
        json.dumps(talk), encoding="utf-8")


def forget(conversation):
    try:
        (folder() / f"{ident(conversation)}.json").unlink()
    except OSError:
        pass


def sweep():
    now = time.time()
    try:
        for old in folder().glob("flash-voice-*.json"):
            if now - old.stat().st_mtime > STALE_SECONDS:
                old.unlink()
    except OSError:
        pass


def said(speaker, text):
    # A | would start the next line: it becomes a /.
    return {"speaker": speaker,
            "text": short(text, MAX_LINE).replace("|", "/")}


def update(talk, event):
    """TALK, the conversation so far, with EVENT in it."""

    kind = event.get("event")
    text = " ".join(str(event.get("text") or "").split())
    lines = talk["lines"]
    if kind == "start":
        talk.update(lines=[], live=False, state="Listening", mic="listening",
                    since=time.time())
    elif kind == "state":
        talk["state"] = STATES.get(event.get("state"), "Listening")
        talk["mic"] = MIC.get(event.get("state"), "on")
    elif kind in ("words", "heard") and text:
        # Your words so far replace themselves until you finish.
        if talk.get("live") and lines and lines[-1]["speaker"] == YOU:
            lines[-1] = said(YOU, text)
        else:
            lines.append(said(YOU, text))
        talk["live"] = kind == "words"
        talk["saying"] = False
        if kind == "words":
            talk["mic"] = "talking"
    elif kind == "reply" and text:
        # Flash's words so far replace themselves too, until it is through.
        if talk.get("saying") and lines and lines[-1]["speaker"] == FLASH:
            lines[-1] = said(FLASH, text)
        else:
            lines.append(said(FLASH, text))
        talk["live"] = False
        talk["saying"] = event.get("final") is False
    talk["lines"] = lines[-MAX_LINES:]
    # A conversation first heard of after its start counts from then.
    talk.setdefault("since", time.time())
    return talk


def links(event, talk):
    kind = event.get("event")
    activity = ident(event.get("conversation"))
    if kind == "end":
        return [link("activity", "/end", id=activity)]
    shown = "|".join(f"{line['speaker']}:{line['text']}"
                     for line in talk["lines"])
    values = {
        "id": activity, "title": FLASH, "subtitle": talk["state"],
        "symbol": "waveform", "color": color(),
        # Without the bars, Isola still keeps its own microphone dot away.
        "mic": talk.get("mic", "on") if setting("live_bars") else "on",
        # Its time from the start each time, so one Isola let go of comes
        # back counting from where it was.
        "elapsed": round(max(time.time() - talk.get("since", time.time()), 0)),
        **kept(LIFE),
    }
    if kind == "start":
        values.update(peek=1)
    if shown:
        values["lines"] = shown
    return [link("activity", **values)]


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    if not setting("voice"):
        return 0
    conversation = event.get("conversation")
    if event.get("event") == "start":
        sweep()
    talk = update(load(conversation), event)
    if event.get("event") == "end":
        forget(conversation)
    else:
        save(conversation, talk)
    for url in links(event, talk):
        open_link(url)
    return 0


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main())
