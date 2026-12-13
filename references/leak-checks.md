# Leak checks

Every check /analytics fills in lives in `code/standard.py`, each with what good looks like, why it
matters, how to fix it and its source; `python3 code/standard.py` prints them all. This file explains
the thinking behind them.

Code decides the stuck stage: the first one below its aim, top first. Fix the top, and the stage moves
down. Every stage is checked in full every week, so the member sees how they are doing on every check,
good or bad, and every member's scorecard looks the same. The stuck stage opens on 1 to 3 movers (the
problem, why it is a problem, how to fix it), the big changes that get 90% of its result, and the
highest one that can be tested is split tested ([split tests](split-tests.md)). Never a one-sentence tweak.

## 0. Volume and the right jobs

Leaks when: fewer proposals than the member's goal, or jobs all over the place.
- `python3 code/leak.py`: sent against the goal (ideally 10 a day, 5 to 7 days a week, the member picks), days with none
- Job mix: one kind of offer, or a spread across unrelated work? Read the titles, not only the tracks
- Job fit from code: lane and rate
Fix: a habit. A fixed daily slot for sending; one offer and the tracks that find it.

## 1. Proposal replies

Leaks when: the reply rate is below target (platform average 7.45%, GigRadar).
- Speed: `python3 code/leak.py` speed block. Replies come from the first 30 minutes.
- Competition: bids on jobs that already had 20+ proposals.
- Never opened means the row lost: profile photo, title, rate, the letter's first two lines, how late the bid was.
- Opened with no reply means the inside lost:
  - the proposal: client's problem first, one matching proof, the offer, the ask (`/proposal`'s formula)
  - results as a number, money first (earned or saved), then time saved, pain avoided, fun or status
  - proof not strong enough yet: post a job in the community offering to work for free, for experience,
    a case study and a video testimonial
  - the close: warm and human ("I really look forward to chatting with you soon"), never a scripted line
  - the video: one ready-made video per service, sent with every proposal, opening on the problem, not
    "Hi, my name is". A custom video only for a job they really want: speed beats a custom video
  - the profile: bio video, bio built on the formula in `references/profile.md`, pricing against the market, portfolio pieces that match the job
Test: `proposal` for the letter or the video; `profile` for the profile, before against after.

## 2. Conversations

Leaks when: replies don't become calls.
- Speed: first reply time from code.
- Follow-ups: day 3 and day 7 sent? No follow-up means the member gave up.
- Messaging, per thread: answered their question, one qualifying question, two concrete call times.
Test: `messages`, such as two call times against an open question.

## 3. Sales calls

Leaks when: booked calls don't happen, or held calls go nowhere. Read the Fireflies
transcripts (`references/call-transcript.md`).
- A real connection: something you both genuinely share (sports, food, travel, work, entrepreneurship,
  investing), not just a warm chat
- A clear offer: the solution in one or two sentences, tied to their problem
- Price said out loud
- Timeline said out loud
- A clear call to action: the next step asked for, with a date
Test: `call`, such as the price said on the call against left for later.

## 4. After the call

Leaks when: held calls don't get a proposal, or it goes out late.
- Sales-call proposal sent within 30 minutes of the call ending
- Next call scheduled before hanging up
- Pre-hiring deliverables sent when they help: a mockup, a short audit, a Loom of their own account
Test: `after-call`, such as a pre-hire deliverable against none.

## 5. Closing

Leaks when: proposals and offers aren't won.
- Asked for the close, in plain words
- Pricing clear: one number or one choice, no maze
- Offer, guarantee and timeline all clear in the proposal
Test: `close`, such as with a guarantee against without.
