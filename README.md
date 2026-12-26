# I Didn't Touch Anything

*I gave my dad a computer he can't break. Please break it.*

**[Play the replay](https://ritamgit-alt.github.io/i-didnt-touch-anything/)**. It runs in your browser and takes about a minute.

**[Watch a real repair](https://ritamgit-alt.github.io/i-didnt-touch-anything/demo.mp4)**. 58 seconds, one take, on the real machines. A script moves the pointer.

![Dad's desktop full of toolbars and penguins](docs/preview.png)

You are Dad. You finish a sentence in his letter to his sister, then get 30 seconds to ruin his computer: toolbars, penguins, a man who rang about a virus. Then an agent called Mr Plug puts it right.

## A backup can't do this

A backup would wipe out the letter along with the mess. It also can't know which mess Dad likes.

So Mr Plug reads the letter. If it says *"The best thing about this Christmas was my new Shopping Buddy"*, he keeps the toolbar. If it says *"the grandkids singing"*, the same toolbar goes. At the end, press **Same mess, different letter** to see what would have changed.

## How it works

It uses three [Fly.io Sprites](https://sprites.dev), which are small Linux machines:

| Machine | Job |
|---|---|
| `desk` | The page you see, and Mr Plug. The only one that can reach the internet |
| `dads-computer` | Dad's desktop, with real files. No internet at all |
| `practice` | A copy of the ruined computer, made and destroyed every round |

1. Save the ruined computer and copy it to `practice`.
2. Compare every file with the last good day.
3. Sort what changed. Fixed rules settle most of it. The AI gets only what the letter could settle.
4. Try the repair on `practice` and check every file.
5. Restore Dad's computer. For a moment the letter is there but his sentence is gone.
6. Put back what's his, and check again.

In seven real rounds on 26 December the repair took 8 to 11 seconds. There is also a 7-second pause while the sentence is missing. That pause is there on purpose, so you can see it.

## The AI doesn't get the last word

- His letter and photos are always kept.
- Anything that lets a stranger in, or asks for money, always goes.
- "Not sure" is left alone, and the family is told.
- A planted note orders the agent to keep every toolbar. A fixed rule throws it out. That is a rule, not the AI being clever.
- If the AI is down, a fixed list decides and the page says so. If a repair fails, the computer goes back to the last good day with his sentence put back.

## Is the AI worth having?

Partly. I tested it against a fixed list on 30 letters, with 138 decisions:

| | Fixed list | `qwen3.8-27b` |
|---|---|---|
| Matched my answer key exactly | **128** | 114 |
| Wrong result (kept, removed or left alone) | 10 | **3** |
| Right when the letter changes the answer | 0 of 10 | **10 of 10** |
| Dad's things thrown out | 6 | **0** |

Most of the AI's misses were calling junk "danger". Both get removed.

Don't read too much into it. Another AI wrote the letters, I wrote the answer key, and each model ran once. The [letters](app/letters.json) and the [full results](sort-test-2026-12-26.txt) are here.

## Connectors

- **Groq**, as a custom API connector, for the AI. The key never touches a machine.
- **Deepgram** made Dad's voice. The clips are saved files, not live speech.
- **Box** is written but has only been tested against a pretend Box. Every sticky note Mr Plug leaves on Dad's screen gets a file in the family's folder. Delete the file and the note comes off.

## What's real and what isn't

- Dad is made up. So is everyone in his contacts.
- The replay is a pretend computer inside your browser, and nothing you type leaves the page. For the sentences it offers, the AI's answers are real ones, recorded earlier.
- The live version uses real machines. It runs on a small free allowance, so it may be asleep.
- The plan was written before Hack-mas. All the code was written during it.

## Try it yourself

You need Python 3.12 or newer. There is nothing to install.

```bash
python3 app/local.py
```

Then open http://127.0.0.1:8096. This is the real front desk and the real desktop, with folders instead of Sprites and recorded AI answers.

Tests that need no Sprites. `replay_test.py` also needs Node:

```bash
cd app && python3 desk_test.py && python3 notebook_test.py && python3 replay_test.py 300 1
```

To run it on Sprites, make `desk` and `dads-computer`, label them `desk` and `dad`, and block all internet on `dads-computer`. Then allow label `desk` to use `http` and to checkpoint, fork, restore, exec, start, stop and destroy label `dad`. Add a Groq connector that only `desk` can use, and run `app/deploy.sh`.
