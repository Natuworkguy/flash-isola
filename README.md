# flash-isola

A [Flash](https://github.com/Natuworkguy/Flash) extension that shows what Flash is working on in
[Isola](https://github.com/Natuworkguy/Isola)'s island.

- When it finishes, or stops, a banner says which.
- A move in a game on a board in the chat, which you watch as it happens, gets no banner when Flash answers it
  (and no Live Activity); one that fails or waits on you still says so.
- When it is waiting on your yes or no, a banner says so.
- If you turn on **Show Flash working in the island**, a Live Activity appears beside the notch while Flash works
  on a request outside voice mode, counting up, and its plan becomes the activity's checklist, ticked off step by
  step, with a progress ring. It is off unless you turn it on.
- When one of your sparks writes @user, in its report or in its team's chat, a banner says who and what, in the
  spark's colour, with a ping.
- When Flash plays music itself, on the computer with no window, on Flash Bot or on speakers, it shows in the island
  like any other player, with seek, play and pause, previous and next, and where it plays. This needs Isola paired
  with Flash, which Flash does by itself: it opens Isola's `isola://pair` link with a code in it, so there's nothing to type.
- When you talk to Flash in voice mode, from "Hey Flash" or the voice button, the conversation shows as it is
  spoken: your words as you say them, then Flash's answer, the latest three lines on the card, and what Flash is
  doing (listening, thinking, speaking) beside its name. While Flash listens, live bars stand in for its icon,
  lively while you talk, in place of Isola's own microphone dot.
- What Flash says shows without its voice's cues: a tone or a sound in brackets, like [warm] or [laugh], is for its
  voice alone, so it never shows on a banner or a card.

Needs Isola with **Live Activities from links** and **banners from links** on (Settings, Island, Notifications), on
macOS or Windows.

## Install

```
/extension install github@Natuworkguy/flash-isola
```

or from a folder, `github@Natuworkguy/flash-isola`. Flash shows what it adds and asks before installing.

## Settings

Each part can be turned off, and the colour changed, in its settings: **Settings** beside it on Flash's Extensions
page, or `/extension settings isola` and `/extension set isola <setting> <value>` in the terminal.

| Setting | Default | What it does |
| --- | --- | --- |
| `activity` | off | Show Flash working in the island: a Live Activity while it works on a request outside voice mode. The banner when it finishes or stops shows either way. |
| `plan` | on | The plan as that activity's checklist. |
| `ask_banner` | on | A banner when Flash needs your yes or no. |
| `sound` | on | A sound with that banner. |
| `done_banner` | on | A banner when Flash finishes, or says why it stopped. |
| `mention_banner` | on | A banner when a spark @mentions you. |
| `mention_sound` | on | A ping with that banner. |
| `voice` | on | "Hey Flash" conversations in the island. |
| `live_bars` | on | Live bars for Flash's icon while it listens. |
| `color` | `d97757` | The activities' colour: a hex, or a name such as blue or green. |

An older Flash, without extension settings, gets every default.

## How it works

Flash runs `events.py` for each milestone of a request (`turn-start`, `plan`, `ask`, `turn-end`), and for a spark's
@user (`mention`), with the event as JSON on stdin. The `mention` event needs a Flash that has @user; an older one
does not know it and turns the extension down, so update Flash first. It opens an `isola://activity` or
`isola://notify` link for each, with `open -g` on macOS, so Flash's window stays in front.

In voice mode Flash runs `voice.py` for each moment of the conversation (`start`, `state`, `words`, `heard`, `reply`,
`end`). It keeps the conversation so far in a small file in the temporary folder, and sends Isola all of it each time
as the activity's `lines`, so the card always shows the latest. It only watches: it never changes what is said.
Showing a conversation needs an Isola with `lines` on its activities, and the live bars one with `mic`.

Every activity link carries `ttl` and Flash's `pid`, so Isola ends an activity that stops being updated, and ends
it at once if Flash quits. Flash tells a voice conversation that is still going its state again every 30 seconds,
and each link carries the conversation's time so far as `elapsed`, so its clock never starts over. A request's
activity lasts up to two hours between milestones. An Isola without `ttl` ignores both.
