---
description: "Your weekly check-in: fills in the standard scorecard (every stage, every check, good and bad), finds the stage losing you deals, says why and how to fix it, and split tests the fix."
argument-hint: ""
---

# /analytics

**One job: find exactly where the member is losing deals, why, and how to fix it, on a scorecard
that is the same for every member.** Every member's dashboard shows the same four stages, the same
parts and the same checks, in the same order ([code/standard.py](../../code/standard.py); print it
with `python3 code/standard.py`). Nothing is hidden and nothing is skipped: every check is judged
every week, good or bad, and a check with no data says so and what to supply.

The four stages, each one arrow of the funnel:

1. **Proposals**: do clients reply? Three parts decide it: **the proposal**, **the bio** and **the bio
   video**, plus the sending habits (volume, speed, which jobs). For about 99% of members this is the stage.
2. **Messages**: do replies turn into a booked call? Every conversation is read and reviewed.
3. **Sales calls**: do calls turn into an offer? Every call transcript is pulled (Fireflies, Fathom,
   Otter, tl;dv, Zoom or Upwork) and graded, and the coaching runs across all of them.
4. **Closing the deal**: do offers turn into a contract? The offer is checked for price, urgency,
   scarcity, a free first step (a demo or a portion done free), a guarantee, the ask, negotiation and follow-up.

The stuck stage is the first one below its aim, top first. It gets 1 to 3 movers: **the problem**,
**why it is a problem** (their own data) and **how to fix it**, big changes first: a new proposal
template, a re-recorded bio video, a rebuilt bio. The biggest testable one is split tested against
the old way and becomes the default once it is about 80% likely to win.

## ROADMAP

Refresh evidence, transcribe the bio video, review every conversation and call, judge every check
on every stage, name the problem and the fix, run or read the split test, agree this week's goals. First-run preparation may take longer. Wait for missing sources and goal
agreement. Every source is fetched first (`code/sources.py`): only the call recorder may stay missing.
Too few finished cases can leave a check unknown; coaching continues. Run on the member's Analytics day. Upwork access is read-only; nothing is sent.

## 1. Prepare and refresh

Claude reads `context/me.md`, [copy](../../references/copy.md), [goal library](../../references/goal-library.md), [coach brief](../../references/coach-brief.md), [leak checks](../../references/leak-checks.md), [split tests](../../references/split-tests.md) and [Upwork rules](../../references/upwork.md), then runs:

```bash
python3 code/workspace.py
python3 code/analytics.py last
python3 code/split_test.py status
```

Check `data/sync.json` and `list_accounts`. Use fresh saved state; if sync is absent, future-dated or older than 24 hours at the zoned run time, perform [/dashboard](dashboard.md) Steps 1–2 and [capture: dashboard](../../references/analytics-capture.md#dashboard), read/sync only. If disconnected, guide README's connection steps and wait for the member. Count every Upwork call.

On the first run, backfill proposals, invitations, contracts, Connects and earnings to the connector's documented limit. Page every proposal status, including Archived, to exhaustion; deduplicate IDs, retain the newest copy and classify its returned status. Preserve verified dates; name the uncovered period. Import absent historical leads through:

```bash
python3 code/pipeline.py add --file -
python3 code/sync.py apply --file -
```

Mark historical imports as imported; preserve existing matched leads and disclose any backfill limitation. Follow the capture hook for proposal insights, viewed observations, invitation dates and ledger evidence. Missing sources remain missing; checked-empty sources are explicit empty lists.

Ask only for reconnection or evidence the tools cannot supply. Code and its errors define accepted inputs; never edit pipeline data directly.

### Get every source first

Every member sees the exact same scorecard, so every member brings the same sources (Jono, 13 December
2026). Run `python3 code/sources.py` and get every source it marks missing before Step 3, in order:

- **Upwork connected and synced today.** Not connected: walk them through README "Connect Upwork" and
  wait. Never fill in a scorecard from stale or missing Upwork data.
- **Your profile saved.** Run /profile so it saves the title, bio, rate, skills, photo, portfolio and video link.
- **Your bio video transcribed.** `python3 code/loom.py bio <video link>`. A missing tool: run `./setup.sh`,
  then again. No video on the profile is not a gap: the scorecard marks it bad.
- **Every sales call recorded.** Ask whether they record their calls. If not, they install a note taker
  now, before the next call: Fireflies, Fathom (free) or Meetily (free and open source, runs on their own
  computer: github.com/Zackriya-Solutions/meetily). The client is always told the call is recorded
  ([Upwork compliance](../../references/upwork-compliance.md), part 9). Then get every held call's full
  transcript through [call transcript](../../references/call-transcript.md). This is the only source that
  may stay missing, and only after they have been offered all three.

Run `python3 code/sources.py` again until only the recorder can be missing. `diagnosis.py save`
refuses the week while any other source is missing, and the dashboard lists every missing one at the top.

## 2. Recover source evidence and missed weeks

Obtain calls through [call transcript](../../references/call-transcript.md): Fireflies first when the member uses it, then whatever note taker they use (Fathom, Meetily, Otter, tl;dv, Zoom or Upwork's own). Every held call without a transcript shows on the scorecard as a gap with that route. A recap proves held, never its absence a no-show. Requested meetings remain requested; preserve sessions and reschedules. Reuse `jobs/<id>/call-review.md`; invoke [/call-review <id>](call-review.md) only for an unreviewed session. Preserve verified session identity, language and completeness; a summary or excerpt cannot support a whole-call review.

Then run:

```bash
python3 code/analytics.py compute --catch-up
python3 code/analytics.py compute
```

Register or deploy nothing. A failed check is a source gap, never a human click. Review missed-week previews chronologically and every unresolved goal due through the gap. Current recording appends catch-up history atomically; never record previews separately or invent past agreements. Unreconstructible historical facts remain unknown. Tell the gap as one story, beginning with elapsed time. Explain: "Missed a week? Next time you run /analytics it catches up on everything since your last check-in."

Ask for each unavailable source through its exact recovery route; hold affected claims if code cannot preserve the history.

## 3. Fill in the whole scorecard

Compute's `verdict` names the stuck stage: the first one below its aim, top first. Use it unchanged;
its `headline` and `reason` head the scorecard. Then gather the member's own material:

```bash
python3 code/diagnosis.py media                 # photo and portfolio images, and the bio video link
python3 code/loom.py bio <bio video link>       # the bio video, word for word, and a frame every 5 seconds
python3 code/diagnosis.py facts
```

`facts` prints the whole standard: all four stages, every part and every check, with what good looks
like, why it matters and how to fix it. Every check says where its answer comes from:

- `code`: counted by code from the pipeline, sent letters, threads, transcripts and the saved profile. Never typed in.
- `threads`: each conversation in `threads_to_review` read in full, oldest first, and reviewed **once**:
  every thread check graded (`ok`, `weak`, `missing`, or `na` when it did not apply), what went right,
  what went wrong, and the one thing to send differently. Saved beside the thread with its fingerprint;
  reviewed again only when the thread changes.
- `calls`: each call in `calls_to_grade` graded **once** from its whole transcript the same way, with what
  went right, what went wrong and how it could have gone better. Regraded only when the transcript or
  the checklist changes.
- `claude`: read from the member's own material and judged against the printed standard:
  - **the proposal**: the last 12 sent letters (`jobs/<id>/application.sent.md`) and, for each Loom linked
    in them, `python3 code/loom.py <id> <url>` and `python3 code/loom.py frames <id> <url>`: look at every frame.
  - **the bio**: title, overview, rate, skills and portfolio from the saved profile; look at the photo
    and portfolio images. Judge it against the five-part bio formula in [profile](../../references/profile.md).
  - **the bio video**: the transcript in `data/profile-video.md` and every frame in `data/profile-video-frames/`.
    No video is `missing` on every bio video check, never skipped.
  - **the offer**: every offer sent after a call (`jobs/<id>/proposal.md`) and the thread around it.
    Urgency and scarcity pass only when true; an invented deadline is `missing`.

**House rules for judging** (Jono, 13 December 2026):
- Videos are ready-made, one per service. Never mark a proposal down for a video that is not custom:
  speed beats a custom video, so the letter is customised and the video is not.
- Results lead with money, earned or saved. Then time saved, pain avoided, fun or status.
- Proof not strong enough yet: the fix is to post a job in the community offering to work for free, for
  experience, a case study and a video testimonial.
- Closes are warm and human ("I really look forward to chatting with you soon"). A scripted line such as
  "send me what you have, even if it is messy" reads as AI and is `weak`.
- A call has a real connection only when you both genuinely bonded over something you share: sports,
  food, travel, work, entrepreneurship, investing. A polite, warm chat alone is `weak`.

**Judge every `claude` check on every stage, every week**, not only the stuck one. Statuses: `ok`,
`weak`, `missing`, `unknown`. `unknown` needs the reason in the note ("No offers sent in the last 28
days"), never a guess. Part ratings are computed from items, never typed.

**Write out every reason.** Each part gets `good` and `bad`: every reason it is good and every reason
it is bad, each a short line with the number or the quote from their own material. Leave nothing out
and do not soften it. Only a part where every check is unknown may have neither.

Then be a coach. Each stage can open on its **movers**: the problem (`title`), why it is a problem
(`why`, their own data) and how to fix it (`do`), 1 to 3 changes that get 90% of that stage's result.
Big swings only: a new proposal structure, a new call plan, a new offer. Never a one-sentence tweak.
The stuck stage always has them; Messages and Sales calls have them once 3 or more reviews show a
problem; any other stage may. A stage can carry a **coach's note**, 1 to 5 lines on the patterns across
all its conversations or calls. **Exactly one mover of the stuck stage carries the split test**: the
highest one that can be tested (a habit such as volume or speed is just done, `"habit": true`).

**The mover audit.** Before saving, ask of each mover: if they did only this, would that stage's number
move, and does their own data prove the problem? Code then checks, and refuses a mover that fails:
- it cites `evidence`, the items that prove it, as `area.part.item` from facts, all from its own stage
- every cited item is `missing` or `weak`, and at least one is measured (`code`, `threads` or `calls`).
  A gap against a standard alone stays in the checks; it is not a mover
- the evidence covers 3 or more cases ("0 of 1" is an anecdote)
- every number in `why` appears in the cited items

Save everything in one go:

```bash
python3 code/diagnosis.py save --file -
```

`{"areas": {"replies": {"movers": [{"title": "<the problem>", "why": "<their data>", "do": "<the fix>", "evidence": ["replies.proposal.opener"], "test": {"stage": "proposal", "a": "<what they send now>", "b": "<the whole new version>", "b_checks": ["question", "offer", "video"]}}], "parts": [{"key": "proposal", "good": ["..."], "bad": ["..."], "items": [{"key": "proof", "status": "missing", "note": "No client named."}]}]}, "conversations": {...}, "calls": {"coach": ["..."], "movers": [...], "parts": [...]}, "closing": {...}}, "threads": [{"job_id": "<id>", "checks": {"answered": {"status": "ok", "quote": "..."}, ...}, "right": ["..."], "wrong": ["..."], "better": "<one line>"}], "calls": [{"job_id": "<id>", "checks": {"agenda": {"status": "missing", "quote": "..."}, ...}, "right": ["..."], "wrong": ["..."], "better": "<one line>", "followed": "A"}]}`

Saving starts the mover's test. While a test runs, leave `test` out: it stays on the first mover of its
stage, and save refuses if that stage has none (ship or stop it first). `followed` is needed only for a
call in a running call test. Code refuses: edited measured items, any `claude` check left out on any
stage, a part with data but no good or bad written, any unreviewed conversation or ungraded call, a
stuck stage without movers, a mover that fails the audit, more than three on a stage, and anything but
one test on the stuck stage.

Use compute's unchanged output for every number, state, focus, period and evidence population. Read leads with:

```bash
python3 code/pipeline.py get <id>
```

Read every conversation and every call transcript in the window, whatever the stuck stage.

### Coaching rubrics

Judge from the coach brief, the full post and the verified thread or call. Every correction includes the quoted passage, missed point, grounded replacement and next instruction.

For chats, paginate read-only `get_messages` / `list_messages` to documented exhaustion and read oldest first. Judge the client's question answered and a clear ask for a call, an Upwork meeting invite or two times. Timing comes from code. Honour stated decisions and agreed steps; count patterns only through code.

The comparable call scan covers: (1) opening/agenda within two minutes; (2) current state; (3) problem and cost; (4) goal/scope; (5) budget before price; (6) decision maker/timeline; (7) distinguishing proof addressing the client's concern; (8) objections invited/handled; (9) agreed next step on Upwork, owner, terms and deadline. Credit sourced information already established; explain inapplicable points. Reuse the full saved review, exact turning quotes, better wording, fix, example, read and next message. If its original scan was not recorded, use `/call-review` to record it without new judgment; otherwise name the writer gap. On top of the nine points, check the sales-call and closing items in [leak checks](../../references/leak-checks.md): a real connection, a clear offer, price said, timeline said, the close asked for.

Separate stated, observed and unknown loss reasons. Save assessments only through:

```bash
python3 code/pipeline.py note <id> 'analytics job_fit: {"state":"pass","reason":"<quoted judgment>"}'
python3 code/pipeline.py note <id> 'analytics lost_reason: {"kind":"stated","reason":"<verified reason>"}'
python3 code/pipeline.py record <id> --file -
python3 code/analytics.py compute --file -
```

Use actual judgments in tagged notes. Supply evidenced reviews, eligible/completed goal cases, keep/adjust/stop decisions and live source gaps to compute. Keep execution separate from effect; no opportunity means untested. Offer the simpler fallback after two undone weeks. Preserve code's focus; disclose disagreement with supported coaching rather than overwrite it. Badge award lines from the writers are never shown to the member.

Ask one targeted question only when evidence cannot distinguish an obstacle; request missing sent copy, complete thread or attributed transcript through its capture/source route.

## 4. Call the running test

Hands-off for the member: Claude builds, starts, checks and calls the test; the member only sends what the commands write. Follow [split tests](../../references/split-tests.md).

Run this **before** step 3's save. Read `python3 code/split_test.py status`. Leads sent differently from their side (an edited draft, a call that went the other way) are left out and counted; name the count in one line. On **ship B** or **keep A**, call it without asking: `python3 code/split_test.py ship B` (or `A`), write the winner under `## Split test winners` in `context/me.md` (a follow-up rhythm goes on `**Follow-up days:**`), and tell the member what is now their default. Step 3's save then starts the next test from the movers. On **keep going**, say how many finished leads each side has.

Build B in full before saving: the new proposal, reply, call plan or offer, saved where its writing command reads it. The writing commands assign each lead its side.

## 5. Write and check the weekly coaching

Claude writes the weekly summary in the fixed order and tone of the coach brief's weekly report section; [report example](../../references/chat-report-example.md) is the approved text. Obtain facts from the final prepared snapshot and check the report against that same snapshot:

```bash
python3 code/analytics.py facts --snapshot <snapshot-file>
python3 code/analytics.py check-report <report-file> --snapshot <snapshot-file>
```

Require check-report PASS before displaying; fix every rejected value, period or unsupported claim. Quote `verdict.reason` exactly as code wrote it. Fix lines start with "The fix:" and the test line with "The test:"; both are instructions, so their numbers are not checked. Every other number must pass, so say what is wrong in words, not counts. No tables, scores, badges or code blocks in the member's report.

Each early week improves one habit, checks use of the prior fix, resolves low activity, or decides what to keep/change. Baseline collection never implies established improvement.

Ask for source gaps or a decision needed to resolve a supported obstacle; recommendations alone do not save goals.

## 6. The dashboard is the standard scorecard

The analytics page reads `code/diagnosis_view.py` and shows the same layout for every member, in
this order: where they are losing deals (the stuck stage, compute's reason, the four stage boxes with
their counts), **Fix this first** (the stuck stage's problem, why and fix, with the running test), then
all four stages in full. Each stage shows its count, its movers and coach's note, and every part: the
part's rating, every reason it is good and bad, the member's own material word for word (the latest
proposal, the bio, the bio video transcript), and every check with what was found, what good looks
like, why it matters and how to fix it. Messages lists every reviewed conversation and Sales calls
every graded call, each with what went right, what went wrong and what to do next time.

Nothing is filtered: a check with no data shows as not checked with what to supply. Before the first
check-in the page still shows the whole scorecard, with code's own counts filled in. The **Your
numbers** tab keeps the weekly scorecard of rates. Achievements stay hidden. Claude never builds a
separate page or summary in place of this one: the member's screen and every other member's look the same.

## 7. Agree the fixes, record and read back

The week's goals are the plan's steps from step 3, one to three, the biggest as the primary focus. Prefer this member's supported improvements, otherwise the goal library. Explain cue, action, fallback and review date. Ask for agreement before saving; dismissal leaves proposals unsaved. Help implement the agreed reply template or call opener without sending.

```bash
python3 code/analytics.py goals add --file -
python3 code/analytics.py compute --file -
python3 code/analytics.py record --file -
python3 code/analytics.py last
python3 code/analytics.py onepager --file <snapshot-file>
python3 code/pipeline.py prune
```

Pass only agreed goals for the current week, then recompute the completed coaching/report object. Preserve returned computed content. After recomputation, recheck the report against that snapshot before display or record. Record once; add `--replace` only when the member requests correction of that week's record. Read back goals/report. Generate the community card through code only, using agreed library IDs and the library's question ID; never handwrite public wording. Money appears only with Share money: yes. Prune and finish with CLAUDE.md's completion report and measured `Upwork calls: N`. Missing agreement or a refused write stays HELD.
