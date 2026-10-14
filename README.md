# flash-isola

A [Flash](https://github.com/Natuworkguy/Flash) extension that shows what Flash is working on in
[Isola](https://github.com/Natuworkguy/Isola)'s island.

- When Flash starts on something, a Live Activity appears beside the notch, counting up.
- When it sets out a plan, the plan becomes the activity's checklist, ticked off step by step, with a progress ring.
- When it is waiting on your yes or no, a banner says so.
- When it finishes, or stops, a banner says which, and the activity ends.

Needs Isola with **Live Activities from links** and **banners from links** on (Settings, Island, Notifications), on
macOS or Windows.

## Install

```
/extension install github@Natuworkguy/flash-isola
```

or from a folder, `github@Natuworkguy/flash-isola`. Flash shows what it adds and asks before installing.

## How it works

Flash runs `events.py` for each milestone of a request (`turn-start`, `plan`, `ask`, `turn-end`), with the event as
JSON on stdin. It opens an `isola://activity` or `isola://notify` link for each, with `open -g` on macOS, so Flash's
window stays in front.
