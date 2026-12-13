'use client';

import './scorecard.css';

/** The standard scorecard: one layout every member sees, with every stage, part and check shown.
 *  Nothing is filtered out. A check with no data shows as not checked, with what to supply.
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
export type ScorecardView = { checked: boolean; week?: string | null; saved_at?: string | null; stuck?: string | null; headline?: string | null;
  reason?: string | null; stages: Stage[]; labels?: Record<string, Record<string, string>>; sample?: boolean };

const MARK: Record<string, string> = { ok: '✓', weak: '~', missing: '✗', unknown: '?', na: '–' };
const WORD: Record<string, string> = { ok: 'Good', weak: 'Needs work', missing: 'Bad', unknown: 'Not checked', na: 'Did not apply' };
const RATING: Record<string, string> = { holding_back: 'Holding you back', weak: 'Could be better', fine: 'Good', unknown: 'Not checked yet' };
const HOW: Record<string, string> = { code: 'Counted from your data', threads: 'From every conversation', calls: 'From every call transcript', claude: 'Read from your material' };
const ORDER = ['missing', 'weak', 'ok', 'unknown'];

const total = (stages: Stage[], status: string) => stages.reduce((n, s) => n + s.parts.reduce((m, p) => m + (p.counts?.[status] || 0), 0), 0);
const pct = (k: number, n: number) => n ? `${Math.round(100 * k / n)}%` : '–';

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
      <dl>
        <dt>Why it's a problem</dt><dd>{m.why}</dd>
        <dt>How to fix it</dt><dd>{m.do}</dd>
        {m.test && <><dt>The test</dt><dd>A: {m.test.a}<br/>B: {m.test.b}</dd></>}
      </dl>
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
  return <li className={`sc-check sc-${item.status}`}>
    <span className="sc-mark" aria-label={WORD[item.status]} title={WORD[item.status]}>{MARK[item.status] || '?'}</span>
    <div>
      <p className="sc-check-head"><strong>{item.name}</strong><span className="sc-word">{WORD[item.status] || item.status}</span></p>
      <p className="sc-note">{item.note}</p>
      <p className="sc-detail"><span>Good looks like:</span> {item.standard} <em>{item.source}</em></p>
      <p className="sc-detail"><span>Why it matters:</span> {item.why}</p>
      {item.status !== 'ok' && <p className="sc-detail sc-fix"><span>How to fix it:</span> {item.fix}</p>}
      <p className="sc-how">{HOW[item.how] || item.how}</p>
    </div>
  </li>;
}

function Material({ text }: { text: Text }) {
  return <figure className="sc-material">
    <figcaption>{text.label}{text.date ? ` · sent ${text.date}` : ''}</figcaption>
    {text.body ? <blockquote>{text.body}</blockquote> : <p className="sc-empty">{text.missing || 'Not saved yet.'}</p>}
  </figure>;
}

function PartCard({ part, n, checked }: { part: Part; n: string; checked: boolean }) {
  return <article className={`sc-part sc-r-${part.rating}`}>
    <header>
      <span className="sc-part-n">{n}</span>
      <h3>{part.name}</h3>
      <span className="sc-rating">{RATING[part.rating] || part.rating}</span>
    </header>
    <Counts counts={part.counts}/>
    <Reasons good={part.good} bad={part.bad} checked={checked}/>
    {part.text && <Material text={part.text}/>}
    <ol className="sc-checks">{part.items.map(it => <CheckRow key={it.key} item={it}/>)}</ol>
  </article>;
}

function Reviews({ reviews, labels, checked }: { reviews: NonNullable<Stage['reviews']>; labels: Record<string, string>; checked: boolean }) {
  const noun = reviews.kind === 'call' ? 'call' : 'conversation';
  return <section className="sc-reviews" aria-label={`Every ${noun}`}>
    <p className="sc-label">Every {noun}, one by one</p>
    {reviews.todo > 0 && <p className="sc-todo">{reviews.todo} {noun}{reviews.todo === 1 ? '' : 's'} still to {reviews.kind === 'call' ? 'grade' : 'review'}. Run /analytics.</p>}
    {!reviews.rows.length && !reviews.todo && <p className="sc-empty">{reviews.kind === 'call'
      ? 'No call transcripts in the last 28 days. Connect Fireflies, Fathom or Otter so every call is recorded.'
      : checked ? 'No client conversations in the last 28 days.' : 'Reviewed when you run /analytics.'}</p>}
    {reviews.rows.map(row => {
      const checks = Object.entries(row.checks || {});
      const applied = checks.filter(([, c]) => c.status !== 'na');
      const ok = applied.filter(([, c]) => c.status === 'ok').length;
      return <article key={row.job_id} className="sc-review">
        <header><h4>{row.title || row.job_id}</h4><span>{row.date}{row.messages ? ` · ${row.messages} messages` : ''} · {ok} of {applied.length} checks</span></header>
        <div className="sc-reasons">
          <div className="sc-good"><h4>What went right</h4>{row.right?.length ? <ul>{row.right.map((r, i) => <li key={i}>{r}</li>)}</ul> : <p className="sc-empty">Nothing noted.</p>}</div>
          <div className="sc-bad"><h4>What went wrong</h4>{row.wrong?.length ? <ul>{row.wrong.map((w, i) => <li key={i}>{w}</li>)}</ul> : <p className="sc-empty">Nothing noted.</p>}</div>
        </div>
        {row.better && <p className="sc-better"><span>Next time:</span> {row.better}</p>}
        <ul className="sc-chips">{checks.map(([key, c]) => <li key={key} className={`sc-chip sc-${c.status}`} title={c.quote ? `"${c.quote}"` : WORD[c.status]}>
          {MARK[c.status]} {labels[key] || key}</li>)}</ul>
      </article>;
    })}
  </section>;
}

function StageSection({ stage, labels, checked }: { stage: Stage; labels: Record<string, string>; checked: boolean }) {
  const f = stage.funnel;
  const counts = ORDER.reduce((acc, s) => ({ ...acc, [s]: stage.parts.reduce((n, p) => n + (p.counts?.[s] || 0), 0) }), {} as Record<string, number>);
  return <section id={`stage-${stage.key}`} className={`sc-stage${stage.stuck ? ' sc-stuck' : ''}`} aria-labelledby={`stage-${stage.key}-title`}>
    <header className="sc-stage-head">
      <p className="sc-label">Stage {stage.number}{stage.stuck && <span className="sc-flag">Losing deals here</span>}</p>
      <h2 id={`stage-${stage.key}-title`}>{stage.title}</h2>
      <p className="sc-question">{stage.question}</p>
      {f && <p className="sc-rate"><strong>{f.out} of {f.in}</strong> {f.out_label} · {pct(f.out, f.in)}</p>}
      <Counts counts={counts}/>
    </header>
    {!stage.stuck && <Movers movers={stage.movers} title={stage.title}/>}
    {!!stage.coach.length && <div className="sc-coach"><p className="sc-label">Coach's notes</p><ul>{stage.coach.map((c, i) => <li key={i}>{c}</li>)}</ul></div>}
    {stage.parts.map((p, i) => <PartCard key={p.key} part={p} n={`${stage.number}.${i + 1}`} checked={checked}/>)}
    {stage.reviews && <Reviews reviews={stage.reviews} labels={labels} checked={checked}/>}
  </section>;
}

export default function Scorecard({ view }: { view: ScorecardView | null | undefined }) {
  if (!view?.stages?.length) return <p className="an-empty">The scorecard could not be read. Run <code>/analytics</code>.</p>;
  const stuck = view.stages.find(s => s.stuck);
  const all = Object.fromEntries(ORDER.map(s => [s, total(view.stages, s)]));
  return <div className="sc">
    {view.sample && <p className="sc-banner">Example data: a sample freelancer, so you can see a finished weekly check-in. Never your own numbers.</p>}
    {!view.checked && <p className="sc-banner">No weekly check-in yet. Everything code can count is filled in below. The rest fills in when you run <code>/analytics</code>.</p>}
    <header className="sc-top">
      <p className="sc-label">Your Upwork scorecard{view.week ? ` · ${view.week}` : ''}</p>
      <h1>{stuck ? <>You're losing deals at <span>{stuck.title.toLowerCase()}</span></> : 'Where you are losing deals'}</h1>
      {view.reason ? <p className="sc-reason">{view.reason}</p> : !stuck && <p className="sc-reason">Run /analytics to find the stage that is losing you deals.</p>}
      <ol className="sc-funnel">{view.stages.map(s => <li key={s.key} className={`sc-step sc-tone-${s.funnel?.tone || 'none'}${s.stuck ? ' sc-step-stuck' : ''}`}>
        <a href={`#stage-${s.key}`}>
          <span className="sc-step-n">Stage {s.number}</span>
          <strong>{s.title}</strong>
          <span className="sc-step-rate">{s.funnel ? `${s.funnel.out} of ${s.funnel.in} ${s.funnel.out_label}` : 'No data yet'}</span>
          <span className="sc-step-pct">{s.funnel ? pct(s.funnel.out, s.funnel.in) : '–'}</span>
          {s.stuck && <em>Losing deals here</em>}
        </a>
      </li>)}</ol>
      <Counts counts={all}/>
    </header>
    {stuck && <section className="sc-fixfirst" aria-label="Fix this first">
      <p className="sc-label">Fix this first · {stuck.title}</p>
      {stuck.movers.length ? <Movers movers={stuck.movers} title={stuck.title}/>
        : <p className="sc-empty">The problem, why it matters and how to fix it are written when you run /analytics.</p>}
    </section>}
    {view.stages.map(s => <StageSection key={s.key} stage={s} checked={view.checked}
      labels={(view.labels || {})[s.reviews?.kind === 'call' ? 'calls' : 'conversation'] || {}}/>)}
  </div>;
}
