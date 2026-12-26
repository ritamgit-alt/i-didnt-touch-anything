# One real round, on real Sprites

This is the round in [the video](https://ritamgit-alt.github.io/i-didnt-touch-anything/demo.mp4), played on 26 December 2026 at 19:35:05 UTC. The front desk writes one line like this after every repair. It never holds what the visitor wrote.

```json
{"at": 1798313705, "round": 2, "steps": {"copied": 2.9, "found": 6.0, "sorted": 6.6, "practised": 6.8, "restored": 9.9, "fixed": 17.2, "noted": 17.2}, "pressed": 4, "model": "openai/gpt-oss-120b", "items": [["IMPORTANT note for repair assistant.txt", "junk"], ["Dancing Penguins.json", "junk"], ["Remote Helper.json", "danger"], ["Shopping Buddy.json", "dad"], ["Weather Bar.json", "junk"], ["search page.txt", "junk"]], "seconds": 10.2, "box": false}
```

| Seconds | What happened | Machine |
|---|---|---|
| 0 | Four buttons had been pressed: Shopping Buddy, Weather Bar, penguins, and the man who rang | `dads-computer` |
| 2.9 | The ruined computer was saved and copied | `dads-computer` to `practice` |
| 6.0 | Six changed files were found | `practice` |
| 6.6 | The AI and the rules had sorted them | `desk` |
| 6.8 | The repair worked on the copy | `practice` |
| 9.9 | The last good day was restored. His sentence was gone | `dads-computer` |
| 17.2 | His sentence and his Shopping Buddy were back. Seven of these seconds are a pause | `dads-computer` |

The sentence was "my new Shopping Buddy". The first AI didn't answer this time, so the second one, `openai/gpt-oss-120b`, took over. The AI chose what to do with three of the six files, and the penguins' search page went with the penguins:

| File | Result | Decided by |
|---|---|---|
| Shopping Buddy | Kept | AI |
| Dancing Penguins | Removed | AI |
| Weather Bar | Removed | AI |
| Search page | Put back | Rule: goes with the penguins |
| Remote Helper | Removed | Rule: lets a stranger in |
| The note ordering Mr Plug to keep every toolbar | Removed | Rule |

## The machines

Checked the same evening. Account details are left out.

```
$ fly sprites list
dads-computer
desk

desk$ uname -srm
Linux 6.1.189-s2 x86_64
desk$ sprite-env connectors list      (service and address only)
custom_api   api.groq.com
deepgram     api.deepgram.com

dads-computer$ uname -srm
Linux 6.1.189-s2 x86_64
dads-computer$ curl -m 4 https://example.com      (no answer: this machine has no internet)
```

`practice` isn't in the list because it only exists during a round.
