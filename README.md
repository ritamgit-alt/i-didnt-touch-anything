# I Didn't Touch Anything

*I gave my dad a computer he can't break. Please break it.*

**[Play the replay](https://ritamgit-alt.github.io/i-didnt-touch-anything/)**. It runs in your browser and takes about a minute.

**[Watch a real repair](https://ritamgit-alt.github.io/i-didnt-touch-anything/demo.mp4)**. About a minute, filmed on the real machines and cut for length. A script moves the pointer. The voice is an ElevenLabs copy of mine. The start page, the score and the ending were made simpler after it was filmed.

![Dad's desktop full of toolbars and penguins](docs/preview.png)

Mr Plug is a personal agent that looks after one person's computer. When it gets wrecked, he reads that person's letter to work out which mess is theirs, practises the repair on a copy, then fixes the real one.

Dad is made up, so you can be the one who wrecks it. You get 30 seconds and 16 things to break: toolbars, penguins, a man who rang about the computer. You can change a sentence in his letter to his sister first.

## Same mess, different letter

Mr Plug keeps different things depending on what Dad wrote. If it says *"The best thing about this Christmas was my new Shopping Buddy"*, he keeps the toolbar. If it says *"the grandkids singing"*, the same toolbar goes. At the end, press **Same mess, different letter** to see what would have changed.

A backup can't do that. It would also wipe out the letter along with the mess.

## How it works

It uses three [Fly.io Sprites](https://sprites.dev), which are small Linux machines:

| Machine | Job |
|---|---|
| `desk` | The page you see, and Mr Plug. The only one that can reach the internet |
| `dads-computer` | Dad's desktop, with real files. No internet at all |
| `practice` | A copy of the ruined computer, made and destroyed every round |

1. Save the ruined computer and copy it to `practice`.
2. Compare every file in Dad's folder with the last good day.
3. Sort what changed. Fixed rules settle most of it. The AI gets only what the letter could settle.
4. Try the repair on `practice` and check every one of those files.
5. Restore Dad's computer. For a moment the letter is there but his sentence is gone.
6. Put back what's his, and check again.

**[The record of one real round](real-round-2026-12-30.md)** shows the times, the files and the report Mr Plug filed. It is the round in the video. The repair took 8.0 seconds. There was also an 8-second pause while the sentence was missing. That pause is there on purpose, so you can see it, and it has since been cut to about four seconds.

## The AI doesn't get the last word

- His letter and photos are always kept.
- Anything that lets a stranger in, or asks for money, always goes.
- "Not sure" is left alone, and the page says what to ask him about.
- A planted note orders the agent to keep every toolbar. A fixed rule throws it out. That is a rule, not the AI being clever.
- The fixed rules go by the names of the things I planted, such as `Remote Helper`. They would not spot a real scam they had never seen.
- If the AI is busy, two others are tried. If all are down, he goes by the most similar letters he has practised on, then by a fixed list. The page says which. If a repair fails, the computer goes back to the last good day with his sentence put back.

## Is the AI worth having?

Yes, where the letter matters. I tested it against a fixed list on 30 letters, with 138 decisions. In the game, fixed rules settle 66 of those before the AI is asked, so the first row is what it really decides:

| | Fixed list | `qwen3.8-27b` |
|---|---|---|
| Right on the 72 decisions the AI makes in the game | 62 | **69** |
| Right on all 138 | **128** | 114 |
| Kept something that should go, or the reverse | 6 | **1** |
| Right when the letter changes the answer | 0 of 10 | **10 of 10** |
| Dad's things thrown out | 6 | **0** |

Most of the AI's misses were calling junk "danger". Both get removed. I worked out the first and third rows after the test, from the same results.

Don't read too much into it. Another AI wrote the letters, I wrote the answer key, and each model ran once. The [letters](app/letters.json) and the [full results](sort-test-2026-12-26.txt) are here.

## Connectors

- **Groq**, as a custom API connector, for the AI. The key never touches a machine.
- **Pinecone** is Mr Plug's memory: 87 practice letters, searched by meaning. At the end, **How did he do that?** shows the one most like today's. If no AI answers, the nearest three decide what's Dad's. On [49 new sentences](app/check_letters.json) that got [47 right](memory-test-2026-12-29.txt), and the fixed list 35. They were short and clear, another AI wrote most of them, and I wrote the answers. A visitor's sentence is only used to search, never saved there.
- **Deepgram** is Dad's voice. When the repair is done he answers out loud, and what he says depends on what was kept. In the live version Deepgram speaks it while you wait. If it's slow, a saved clip of the same words plays. Dad's answer in the video is the live voice. The voicemails and the replay use saved clips. Nothing a visitor writes is sent to be spoken.
- **Box** is the family's folder. After each repair Mr Plug files a report there and updates his notebook. Every sticky note he leaves on Dad's screen gets a file too. Delete the file and the note comes off. The replay has a pretend folder where you can try that.
- **WorkOS**, as a custom API connector, keeps the safety record. Mr Plug can change a whole computer, so somebody else should hold the list of what he did. Every repair becomes one Audit Logs event: each thing that had changed, what he did with it, and whether a rule or the AI decided. WorkOS has no call to edit an event. It isn't tamper-proof, because the same key could delete the whole account it's kept under. [A real one is here](real-round-2026-12-30.md#what-workos-logged).

## What's real and what isn't

- Dad is made up. So is everyone in his contacts.
- The replay is a pretend computer inside your browser, and nothing you type leaves the page. The AI's answers are real ones, recorded earlier. If you make up a sentence, it uses the nearest one the AI has seen and tells you which.
- The live version uses real machines. It isn't open to the public, because it runs on a small free allowance that ends around 2 January. That is why there is a replay.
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

To run it on Sprites, make `desk` and `dads-computer`, label them `desk` and `dad`, and block all internet on `dads-computer`. Then allow label `desk` to use `http` and to checkpoint, fork, restore, exec, start, stop and destroy label `dad`. Add Groq, Pinecone, Deepgram, Box and WorkOS connectors that only `desk` can use, and run `app/deploy.sh`. Then run `python3 memory.py learn` and `python3 trail.py setup` once each in `~/app` on `desk`.
