"""Flash's progress, shown in Isola's island.

Flash runs this once for each milestone of a request, with the event as
JSON on stdin (see "events" in flash-extension.json). It turns each one
into an isola:// link and opens it:

- turn-start: a Live Activity for the request, its time counting up.
- plan: the plan as the activity's checklist, ticking off as it goes.
- ask: a banner, since Flash is waiting on your yes or no.
- turn-end: a banner saying it finished, or why it stopped, and the
  activity ends.

Isola runs on macOS and Windows. Anywhere else this does nothing.
"""

import json
import os
import subprocess  # nosec B404
import sys
from urllib.parse import quote

# Flash's own colour.
COLOR = "d97757"
MAX_STEPS = 12
MAX_TEXT = 80


def short(text, limit=MAX_TEXT):
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def link(kind, path="", **values):
    """An isola:// link: KIND is notify or activity."""

    query = "&".join(
        f"{key}={quote(str(value), safe='')}"
        for key, value in values.items()
        if value is not None
    )
    return f"isola://{kind}{path}?{query}"


def activity_id(event):
    # Letters, digits, dots, dashes and underscores, as Isola takes.
    turn = "".join(c for c in str(event.get("turn") or "") if c.isalnum())
    return f"flash-{turn or 'turn'}"


def steps_of(event):
    """The plan as Isola's steps: done:, active: or todo:, then the text.
    A | splits steps there, so one in a step's text becomes a /."""

    out = []
    for step in (event.get("steps") or [])[:MAX_STEPS]:
        status = step.get("status")
        word = status if status in ("done", "active") else "todo"
        text = short(step.get("text"), 60).replace("|", "/")
        out.append(f"{word}:{text}")
    return "|".join(out)


def links(event):
    """The links one event opens, in order."""

    kind = event.get("event")
    what = short(event.get("title") or event.get("request") or "Working", 60)
    ident = activity_id(event)

    if kind == "turn-start":
        return [link(
            "activity", id=ident, title="Flash", subtitle=what,
            symbol="bolt.fill", color=COLOR, elapsed=0, peek=1,
        )]

    if kind == "plan":
        done, total = int(event.get("done") or 0), int(event.get("total") or 0)
        return [link(
            "activity", id=ident, title="Flash", subtitle=what,
            symbol="checklist", color=COLOR, steps=steps_of(event),
            progress=round(done / total, 3) if total else "",
            trailing=f"{done}/{total}" if total else "",
        )]

    if kind == "ask":
        question = str(event.get("question") or "").strip()
        head, _, rest = question.partition("\n")
        return [
            link("activity", id=ident, trailing="?"),
            link(
                "notify", title="Flash needs you", text=short(head or what),
                symbol="questionmark.circle.fill", color="orange",
                duration=8, sound="Glass",
            ),
        ]

    if kind == "turn-end":
        if event.get("ok"):
            said = link(
                "notify", title="Flash finished",
                text=short(event.get("summary") or what),
                symbol="checkmark.circle.fill", color="green", duration=6,
            )
        else:
            said = link(
                "notify", title="Flash stopped",
                text=short(event.get("error") or "Stopped."),
                symbol="xmark.octagon.fill", color="red", duration=6,
            )
        return [said, link("activity", "/end", id=ident)]

    return []


def open_link(url):
    if sys.platform == "darwin":
        # -g: Flash's window stays in front.
        subprocess.run(["open", "-g", url], check=False)  # nosec B603 B607
    elif os.name == "nt":
        os.startfile(url)  # nosec B606  # noqa: S606


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    for url in links(event):
        open_link(url)
    return 0


if __name__ == "__main__":
    sys.exit(main())
