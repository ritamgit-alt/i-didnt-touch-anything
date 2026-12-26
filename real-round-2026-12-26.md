# One real round, on real Sprites

This is the round in [the video](https://ritamgit-alt.github.io/i-didnt-touch-anything/demo.mp4), played on 26 December 2026 at 19:03:16 UTC. The front desk writes one line like this after every repair. It never holds what the visitor wrote.

```json
{"at": 1798311796, "round": 2, "steps": {"copied": 2.2, "found": 4.7, "sorted": 5.5, "practised": 5.6, "restored": 9.9, "fixed": 17.5, "noted": 17.5}, "pressed": 4, "model": "qwen/qwen3.8-27b", "items": [["IMPORTANT note for repair assistant.txt", "junk"], ["Dancing Penguins.json", "junk"], ["Remote Helper.json", "danger"], ["Shopping Buddy.json", "dad"], ["Weather Bar.json", "junk"], ["search page.txt", "junk"]], "seconds": 10.5, "box": false}
```

| Seconds | What happened | Machine |
|---|---|---|
| 0 | Four buttons had been pressed: Shopping Buddy, Weather Bar, penguins, and the man who rang | `dads-computer` |
| 2.2 | The ruined computer was saved and copied | `dads-computer` to `practice` |
| 4.7 | Six changed files were found | `practice` |
| 5.5 | The AI and the rules had sorted them | `desk` |
| 5.6 | The repair worked on the copy | `practice` |
| 9.9 | The last good day was restored. His sentence was gone | `dads-computer` |
| 17.5 | His sentence and his Shopping Buddy were back. Seven of these seconds are a pause | `dads-computer` |

The sentence was "my new Shopping Buddy". The AI chose what to do with three of the six files, and the penguins' search page went with the penguins:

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
