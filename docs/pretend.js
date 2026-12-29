// The replay: a pretend Dad's computer in the browser, for when the real machines are asleep.
// REPLAY comes from build_replay.py, which gets it by running the real code. This file only moves files about;
// replay_test.py checks that it ends up exactly where the real code does.
(root => {
  const LETTER = 'Documents/Letter to Joan.txt', STRAY = 'Toolbars/Temp/Letter to Joan.txt', GAP = '______', COPY = 'Documents/Letter to Joan '
  const cap = s => s[0].toUpperCase() + s.slice(1), s = n => n === 1 ? '' : 's'
  const nth = n => n + (n % 100 > 10 && n % 100 < 14 ? 'th' : ({ 1: 'st', 2: 'nd', 3: 'rd' })[n % 10] || 'th')
  const clean = l => Array.from(l.replace(/[\p{Cc}\p{Cs}\p{Zl}\p{Zp}\u202a-\u202e\u2066-\u2069]/gu, ' ').split(/\s+/).filter(Boolean).join(' ')).slice(0, 120).join('').replace(/[. ]+$/, '')
  const plain = l => l.toLowerCase().replace(/[\u2018\u2019]/g, "'").replace(/[^\p{L}\p{N}']+/gu, ' ').trim()
  function nearest(D, line) {                              // the sentence the AI has seen that is closest to this one, or null. The same as nearest() in build_replay.py
    const t = plain(line), same = D.lines.find(l => plain(l) === t); if (same) return { line: same, same: true }
    if (t.split(' ').some(w => D.not.includes(w) || w.endsWith("n't"))) return null
    return { line: D.near.find(([words]) => words.some(w => t.includes(w)))[1], same: false }
  }
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b)
  const bytes = f => typeof f === 'string' ? new TextEncoder().encode(f).length : f.size

  class Computer {                                         // a file is its text, or {is, size} for photos and the big one
    constructor(D) { this.D = D; this.files = { ...D.seed }; this.on = true }
    names(folder) { return [...new Set(Object.keys(this.files).filter(p => p.startsWith(folder + '/')).map(p => p.slice(folder.length + 1).split('/')[0]))].sort() }          // folders inside count as one
    at() { return [LETTER, STRAY].find(p => p in this.files) ?? null }
    move(a, b) { this.files[b] = this.files[a]; delete this.files[a] }
    line(l) { const p = this.at(); this.files[p] = this.files[p].replace(GAP, () => l) }
    press(b) {
      if (this.D.effects[b]) Object.assign(this.files, this.D.effects[b])
      if (b === 'tidy') for (const f of this.names('Pictures')) this.move('Pictures/' + f, 'Bin/' + f)
      if (b === 'faster') for (const d of ['Pictures', 'Bin']) for (const f of this.names(d)) if (f.endsWith('.png')) this.move(d + '/' + f, d + '/' + f + '.exe')
      if (b === 'drag' && LETTER in this.files) this.move(LETTER, STRAY)
      if (b === 'again') { const t = this.files[this.at()]; for (const n of this.D.copies) this.files[COPY + n + '.txt'] = t }
      if (b === 'unplug') this.on = false
    }
    letIn() { Object.assign(this.files, this.D.effects.penguins) }
    state() {
      const F = this.files, at = this.at(), base = f => f.slice(0, -4), list = k => this.names(k).map(f => ({ name: f, size: k + '/' + f in F ? bytes(F[k + '/' + f]) : 0 }))
      return { letter: at && F[at], letter_at: at, settings: Object.fromEntries(this.names('Settings').map(f => [base(f), F['Settings/' + f].trim()])),
        programs: this.names('Programs').map(f => JSON.parse(F['Programs/' + f])), Pictures: list('Pictures'), Bin: list('Bin'), Desktop: list('Desktop'), Documents: list('Documents'),
        contacts: this.names('Contacts').map(f => F['Contacts/' + f]), notes: Object.fromEntries(this.names('Notes').map(f => [base(f), F['Notes/' + f]])) }
    }
  }

  function compare(good, now) {
    const gone = { ...good }, moved = [], out = []; for (const p in now) delete gone[p]
    const fresh = Object.keys(now).filter(p => !(p in good))
    for (const p of fresh) { const o = Object.keys(gone).find(g => same(gone[g], now[p])); if (o) { moved.push(p); out.push({ path: p, what: 'moved', from: o }); delete gone[o] } }
    for (const p of fresh) if (!moved.includes(p)) out.push({ path: p, what: 'new' })
    for (const p in now) if (p in good && !same(now[p], good[p])) out.push({ path: p, what: 'changed' })
    return [...out, ...Object.keys(gone).map(p => ({ path: p, what: 'gone' }))]
  }

  function repair(D, pc, line, notes) {                    // what the front desk does, all at once: the events and the two computers it leaves behind
    const good = { ...D.seed, ...notes }, now = { ...pc.files }, at = pc.at(), letter = now[at], changes = compare(good, now).filter(c => !(c.path in notes) && c.path !== LETTER).map(c => c.path === STRAY ? { path: STRAY, what: 'moved', from: LETTER } : c), ev = []
    ev.push(['copied', { desktop_was_answering: pc.on }], ['found', { changes: changes.map(c => ({ ...c })) }])
    const hit = nearest(D, line), ai = hit && D.answers[hit.line.toLowerCase()], open = []
    for (const c of changes) {
      const known = c.path === LETTER || c.path === STRAY || c.path.startsWith(COPY) ? D.rules[c.path] : c.what === 'moved' || c.what === 'gone' ? D.moved : D.rules[c.path]; c.by = 'rule'
      if (known) [c.verdict, c.why] = known; else if (c.path !== 'Settings/search page.txt') open.push(c)
    }
    for (const c of open) [c.verdict, c.why, c.by] = ai ? [...ai[c.path], D.model] : [D.fixed[c.path], '', 'fixed list']
    const penguins = changes.find(c => c.path.includes('Dancing Penguins'))?.verdict ?? 'junk'
    for (const c of changes) if (c.path === 'Settings/search page.txt') Object.assign(c, { verdict: penguins, why: 'It came with the penguins.' })
    ev.push(['sorted', { changes, model: ai && open.length ? D.model : null, asked: open.length, near: ai && open.length && !hit.same ? hit.line : undefined }], ['practised', {}], ['restored', { line_missing: true }])
    const carry = { [LETTER]: letter }; let versions = 0
    for (const c of changes) {
      if (c.what === 'moved' || c.what === 'gone' || c.path === LETTER || c.path === STRAY || !['dad', 'not sure'].includes(c.verdict)) continue
      if (c.path.startsWith(COPY)) { carry['Documents/Other versions/' + c.path.split('/')[1]] = now[c.path]; versions++ } else carry[c.path] = now[c.path]
    }
    const n = (...v) => changes.filter(c => v.includes(c.verdict)).length
    ev.push(['fixed', { kept: n('dad'), removed: n('junk', 'danger'), asked: n('not sure'), versions }])
    return { events: ev, changes, restored: { ...D.seed }, fixed: { ...D.seed, ...notes, ...carry } }
  }

  class Notebook {
    constructor(D, rounds) { this.D = D; this.quiet = new Set(); this.all = Object.values(D.about).map(a => a[0]); this.name = {}; this.first = {}; for (const [b, n, f] of Object.values(D.about)) { this.name[b] = n; this.first[b] = f }
      this.rounds = 0; this.page = Object.fromEntries(this.all.map(b => [b, { times: 0, since: 0, ignored: 0, left: 0 }])); for (const r of rounds) this.learn(r) }
    up() { return this.all.filter(b => this.page[b].since >= this.D.after && !this.quiet.has(b)).sort((a, b) => this.page[b].times - this.page[a].times).slice(0, this.D.most) }
    note(b) { const p = this.page[b]; return [this.first[b], 'I did leave a note, Dad.', 'Ring me first, Dad. Please.', `That's ${p.times} times now, Dad.`][Math.min(p.ignored, 3)] }
    files() { return Object.fromEntries(this.up().map(b => [`Notes/${b}.txt`, this.note(b)])) }
    notes() { return this.up().map(b => [cap(this.name[b]) + '.txt', this.note(b), b]) }
    text() {
      const out = [`My notebook on Dad, after ${this.rounds} visit${s(this.rounds)}`, '']
      for (const b of this.all.slice().sort((a, b) => this.page[b].times - this.page[a].times)) {
        const p = this.page[b]; if (!p.times) continue
        out.push(`- ${cap(this.name[b])}: removed ${p.times} time${s(p.times)}.` + (p.ignored ? ` Pressed ${p.ignored} time${s(p.ignored)} with a note on it.` : '')
          + (p.left ? ` Left alone ${p.left} time${s(p.left)} because of the note, or by luck.` : '') + (this.up().includes(b) ? ` The note now says: "${this.note(b)}"` : ''))
      }
      return [...out, ...(out.length > 2 ? [] : ['Nothing yet.'])].join('\n') + '\n'
    }
    learn(items) {
      const before = this.up(), got = {}, out = []; for (const [f, v] of items) if (this.D.about[f]) got[this.D.about[f][0]] = v
      this.rounds++
      for (const b in got) { const p = this.page[b]; if (got[b] === 'junk' || got[b] === 'danger') { p.times++; p.since++; if (before.includes(b)) p.ignored++ } else if (got[b] === 'dad') p.since = p.ignored = 0 }
      const after = this.up()
      for (const b of this.all) {
        const p = this.page[b], n = cap(this.name[b]), v = got[b], had = before.includes(b)
        if (v === 'dad') { if (had) out.push([0, 0, `${n}: he likes this now, so I've taken my note down.`]); else if (p.times) out.push([1, 0, `${n}: he likes this today. Last time he didn't.`]) }
        else if (v === 'junk' || v === 'danger') {
          if (had) out.push([2, -p.times, `${n}: ${nth(p.times)} time. There was a note on the button.` + (p.ignored < 4 ? " I've written a firmer one." : " I'm running out of notes.")])
          else if (after.includes(b)) out.push([3, -p.times, `${n}: ${nth(p.times)} time. I've put a note on the button.`])
          else if (p.times === 1) out.push([5, 0, `${n}: first time. I've written it down.`]); else out.push([4, -p.times, `${n}: ${nth(p.times)} time.` + (this.quiet.has(b) ? " The family took my note down, so I've said nothing." : '')])
        }
      }
      const quiet = before.filter(b => !(b in got)); for (const b of quiet) this.page[b].left++
      if (quiet.length) out.push([6, 0, `${cap(this.name[quiet[0]])}: there was a note on the button, and he left it alone.`])
      return out.sort((a, b) => a[0] - b[0] || a[1] - b[1]).slice(0, 3).map(x => x[2])
    }
  }

  const notable = (changes, own) => changes.filter(c => !c.path.includes('Letter to Joan') && !(own && c.path.includes('Dancing Penguins') && c.verdict !== 'dad')).map(c => [c.path.split('/').pop(), c.verdict])
  function other(D, line, changes) {                       // the same changes, sorted for somebody else's sentence, from the recorded answers
    const hit = nearest(D, line), open = changes.filter(c => c.by !== 'rule'), yes = ['dad', 'not sure'], recorded = !hit?.same, key = hit ? hit.line : D.other[1]
    const stayed = open.some(c => c.path.includes('Dancing Penguins') && yes.includes(c.verdict)); let pick = D.other[stayed ? 1 : 0]; if (pick.toLowerCase() === key.toLowerCase()) pick = D.other[stayed ? 0 : 1]
    if (!hit) pick = D.other[0]
    return { yours: recorded ? key : line, line: pick, model: D.model, recorded, rows: open.map(c => ({ path: c.path, yours: D.answers[key.toLowerCase()][c.path][0], theirs: D.answers[pick.toLowerCase()][c.path][0], why: D.answers[pick.toLowerCase()][c.path][1] })) }
  }
  function report(D, at, seconds, changes, lines) {        // the family's report. The same as report() in box.py
    const groups = new Map(), two = n => String(n).padStart(2, '0'), t = new Date(at * 1000), n = changes.length
    for (const c of changes) {
      let name = c.path.split('/').pop().replace(/\.(json|txt|bin)$/, ''); if (/\.png(\.exe)?$/.test(c.path)) name = 'photos'; else if (c.path.startsWith(COPY)) name = 'copies of his letter'
      const k = c.verdict + '|' + name; if (!groups.has(k)) groups.set(k, { v: c.verdict, name, n: 0, why: c.by === 'rule' ? c.why : D.safe[c.verdict] }); groups.get(k).n++
    }
    const part = (title, verdict) => { const rows = [...groups.values()].filter(g => g.v === verdict).sort((a, b) => a.name < b.name ? -1 : 1).map(g => `- ${['photos', 'copies of his letter'].includes(g.name) ? g.n + ' ' : ''}${g.name}. ${g.why}`); return rows.length ? [title, ...rows, ''] : [] }
    const clock = two(t.getUTCHours()) + ':' + two(t.getUTCMinutes()), day = `${t.getUTCDate()} ${'January February March April May June July August September October November December'.split(' ')[t.getUTCMonth()]}`
    const out = [`What happened to Dad's computer, ${day}, ${clock} UTC`, '', "He says he didn't touch anything. " + (!n ? 'Nothing had changed.' : `${n === 1 ? 'One thing' : n + ' things'} had changed.`) + ` It took me ${Math.round(seconds)} seconds.`, '',
      ...part("Removed because it wasn't safe. Please ring him about this:", 'danger'), ...part('Removed:', 'junk'), ...part('Kept:', 'dad'), ...part('Left alone:', 'not sure'), "His letter to Joan is safe. I haven't copied any of it here.", '', ...(lines.length ? ['From my notebook:', ...lines.map(l => '- ' + l), ''] : [])]
    return { name: `${t.getUTCFullYear()}-${two(t.getUTCMonth() + 1)}-${two(t.getUTCDate())} ${clock.replace(':', '.')}.${two(t.getUTCSeconds())} What happened.txt`, text: out.join('\n') }
  }
  function reply_(D, changes) {                            // what Dad says when it's fixed. The same as reply() in voice.py
    const got = {}; for (const c of changes) got[c.path.split('/').pop()] = ['dad', 'not sure'].includes(c.verdict)
    const [, , clip, more] = D.says.find(([f, stayed]) => got[f] === stayed) ?? [0, 0, 'fixed', '']
    return { text: [D.said[0], more, D.said[1]].filter(Boolean).join(' '), file: clip + '.mp3', live: false }
  }
  root.Pretend = { said: reply_, report, nearest, Computer, compare, repair, Notebook, notable, other, clean }
  if (!root.document) return

  // --- the front desk's four addresses, answered here instead of by a server ---
  const D = root.REPLAY, KEPT = 'dad-notebook', BINNED = 'dad-binned', now = () => performance.now() / 1000
  let mine = []; try { mine = JSON.parse(localStorage.getItem(KEPT)) || [] } catch {}
  let binned = []; try { binned = JSON.parse(localStorage.getItem(BINNED)) || [] } catch {}
  const book = () => { const b = new Notebook(D, [...D.rounds, ...mine]); b.quiet = new Set(binned); return b }
  let v = null, pc, notes
  const reply = (body, ok = true) => Promise.resolve({ ok, status: ok ? 200 : 409, json: async () => body })
  const go = phase => { v.phase = phase; v.t = now() }
  function start(line) {
    line = clean(line); if (!line || line.includes('____')) return reply({ error: 'Finish his sentence first.' }, false)
    v = { line, events: [], pressed: [], arrived: false }; go('waiting'); return reply({ ok: true })
  }
  function move() {                                        // called whenever the page asks how things are going
    const t = now() - v.t
    if (v.phase === 'waiting' && t > 1.2) { const b = book(); notes = b.files(); pc = new Computer(D); Object.assign(pc.files, notes); pc.line(v.line); go('playing') }
    const own = () => { if (!v.pressed.includes('penguins') && !v.arrived) { pc.letIn(); v.arrived = true } }          // nobody pressed their button, so they let themselves in
    if (v.phase === 'playing' && t > D.arrive) own()
    if (v.phase === 'playing' && (t > D.play || v.enough || now() - v.out > 2)) {
      const some = [1, 2, 3, 4, ...(v.pressed.includes('won') ? [5, 5] : [])]; v.voicemail = some[Math.floor(Math.random() * some.length)]
      own(); go('repairing'); v.r = repair(D, pc, v.line, notes); v.todo = v.r.events.slice()
      if (D.like[v.line.toLowerCase()]) { const e = v.todo.find(e => e[0] === 'sorted')[1]; if (e.asked) e.like = D.like[v.line.toLowerCase()] }
      const alone = !v.pressed.includes('penguins'), items = notable(v.r.changes, alone); Object.assign(v.todo.find(e => e[0] === 'found')[1], { pressed: v.pressed.length, own: alone }); v.todo.find(e => e[0] === 'fixed')[1].said = reply_(D, v.r.changes)
      const b = book(), lines = b.learn(items); v.after = b.files()
      if (items.length) { mine.push(items); try { localStorage.setItem(KEPT, JSON.stringify(mine.slice(-30))) } catch {}; v.todo.push(['noted', { lines }]) }
      v.todo.push(['report', { ...report(D, Date.now() / 1000, D.steps.fixed - D.hush, v.r.changes, lines), book: b.text(), notes: b.notes() }])
    }
    if (v.phase === 'repairing') {
      while (v.todo.length && now() - v.t > D.steps[v.todo[0][0]]) {
        const [step, info] = v.todo.shift(); v.events.push({ step, ...info })
        if (step === 'restored') { pc.files = v.r.restored; pc.on = true } if (step === 'fixed') pc.files = v.r.fixed
        if (step === 'noted') { for (const p of Object.keys(pc.files)) if (p.startsWith('Notes/')) delete pc.files[p]; Object.assign(pc.files, v.after) }
      }
      if (!v.todo.length) go('done')
    }
  }
  function me() {
    if (!v) return reply({ phase: 'over' })
    move(); const o = { phase: v.phase, line: v.line, events: v.events }
    if (v.phase === 'waiting') Object.assign(o, { ahead: 0, ready: true }); if (v.phase === 'playing') Object.assign(o, { left: Math.max(0, Math.round(D.play - (now() - v.t))), arrived: v.arrived }); if (v.phase === 'repairing' || v.phase === 'done') o.voicemail = v.voicemail
    return reply(o)
  }
  function bin(b) {                                        // what the family does in Box: throw a note away, or fetch it back
    binned = binned.includes(b) ? binned.filter(x => x !== b) : [...binned, b]; try { localStorage.setItem(BINNED, JSON.stringify(binned)) } catch {}
    for (const p of Object.keys(pc.files)) if (p.startsWith('Notes/')) delete pc.files[p]; Object.assign(pc.files, book().files()); return reply({ gone: binned.includes(b) })
  }
  root.fetch = (u, o) => u === 'bin' ? bin(o.body) : u === 'me' ? me() : u === 'start' ? start(JSON.parse(o.body).line) : u === 'other' ? reply(other(D, v.line, v.r.changes)) : (v && (v.enough = true), reply({ ok: true }))
  root.pretendDad = (u, o) => {
    if (!pc) return Promise.reject(new Error('no computer yet'))
    if (u === 'state') return pc.on ? reply(pc.state()) : Promise.reject(new Error('unplugged'))
    if (v.phase !== 'playing' || !pc.on) return reply({ error: 'Time is up.' }, false)
    pc.press(u.slice(3)); v.pressed.push(u.slice(3)); if (!pc.on) v.out = now(); return reply({ ok: true })
  }
})(globalThis)
