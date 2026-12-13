'use client';

import { useEffect, useRef, useState } from 'react';
import './scorecard.css';

/** The standard scorecard: one layout every member sees, with every part and check of a stage shown.
 *  One stage at a time: the four stage boxes are tabs, and the stuck stage opens first (Jono, 13 Dec 2026).
 *  Nothing is filtered out: every check always shows, with what to supply when it has no data yet.
 *  Data: code/diagnosis_view.py, through the cockpit state as `diagnosis`. */

type Item = { key: string; name: string; status: string; note: string; standard: string; why: string; fix: string; source: string; how: string };
type Text = { label: string; body?: string | null; missing?: string | null; date?: string };
type Part = { key: string; name: string; rating: string; counts: Record<string, number>; good: string[]; bad: string[]; items: Item[]; text?: Text | null };
type Mover = { title: string; why: string; do: string; test?: { stage: string; a: string; b: string }; evidence?: { name: string }[]; habit?: boolean };
type Check = { status: string; quote?: string };
type Review = { job_id: string; title: string; date: string; better?: string; right?: string[]; wrong?: string[]; checks?: Record<string, Check>; messages?: number };
type FunnelStage = { key: string; label: string; in: number; out: number; out_label: string; tone?: string };
type Stage = { key: string; number: number; title: string; question: string; stuck: boolean; funnel?: FunnelStage | null;
  movers: Mover[]; coach: string[]; parts: Part[]; reviews?: { kind: string; rows: Review[]; todo: number } };
type Source = { key: string; name: string; ready: boolean; note: string; route: string; required: boolean };
export type ScorecardView = { checked: boolean; week?: string | null; saved_at?: string | null; stuck?: string | null; headline?: string | null;
  reason?: string | null; stages: Stage[]; labels?: Record<string, Record<string, string>>; sample?: boolean; sources?: Source[] };

const MARK: Record<string, string> = { ok: '✓', weak: '~', missing: '✗', unknown: '?', na: '–' };
const WORD: Record<string, string> = { ok: 'Good', weak: 'Needs work', missing: 'Bad', unknown: 'Not checked', na: 'Did not apply' };
const RATING: Record<string, string> = { holding_back: 'Holding you back', weak: 'Could be better', fine: 'Good', unknown: 'Not checked yet' };
const HOW: Record<string, string> = { code: 'Counted from your data', threads: 'From every conversation', calls: 'From every call transcript', claude: 'Read from your material' };
const ORDER = ['missing', 'weak', 'ok', 'unknown'];

const pct = (k: number, n: number) => n ? `${Math.round(100 * k / n)}%` : '–';
const sum = (parts: Part[]) => ORDER.reduce((acc, s) => ({ ...acc, [s]: parts.reduce((n, p) => n + (p.counts?.[s] || 0), 0) }), {} as Record<string, number>);
/** Out of 100: a good check counts in full, one that needs work counts half. Checks not yet checked are left out. */
const score = (c: Record<string, number>) => {
  const known = (c.ok || 0) + (c.weak || 0) + (c.missing || 0);
  return known ? Math.round(100 * ((c.ok || 0) + 0.5 * (c.weak || 0)) / known) : null;
};
const tone = (n: number | null) => n === null ? 'none' : n >= 80 ? 'good' : n >= 50 ? 'warn' : 'bad';

function Dial({ counts, size = 76 }: { counts: Record<string, number>; size?: number }) {
  const n = score(counts);
  const r = 15.9;
  return <figure className={`sc-dial sc-dial-${tone(n)}`} style={{ width: size, height: size }} aria-label={n === null ? 'Not scored yet' : `Score ${n} out of 100`}>
    <svg viewBox="0 0 36 36" aria-hidden="true">
      <circle className="sc-dial-track" cx="18" cy="18" r={r}/>
      {n !== null && <circle className="sc-dial-fill" cx="18" cy="18" r={r} strokeDasharray={`${n} ${100 - n}`} strokeDashoffset="25"/>}
    </svg>
    <span style={{ fontSize: Math.round(size * 0.29) }}>{n === null ? '–' : n}</span>
  </figure>;
}

function Bar({ items }: { items: Item[] }) {
  const sorted = [...items].sort((a, b) => ORDER.indexOf(a.status) - ORDER.indexOf(b.status));
  return <span className="sc-bar" aria-hidden="true">{sorted.map(it => <i key={it.key} className={`sc-${it.status}`} title={`${it.name}: ${WORD[it.status] || it.status}`}/>)}</span>;
}

function Counts({ counts }: { counts: Record<string, number> }) {
  return <span className="sc-counts">{ORDER.filter(s => counts[s]).map(s =>
    <span key={s} className={`sc-count sc-${s}`} title={WORD[s]}>{MARK[s]} {counts[s]} {WORD[s].toLowerCase()}</span>)}</span>;
}

function Movers({ movers, title }: { movers: Mover[]; title: string }) {
  if (!movers.length) return null;
  return <div className="sc-movers" aria-label={`The problem and the fix: ${title}`}>
    {movers.map((m, i) => <article key={i} className="sc-mover">
      <p className="sc-label">Problem {movers.length > 1 ? i + 1 : ''}{m.test && <span className="sc-test">Split testing the fix</span>}</p>
      <h3>{m.title}</h3>
      <div className="sc-mover-why"><span>Why it's a problem</span><p>{m.why}</p></div>
      <div className="sc-mover-fix"><span>How to fix it</span><p>{m.do}</p></div>
      {m.test && <div className="sc-mover-test"><span>The test</span><div><p><b>A</b> {m.test.a}</p><p><b>B</b> {m.test.b}</p></div></div>}
      {!!m.evidence?.length && <p className="sc-from">From your data: {m.evidence.map(e => e.name).join(' · ')}</p>}
    </article>)}
  </div>;
}

function Reasons({ good, bad, checked }: { good: string[]; bad: string[]; checked: boolean }) {
  const empty = checked ? 'Nothing here this week.' : 'Written when you run /analytics.';
  return <div className="sc-reasons">
    <div className="sc-good"><h4>What's good</h4>{good.length ? <ul>{good.map((g, i) => <li key={i}>{g}</li>)}</ul> : <p className="sc-empty">{empty}</p>}</div>
    <div className="sc-bad"><h4>What's bad</h4>{bad.length ? <ul>{bad.map((b, i) => <li key={i}>{b}</li>)}</ul> : <p className="sc-empty">{empty}</p>}</div>
  </div>;
}

function CheckRow({ item }: { item: Item }) {
  const problem = item.status === 'missing' || item.status === 'weak';
  return <li className={`sc-check sc-${item.status}`}>
    <span className="sc-mark" aria-label={WORD[item.status]} title={WORD[item.status]}>{MARK[item.status] || '?'}</span>
    <div>
      <p className="sc-check-head"><strong>{item.name}</strong><span className="sc-word">{WORD[item.status] || item.status}</span></p>
      <p className="sc-note">{item.note}</p>
      {problem && <p className="sc-fix"><span>Fix:</span> {item.fix}</p>}
      <details className="sc-more">
        <summary>{problem ? 'Why it matters' : 'What good looks like'}</summary>
        <p><span>Good looks like:</span> {item.standard}</p>
        <p><span>Why it matters:</span> {item.why}</p>
        {!problem && item.status !== 'ok' && <p><span>How to fix it:</span> {item.fix}</p>}
        <p className="sc-how">{HOW[item.how] || item.how} · {item.source}</p>
      </details>
    </div>
  </li>;
}

/** A group of checks. Every check is always listed; only each check's explanation folds away. */
function Group({ items, title, kind }: { items: Item[]; title: string; kind: string }) {
  if (!items.length) return null;
  return <section className={`sc-group sc-group-${kind}`}><h4>{title}</h4>
    <ol className="sc-checks">{items.map(it => <CheckRow key={it.key} item={it}/>)}</ol></section>;
}

function Sources({ rows }: { rows: Source[] }) {
  const gaps = rows.filter(r => !r.ready);
  if (!gaps.length) return null;
  return <section className="sc-sources" aria-label="Get these first">
    <p className="sc-label">Get these first</p>
    <h2>Your scorecard needs {gaps.length} more thing{gaps.length === 1 ? '' : 's'}</h2>
    <p className="sc-sources-why">Every check below is filled in from these. /analytics stops until each one is in place.</p>
    <ol>{rows.map(r => <li key={r.key} className={r.ready ? 'sc-ok' : 'sc-missing'}>
      <span className="sc-mark" aria-label={r.ready ? 'Ready' : 'Missing'}>{r.ready ? '✓' : '✗'}</span>
      <div><strong>{r.name}</strong> <span>{r.note}</span>{r.route && <p>{r.route}</p>}</div>
    </li>)}</ol>
  </section>;
}

function Material({ text }: { text: Text }) {
  return <details className="sc-material">
    <summary>Read {text.label.charAt(0).toLowerCase() + text.label.slice(1)}{text.date ? ` · sent ${text.date}` : ''}</summary>
    {text.body ? <blockquote tabIndex={0}>{text.body}</blockquote> : <p className="sc-empty">{text.missing || 'Not saved yet.'}</p>}
  </details>;
}

function PartDetail({ part, checked }: { part: Part; checked: boolean }) {
  const of = (...st: string[]) => part.items.filter(it => st.includes(it.status));
  const fix = [...of('missing'), ...of('weak')];
  return <article className={`sc-part sc-r-${part.rating}`} id={`part-panel-${part.key}`} role="tabpanel" aria-labelledby={`part-tab-${part.key}`}>
    <header>
      <Dial counts={part.counts} size={58}/>
      <div><h3>{part.name}</h3><span className="sc-rating">{RATING[part.rating] || part.rating}</span></div>
      <Counts counts={part.counts}/>
    </header>
    <Reasons good={part.good} bad={part.bad} checked={checked}/>
    <Group items={fix} title={`Fix these · ${fix.length}`} kind="fix"/>
    <Group items={of('unknown', 'na')} title={`Not checked yet · ${of('unknown', 'na').length}`} kind="unknown"/>
    <Group items={of('ok')} title={`Doing well · ${of('ok').length}`} kind="ok"/>
    {part.text && <Material text={part.text}/>}
  </article>;
}

function Reviews({ reviews, labels, checked }: { reviews: NonNullable<Stage['reviews']>; labels: Record<string, string>; checked: boolean }) {
  const noun = reviews.kind === 'call' ? 'call' : 'conversation';
  return <section className="sc-reviews" aria-label={`Every ${noun}`}>
    <h3 className="sc-sub">Every {noun}, one by one</h3>
    {reviews.todo > 0 && <p className="sc-todo">{reviews.todo} {noun}{reviews.todo === 1 ? '' : 's'} still to {reviews.kind === 'call' ? 'grade' : 'review'}. Run /analytics.</p>}
    {!reviews.rows.length && !reviews.todo && <p className="sc-empty">{reviews.kind === 'call'
      ? 'No call transcripts in the last 28 days. Record every call with Fireflies, Fathom (free) or Meetily (free and open source).'
      : checked ? 'No client conversations in the last 28 days.' : 'Reviewed when you run /analytics.'}</p>}
    {reviews.rows.map(row => {
      const checks = Object.entries(row.checks || {});
      const applied = checks.filter(([, c]) => c.status !== 'na');
      const ok = applied.filter(([, c]) => c.status === 'ok').length;
      const n = applied.length ? Math.round(100 * ok / applied.length) : null;
      return <details key={row.job_id} className="sc-review">
        <summary>
          <span className={`sc-pill sc-dial-${tone(n)}`}>{ok}/{applied.length}</span>
          <span className="sc-review-title"><strong>{row.title || row.job_id}</strong>
            <small>{row.date}{row.messages ? ` · ${row.messages} messages` : ''}</small></span>
          {row.better && <span className="sc-better"><b>Next time:</b> {row.better}</span>}
        </summary>
        <div className="sc-reasons">
          <div className="sc-good"><h4>What went right</h4>{row.right?.length ? <ul>{row.right.map((r, i) => <li key={i}>{r}</li>)}</ul> : <p className="sc-empty">Nothing noted.</p>}</div>
          <div className="sc-bad"><h4>What went wrong</h4>{row.wrong?.length ? <ul>{row.wrong.map((w, i) => <li key={i}>{w}</li>)}</ul> : <p className="sc-empty">Nothing noted.</p>}</div>
        </div>
        <ul className="sc-chips">{checks.map(([key, c]) => <li key={key} className={`sc-chip sc-${c.status}`} title={c.quote ? `"${c.quote}"` : WORD[c.status]}>
          {MARK[c.status]} {labels[key] || key}</li>)}</ul>
      </details>;
    })}
  </section>;
}

/** Arrow keys, Home and End move along a row of tabs. */
function nextTab(i: number, n: number, key: string) {
  return key === 'ArrowRight' ? (i + 1) % n : key === 'ArrowLeft' ? (i - 1 + n) % n : key === 'Home' ? 0 : key === 'End' ? n - 1 : -1;
}

function StageSection({ stage, labels, checked }: { stage: Stage; labels: Record<string, string>; checked: boolean }) {
  const f = stage.funnel;
  const counts = sum(stage.parts);
  // Each stage opens on its weakest part, so the first thing read is the biggest problem.
  const weakest = [...stage.parts].sort((a, b) => (score(a.counts) ?? 101) - (score(b.counts) ?? 101))[0];
  const [open, setOpen] = useState(weakest?.key || '');
  const tabs = useRef<Record<string, HTMLButtonElement | null>>({});
  const part = stage.parts.find(p => p.key === open) || stage.parts[0];
  const known = (counts.ok || 0) + (counts.weak || 0) + (counts.missing || 0);
  return <section id={`stage-panel-${stage.key}`} role="tabpanel" aria-labelledby={`stage-tab-${stage.key}`}
    className={`sc-stage${stage.stuck ? ' sc-stuck' : ''}`}>
    <header className="sc-stage-head">
      <div>
        <p className="sc-label">Stage {stage.number}{stage.stuck && <span className="sc-flag">Losing deals here</span>}</p>
        <h2>{stage.title}</h2>
        <p className="sc-question">{stage.question}</p>
        {f && <p className="sc-rate"><strong>{f.out} of {f.in}</strong> {f.out_label} · {pct(f.out, f.in)}</p>}
      </div>
      <div className="sc-stage-score">
        <Dial counts={counts}/>
        <p>{known ? <><strong>{counts.ok || 0} of {known}</strong> checks good</> : 'Not scored yet'}</p>
      </div>
    </header>
    {stage.stuck ? <div className="sc-fixfirst" aria-label="Fix this first">
      <p className="sc-label">Fix this first</p>
      {stage.movers.length ? <Movers movers={stage.movers} title={stage.title}/>
        : <p className="sc-empty">The problem, why it matters and how to fix it are written when you run /analytics.</p>}
    </div> : <Movers movers={stage.movers} title={stage.title}/>}
    {!!stage.coach.length && <div className="sc-coach"><p className="sc-label">Coach's notes</p><ul>{stage.coach.map((c, i) => <li key={i}>{c}</li>)}</ul></div>}
    {part && <>
      <div className="sc-parts" role="tablist" aria-label={`Parts of ${stage.title}`}>{stage.parts.map((p, i) => {
        const on = p.key === part.key;
        const n = score(p.counts);
        return <button key={p.key} type="button" role="tab" id={`part-tab-${p.key}`} aria-selected={on} aria-controls={`part-panel-${p.key}`}
          tabIndex={on ? 0 : -1} className={`sc-part-tab${on ? ' sc-part-on' : ''}`} ref={node => { tabs.current[p.key] = node; }}
          onClick={() => setOpen(p.key)}
          onKeyDown={event => { const to = nextTab(i, stage.parts.length, event.key); if (to < 0) return; event.preventDefault();
            const key = stage.parts[to].key; setOpen(key); tabs.current[key]?.focus(); }}>
          <span className="sc-part-name">{p.name}</span>
          <span className={`sc-part-score sc-dial-${tone(n)}`}>{n === null ? '–' : n}</span>
          <Bar items={p.items}/>
          <span className="sc-part-rating">{RATING[p.rating] || p.rating}</span>
        </button>;
      })}</div>
      <PartDetail key={part.key} part={part} checked={checked}/>
    </>}
    {stage.reviews && <Reviews reviews={stage.reviews} labels={labels} checked={checked}/>}
  </section>;
}

export default function Scorecard({ view }: { view: ScorecardView | null | undefined }) {
  const stages = view?.stages || [];
  const stuck = stages.find(s => s.stuck);
  const [open, setOpen] = useState<string>(stuck?.key || stages[0]?.key || '');
  const tabs = useRef<Record<string, HTMLButtonElement | null>>({});
  useEffect(() => {
    const key = window.location.hash.replace('#stage-', '');
    if (stages.some(s => s.key === key)) setOpen(key);
  }, [stages]);
  if (!stages.length) return <p className="an-empty">The scorecard could not be read. Run <code>/analytics</code>.</p>;
  const shown = stages.find(s => s.key === open) || stuck || stages[0];
  const choose = (key: string, focus = false) => {
    setOpen(key);
    window.history.replaceState(null, '', `#stage-${key}`);
    if (focus) tabs.current[key]?.focus();
  };
  const step = (i: number, key: string) => {
    const to = nextTab(i, stages.length, key);
    return to < 0 ? null : stages[to].key;
  };
  return <div className="sc">
    {view?.sample && <p className="sc-banner">Example data: a sample freelancer, so you can see a finished weekly check-in. Never your own numbers.</p>}
    {!view?.checked && <p className="sc-banner">No weekly check-in yet. Everything code can count is filled in below. The rest fills in when you run <code>/analytics</code>.</p>}
    <Sources rows={view?.sources || []}/>
    <header className="sc-top">
      <p className="sc-label">Your Upwork scorecard{view?.week ? ` · ${view.week}` : ''}</p>
      <h1>{stuck ? <>You're losing deals at <span>{stuck.title.toLowerCase()}</span></> : 'Where you are losing deals'}</h1>
      {view?.reason ? <p className="sc-reason">{view.reason}</p> : !stuck && <p className="sc-reason">Run /analytics to find the stage that is losing you deals.</p>}
      <div className="sc-funnel" role="tablist" aria-label="Stages">{stages.map((s, i) => {
        const on = s.key === shown.key;
        return <div key={s.key} className={`sc-step sc-tone-${s.funnel?.tone || 'none'}${s.stuck ? ' sc-step-stuck' : ''}${on ? ' sc-step-on' : ''}`}>
          <button type="button" role="tab" id={`stage-tab-${s.key}`} aria-selected={on} aria-controls={`stage-panel-${s.key}`} tabIndex={on ? 0 : -1}
            ref={node => { tabs.current[s.key] = node; }} onClick={() => choose(s.key)}
            onKeyDown={event => { const to = step(i, event.key); if (to) { event.preventDefault(); choose(to, true); } }}>
            <span className="sc-step-n">Stage {s.number}</span>
            <strong>{s.title}</strong>
            <span className="sc-step-rate">{s.funnel ? `${s.funnel.out} of ${s.funnel.in} ${s.funnel.out_label}` : 'No data yet'}</span>
            <span className="sc-step-pct">{s.funnel ? pct(s.funnel.out, s.funnel.in) : '–'}</span>
            {s.stuck && <em>Losing deals here</em>}
          </button>
        </div>;
      })}</div>
      <p className="sc-hint">Click a stage to see every check in it.</p>
    </header>
    <StageSection key={shown.key} stage={shown} checked={!!view?.checked}
      labels={(view?.labels || {})[shown.reviews?.kind === 'call' ? 'calls' : 'conversation'] || {}}/>
  </div>;
}
