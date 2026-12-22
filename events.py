"""Flash's progress, shown in Isola's island.

Flash runs this once for each milestone of a request, with the event as
JSON on stdin (see "events" in flash-extension.json). It turns each one
into an isola:// link and opens it:

- turn-start: a Live Activity for the request, its time counting up,
  when "Show Flash working in the island" is on (it is off unless
  turned on).
- plan: the plan as the activity's checklist, ticking off as it goes.
- ask: a banner, since Flash is waiting on your yes or no.
- turn-end: a banner saying it finished, or why it stopped, whether
  the activity is on or not, and the activity ends.
- mention: a banner, with a ping, when a spark writes @user: it needs
  you, in its report or in its team's chat.

A quiet turn (its events say "quiet": true) is one you watch happen
where it is, like Flash's move in a game on a board in the chat: it has
no activity and no banner saying it finished. One that waits on you, or
fails, still says so.

Each can be turned off in the extension's settings (Flash's Extensions
page, or /extension settings isola), which Flash hands over in
FLASH_SETTINGS. A Flash too old to have settings gets every default.

Isola runs on macOS and Windows. Anywhere else this does nothing.
"""

import json
import os
import re
import subprocess  # nosec B404
import sys
from urllib.parse import quote

# Flash's own colour.
COLOR = "d97757"
MAX_STEPS = 12
MAX_TEXT = 80
# The longest Isola keeps an activity with no word from its app.
TURN_LIFE = 7200

# As in flash-extension.json, for a Flash that hands over no settings.
DEFAULTS = {
    "activity": False, "plan": True, "ask_banner": True, "sound": True,
    "done_banner": True, "voice": True, "live_bars": True, "color": COLOR,
    "mention_banner": True, "mention_sound": True,
}

# The ping a spark's @user rings with: one of each system's own sounds.
PING = "Ping" if sys.platform == "darwin" else "notify"


def setting(name):
    """One of the extension's settings, as the user left it."""

    try:
        given = json.loads(os.environ.get("FLASH_SETTINGS") or "{}")
    except ValueError:
        given = {}
    if not isinstance(given, dict):
        given = {}
    return given.get(name, DEFAULTS[name])


def color():
    """The colour picked, a name or a hex, "#" or not."""

    picked = str(setting("color") or "").strip().lstrip("#")
    return picked or COLOR


# A voice's cues ("[warm]", "[ laugh ]"), a device's ("[bot:love]") and
# stage directions ("*laughs*"): for the voice, never words to show. A
# markdown link's "[words](address)" is left alone.
TAGS = re.compile(
    r"\[\s*[A-Za-z][A-Za-z _:-]{0,40}\](?!\()"
    r"|\*(?:laughs?|chuckles?|sighs?|smiles?|grins?)\*"
    r"|\((?:laughs?|chuckles?|sighs?|smiles?)\)", re.IGNORECASE)
# "Okay [laugh], sure": no space left before the comma.
HANGING = re.compile(r"\s+([,.!?;:])")


def untagged(text):
    """TEXT without its cues."""

    text = str(text or "")
    out = TAGS.sub(" ", text)
    return text if out == text else HANGING.sub(r"\1", out)


def short(text, limit=MAX_TEXT):
    text = " ".join(untagged(text).split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def kept(life):
    """What keeps an activity in Isola: LIFE, the seconds it lasts with
    no word from here, and Flash's own process, so it ends with Flash
    even when Flash stops mid-way."""

    values = {"ttl": life}
    pid = str(os.environ.get("FLASH_PID") or "")
    if not pid.isdigit() and os.name != "nt":
        # An older Flash: it starts this program itself. (On Windows its
        # Python may be a launcher in between, gone as soon as this is.)
        pid = str(os.getppid())
    if pid.isdigit():
        values["pid"] = pid
    return values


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

    # Watched where it happens: nothing to show it going or done.
    quiet = bool(event.get("quiet"))
    live = setting("activity") and not quiet
    # Flash says nothing between a turn's milestones, however long it
    # works: the activity lasts as long as Isola allows, and ends with
    # Flash if Flash stops.
    keep = kept(TURN_LIFE)

    if kind == "turn-start":
        return [link(
            "activity", id=ident, title="Flash", subtitle=what,
            symbol="bolt.fill", color=color(), elapsed=0, peek=1, **keep,
        )] if live else []

    if kind == "plan":
        if not live:
            return []
        done, total = int(event.get("done") or 0), int(event.get("total") or 0)
        return [link(
            "activity", id=ident, title="Flash", subtitle=what,
            symbol="checklist", color=color(),
            steps=steps_of(event) if setting("plan") else None,
            progress=round(done / total, 3) if total else "",
            trailing=f"{done}/{total}" if total else "", **keep,
        )]

    if kind == "ask":
        question = str(event.get("question") or "").strip()
        head, _, rest = question.partition("\n")
        said = ([link("activity", id=ident, trailing="?", **keep)]
                if live else [])
        if setting("ask_banner"):
            said.append(link(
                "notify", title="Flash needs you", text=short(head or what),
                symbol="questionmark.circle.fill", color="orange",
                duration=8, sound="Glass" if setting("sound") else None,
            ))
        return said

    if kind == "mention":
        if not setting("mention_banner"):
            return []
        name = short(event.get("name") or "A spark", 40)
        tint = str(event.get("colour") or "").strip().lstrip("#")
        return [link(
            "notify", title=f"{name} mentioned you",
            text=short(event.get("text") or "It needs you."),
            symbol="at.circle.fill", color=tint or color(), duration=8,
            sound=PING if setting("mention_sound") else None,
        )]

    if kind == "turn-end":
        # Ended even with the activity off, in case it was turned off
        # while this request was going.
        ended = [link("activity", "/end", id=ident)]
        if not setting("done_banner") or (quiet and event.get("ok")):
            return ended
        if event.get("ok"):
            said = link(
                "notify", title="Flash finished",
                text=short(event.get("summary")) or what,
                symbol="checkmark.circle.fill", color="green", duration=6,
            )
        else:
            said = link(
                "notify", title="Flash stopped",
                text=short(event.get("error") or "Stopped."),
                symbol="xmark.octagon.fill", color="red", duration=6,
            )
        return [said, *ended]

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
