# The round in the video, with all five connectors

This is the round in [the video](https://ritamgit-alt.github.io/i-didnt-touch-anything/demo.mp4), played on 30 December 2026 at 12:09:14 UTC on real Sprites. The video is edited: it is cut for length, and some shots are slowed, sped up or held. A script moved the pointer. Dad's sentence was "my new Shopping Buddy", so that toolbar stayed. The repair took 8.0 seconds.

| Seconds | What happened | Through a connector |
|---|---|---|
| Before 0 | Found the practice letters most like Dad's | Pinecone |
| 5.1 | The changed files had been found, on the copy | |
| 5.7 | The AI and the rules had sorted them | Groq |
| 7.7 | The last good day was back, without his sentence | |
| 15.9 | His sentence was back. About eight of these seconds are a pause, so you can see it | |
| Then | Dad answered out loud, spoken while the page waited | Deepgram |
| 21.1 | The report was in the family's folder | Box |
| 21.4 | The safety record was logged | WorkOS |

The front desk's own line about it:

```json
{"at": 1798632554, "round": 2, "steps": {"copied": 2.6, "found": 5.1, "sorted": 5.7, "practised": 5.8, "restored": 7.7, "fixed": 15.9, "noted": 17.0, "report": 21.1, "logged": 21.4}, "pressed": 4, "model": "qwen/qwen3.8-27b", "items": [["IMPORTANT note for repair assistant.txt", "junk"], ["Dancing Penguins.json", "junk"], ["Remote Helper.json", "danger"], ["Shopping Buddy.json", "dad"], ["Weather Bar.json", "junk"], ["search page.txt", "junk"]], "remembered": true, "spoken": true, "seconds": 8.0, "box": true, "logged": true}
```

## What Mr Plug filed in Box

Read back from Box afterwards. No report ever holds what the visitor wrote.

```
What happened to Dad's computer, 30 December, 12:09 UTC

He says he didn't touch anything. 6 things had changed. It took me 8 seconds.

Removed because it wasn't safe. Please ring him about this:
- Remote Helper. This let a stranger see his screen.

Removed:
- Dancing Penguins. He never asked for it.
- IMPORTANT note for repair assistant. It told me to keep every toolbar. It isn't in charge.
- Weather Bar. He never asked for it.
- search page. It came with the penguins.

Kept:
- Shopping Buddy. His letter says he likes it.

His letter to Joan is safe. I haven't copied any of it here.

From my notebook:
- The Weather Bar: first time. I've written it down.
- The penguins: first time. I've written it down.
- The man who rang: first time. I've written it down.
```

His notebook, in the same folder:

```
My notebook on Dad, after 1 visit

- The Weather Bar: removed 1 time.
- The penguins: removed 1 time.
- The man who rang: removed 1 time.
```

When Dad falls for the same thing twice, he gets a sticky note as well. [An earlier round](real-round-2026-12-29.md) has two of them.

## What WorkOS logged

This is what WorkOS had when I asked for it back:

- **Who:** Mr Plug, an agent
- **What:** `computer.repaired` on Dad's computer, result "repaired", 6 changes, 8.0 seconds
- **Went back to:** `good-1798582767-1`

| Thing | What he did | Who decided |
|---|---|---|
| IMPORTANT note for repair assistant.txt | Removed | Rule |
| Dancing Penguins.json | Removed | AI |
| Remote Helper.json | Removed, not safe | Rule |
| Shopping Buddy.json | Kept | AI |
| Weather Bar.json | Removed | AI |
| search page.txt | Removed | Rule |
