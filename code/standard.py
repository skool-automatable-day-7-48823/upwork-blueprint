#!/usr/bin/env python3
"""The standard analytics scorecard: the one checklist every member's dashboard shows, in full.

Every member sees the same four stages, the same parts and the same checks, in the same order.
Nothing is hidden: a check with no data yet still shows, marked not checked, with what to supply.

    Stage 1  Proposals        proposals sent -> got a reply     parts: proposal, bio, bio video, sending habits
    Stage 2  Messages         reply -> booked call              parts: speed, what you send, follow-ups
    Stage 3  Sales calls      call held -> offer sent           parts: recordings, on the call, talk time, after
    Stage 4  Closing the deal offer sent -> contract            parts: your offer, the decision

Each check carries what good looks like, why it matters, how to fix it, where the standard comes
from, and where its answer comes from:
    code     counted by code from the pipeline, sent letters, threads, transcripts and the profile
    threads  each conversation graded once from its full thread, then counted across threads
    calls    each call graded once from its transcript, then counted across calls
    claude   read and judged from the member's own material (profile, bio video, letters, offers)

    python3 code/standard.py            print the whole checklist as plain text
"""

GIGRADAR = 'GigRadar, 134k proposals'
UPWORK = 'Upwork help center'
COURSE = 'Course method'
BIO = 'Course bio formula'
GONG = 'Gong Labs, 25,000+ sales calls'
PERSUASION = 'Persuasion research'

# What every proof check tells a member whose proof is not strong enough yet (Jono, 13 December 2026).
FREE_WORK = ('No proof strong enough yet? Post a job in the community offering to work for free. '
             'Business owners there trade experience, a case study and a video testimonial for it.')
# Results lead with money: clients care about it more than anything else (Jono, 13 December 2026).
MONEY_FIRST = 'Money first, earned or saved. Then time saved, pain avoided, fun, or status.'
# A close that sounds like a person, never a scripted line (Jono, 13 December 2026).
HUMAN_CLOSE = '"I really look forward to chatting with you soon."'

AREAS = ('replies', 'conversations', 'calls', 'closing')
TITLES = {'replies': 'Proposals', 'conversations': 'Messages', 'calls': 'Sales calls', 'closing': 'Closing the deal'}
SUBTITLES = {'replies': 'Do clients reply to your proposals?', 'conversations': 'Do replies turn into a booked call?',
             'calls': 'Do calls turn into an offer?', 'closing': 'Do offers turn into a contract?'}
FUNNEL_KEY = {'replies': 'proposals', 'conversations': 'messaging', 'calls': 'calls', 'closing': 'offers'}
STATUSES = ('ok', 'weak', 'missing', 'unknown')


def check(key, name, good, why, fix, source, how):
    return {'key': key, 'name': name, 'good': good, 'why': why, 'fix': fix, 'source': source, 'how': how}


def part(key, name, items, text=None):
    """One part of a stage. `text` names the member's own material shown beside it in full."""
    return {'key': key, 'name': name, 'items': items, 'text': text}


# ---------------------------------------------------------------- stage 1: proposals

PROPOSAL = part('proposal', 'The proposal', [
    check('opener', 'First two lines are about them',
          'About their job, no "Hi, I\'m". The first two lines are all a client sees in the list.',
          'Clients choose which proposals to open from that preview. A generic opener gets skipped unread.',
          'Open on their problem or goal in their own words: "Saw you need X so that Y."', COURSE, 'code'),
    check('personal', 'Personal to their job',
          'Names something only their post has: their tool, their site, their deadline.',
          'Proves you read the post. A copy-paste letter is spotted in one line.',
          'Quote one detail from their post in the first lines.', COURSE, 'code'),
    check('offer', 'Offer and guarantee',
          '"My goal is to get you X in Y, or Z", in one line.',
          'Takes the risk off the client, so yours is the easy yes among 20 letters.',
          'Add one line: the outcome, the timeframe, and what you do if you miss it.', COURSE, 'code'),
    check('result', 'A result with a number, mostly money',
          'What changed for a client like them, as a number. ' + MONEY_FIRST,
          'Clients care about money more than anything else. A number is proof they can picture. "Helped many clients" is not.',
          'Add your closest result from context/me.md as a number, in money if you can: "+$12k a month in sales". '
          'No money result? Use time saved, pain avoided or status.', COURSE, 'code'),
    check('proof', 'Social proof like theirs',
          'A named client, a review or a case like their job.',
          'Clients hire the person who has done it before for someone like them.',
          'Name the closest past client or review, and say in half a line why it is like their job. ' + FREE_WORK, COURSE, 'claude'),
    check('order', 'In the course order',
          'Hook, offer, guarantee, video, social proof, results, about you, call to action.',
          'The order answers the client\'s questions in the order they ask them. Out of order, they stop reading.',
          'Rebuild the template in that order. /proposal writes it this way.', COURSE, 'claude'),
    check('tone', 'Warm and human',
          'A hello by name, plain words, soft offers ("I\'d love to"), no markdown, no AI phrasing.',
          'A stiff or robotic letter loses trust in one line, however good the proof.',
          'Read it out loud. Cut every line you would not say to them on a call.', COURSE, 'claude'),
    check('close', 'Ends warm and human',
          'The last line sounds like a person: ' + HUMAN_CLOSE + ' Never a scripted line that reads as AI.',
          'A human close makes them want to talk to you. A scripted one sounds like a bot, and bots get skipped.',
          'End on one warm line you would say out loud: "I really look forward to jumping on a call with you soon."', COURSE, 'claude'),
    check('video', 'A video with every proposal',
          'One ready-made video per service you offer, sent with every proposal. A custom video only on a job you really want.',
          'A video sets you apart. But speed wins more replies than a custom video, so a ready-made one lets you send in minutes.',
          'Record one 2-minute video per service and attach it to every proposal. Customise the letter, not the video.', COURSE, 'code'),
    check('video_opens', 'Video: first 10 seconds on their problem',
          'Opens on the problem your service solves for clients like them, not "Hi, my name is".',
          'Clients decide in seconds whether to keep watching.',
          'Start with the problem: "If your store gets traffic but not sales, this is for you."', COURSE, 'claude'),
    check('video_screen', 'Video: your work on screen',
          'A real result or past project for that service on screen, seen in the screenshots.',
          'Seeing the work, and its number, proves you can do it for them too.',
          'Show one past project and its result on screen while you talk.', COURSE, 'claude'),
    check('video_energy', 'Video: smiling and eye contact',
          'Warm and awake on camera.',
          'Clients hire people they like. Flat energy reads as not interested.',
          'Camera at eye level, light in front of you, smile on the first line.', COURSE, 'claude'),
], text='Your latest proposal')

BIO_PART = part('bio', 'The bio', [
    check('title', 'Title',
          'Names the result for the client you want, not a list of job labels.',
          'The title is read in search and on every proposal before anything else.',
          'Rewrite it as who you help and the result: "Shopify CRO: more sales from the traffic you have".', 'Top-earner profiles', 'claude'),
    check('hook', 'Opens with a hook in "you"',
          'The first lines speak to the client in "you" and end on one risk reversal.',
          'The first lines show before "more". If they are about you, the client stops there.',
          'Start with their result and the risk you take away: "You get X, or I keep working free."', BIO, 'claude'),
    check('social_proof', 'Social proof',
          'Who vouches for you and what you were trusted with: named clients, brands, reviews.',
          'A bio cannot link out, so trust rests on names and specifics.',
          'Add the strongest names from context/me.md, strongest first. ' + FREE_WORK, BIO, 'claude'),
    check('results', 'Up to three results with numbers, mostly money',
          'Up to three results, strongest first, each with a number. ' + MONEY_FIRST,
          'Clients care about money more than anything else, and numbers are hard to fake, so clients believe them.',
          'Add three bullets: the client, the change, the number. Lead with money. ' + FREE_WORK, BIO, 'claude'),
    check('offer', 'What you do, as an offer',
          'Two lines about you with the offer as simple stages that fit any job you bid on.',
          'Clients need to see what working with you looks like before they message.',
          'Write the offer as stages: "We find X, I fix Y, you see Z."', BIO, 'claude'),
    check('fear', 'Answers their biggest fear',
          'Answers the worry clients have, usually "it will break" or "I won\'t own it".',
          'An unanswered fear is the silent reason a client does not reply.',
          'Add one line that answers it head on.', BIO, 'claude'),
    check('cta', 'Ends warm and human',
          'A close you would say out loud: ' + HUMAN_CLOSE + ' Never a scripted line that reads as AI.',
          'A human close invites the message. A scripted one, like "send me what you have, even if it\'s messy", sounds like AI.',
          'End on one warm line: "I really look forward to jumping on a call with you soon."', BIO, 'claude'),
    check('readable', 'Easy to read',
          'Grade 7 reading level or under, short lines.',
          'Plain pages converted at about twice the rate in the readability research.',
          'Shorter sentences, everyday words, one idea a line.', 'Flesch-Kincaid grade', 'code'),
    check('photo', 'Photo',
          'A clear, friendly face, looked at, not assumed.',
          'The photo shows next to every proposal you send.',
          'Face the light, head and shoulders, smile, plain background.', UPWORK, 'claude'),
    check('rate', 'Rate',
          'Fits your proof: about $20 an hour with no reviews, rising after every two finished clients.',
          'Too high with no reviews gets no replies. Too low reads as low quality.',
          'Set the entry rate on Upwork by hand, and raise it after two finished clients.', COURSE, 'claude'),
    check('skills', 'Skills',
          'Every slot filled, up to 20, in Upwork\'s exact spelling.',
          'Skills are search filters. An empty slot is reach given away.',
          'Fill every slot with skills from real job posts you bid on.', COURSE, 'claude'),
    check('portfolio', 'Portfolio',
          'Four pieces that match the jobs you bid on, with images or video.',
          'Clients check the portfolio for work like theirs before they reply.',
          'Add four pieces that match your jobs. /profile writes them.', 'Top-earner profiles', 'claude'),
    check('seen', 'Clients open your proposals',
          'Clients open most proposals on quieter jobs.',
          'If proposals are not opened, the preview and profile are the problem, not the letter.',
          'Fix the first two lines and the title first.', UPWORK, 'code'),
], text='Your bio')

BIO_VIDEO = part('bio_video', 'The bio video', [
    check('exists', 'A video on your profile',
          'Required: a short video on the profile, a YouTube link with monetisation off.',
          'It is the only place a client sees and hears you before replying.',
          'Record one this week. /profile writes the script in the bio\'s five parts.', COURSE, 'code'),
    check('hook', 'First 10 seconds: who you help and the result',
          'Opens on the client and the result, not "Hi, my name is".',
          'Most viewers decide in the first seconds whether to keep watching.',
          'Open with: "If you run X and want Y, this is for you."', COURSE, 'claude'),
    check('proof', 'Shows proof',
          'A named client, a result with a number (money first), or work on screen.',
          'Proof on video is believed more than proof in text.',
          'Add one client story with its number in the middle of the video. ' + FREE_WORK, BIO, 'claude'),
    check('offer', 'Says what you do and how it works',
          'The offer as simple stages, the same as the bio.',
          'The client should know what happens after they message you.',
          'Say the stages out loud: "First we..., then I..., then you..."', BIO, 'claude'),
    check('cta', 'Ends warm and human',
          'Ends on a line you would say to a friend: ' + HUMAN_CLOSE,
          'A warm close leaves them wanting to talk to you. A scripted one sounds like AI.',
          'Close on one warm sentence: "I really look forward to jumping on a call with you soon."', BIO, 'claude'),
    check('length', 'Short',
          'About 60 to 90 seconds.',
          'Long intros lose viewers before the ask.',
          'Cut to the hook, one proof, the offer and the ask.', COURSE, 'code'),
    check('camera', 'Face, light and sound',
          'Face on camera, smiling, eye contact, clear sound, light in front.',
          'Bad sound or a dark face reads as low effort.',
          'Sit facing a window, phone at eye level, a cheap clip-on mic.', COURSE, 'claude'),
], text='Your bio video, word for word')

HABITS = part('habits', 'Sending habits', [
    check('goal', 'Daily goal met',
          'Your own goal, every working day.',
          'Replies are a numbers game first. Too few proposals and nothing else can be judged.',
          'Block the same hour every working day for proposals.', 'Your goal', 'code'),
    check('missed', 'No days with none',
          'No working day without proposals.',
          'Gaps lose the fresh jobs, where replies come from.',
          'Send at least one on your busiest day.', 'Your goal', 'code'),
    check('fast', 'Sent within 10 minutes',
          'Sent in 3 to 4 minutes: 11.9% replies. At 30 to 45 minutes: 5.3%.',
          'Early proposals are read first and replied to twice as often.',
          'Turn on job alerts and send within 10 minutes of posting. A ready-made video per service keeps you fast.', GIGRADAR, 'code'),
    check('crowd', 'Quiet jobs, not crowded ones',
          'Most bids on jobs with under 15 proposals.',
          'On a crowded job you are one of 50. On a quiet one, one of 5.',
          'Skip jobs with 15+ proposals unless you are a perfect fit.', 'Your data', 'code'),
    check('mix', 'One kind of job',
          'One offer, so your proof fits every proposal.',
          'Proof that matches the job is what gets the reply.',
          'Pick the one kind of job your proof fits best and bid on that.', 'Your data', 'code'),
    check('budget', 'Inside their budget',
          'Your bid inside the budget the client posted.',
          'A bid over budget is filtered out before your letter is read.',
          'Bid inside the posted budget and sell the upgrade on the call.', 'Your data', 'code'),
    check('clients', 'Clients who hire',
          'Payment verified, and has hired or spent before.',
          'Unverified clients with no history rarely hire anyone.',
          'Filter to payment verified clients who have spent before.', UPWORK, 'code'),
])

# ---------------------------------------------------------------- stage 2: messages

THREAD_ITEMS = (
    check('answered', 'Answered their question',
          'Every client question answered straight, before anything else.',
          'An unanswered question reads as not listening.',
          'Answer their question in the first line, then move on.', COURSE, 'threads'),
    check('qualify', 'Asked about their job',
          'One question about their goal, budget or timeline.',
          'Questions keep them talking and tell you if the job is worth a call.',
          'Ask one question per message about what they want.', COURSE, 'threads'),
    check('asks_call', 'Asked for a call',
          'A short call, with two times or a booking link, once there is interest.',
          'Deals close on calls, not in chat. No ask, no call.',
          'Every reply ends with: "Free for 15 minutes Tuesday 2pm or Wednesday 10am?"', COURSE, 'threads'),
    check('warm', 'Warm and personal',
          'Uses their name, matches their tone, sounds like a person.',
          'People reply to people they like.',
          'Hello by name, short lines, contractions, no templates.', COURSE, 'threads'),
    check('confident', 'Confident, not needy',
          'No begging, no early discount, no "any update?".',
          'Neediness lowers your price and their trust.',
          'Lead every message with value: an idea for their business, then the ask.', COURSE, 'threads'),
    check('free_work', 'No free consulting in chat',
          'Enough to prove you know it, the full solution saved for the call.',
          'Solving it in chat gives them no reason to hire you.',
          'Give one insight, then: "Happy to walk you through the rest on a quick call."', COURSE, 'threads'),
)

SPEED = part('speed', 'How fast you answer', [
    check('median', 'Typical first answer',
          'Within 5 minutes, in working hours.',
          'Clients message several freelancers. The first good answer gets the call.',
          'Upwork app notifications on, and answer inside 5 minutes in working hours.', 'Course target', 'code'),
])

SENT = part('sent', 'What you send', [*THREAD_ITEMS,
    check('grade', 'Easy to read',
          'Grade 7 reading level or under.',
          'Hard-to-read messages get skimmed and left.',
          'Short sentences, plain words, one idea per line.', 'Flesch-Kincaid grade', 'code'),
    check('wrote_back', 'Clients who answered you',
          'Most clients write back or book the call after your reply.',
          'This is the result of everything above.',
          'Fix the weakest check above first.', 'Your data', 'code'),
])

FOLLOW = part('follow_ups', 'Follow-ups and show-ups', [
    check('on_time', 'Follow-ups on day 3 and 7',
          'Day 3 and day 7 of silence, then stop.',
          'Most replies come from the follow-up, not the first message.',
          'Follow up on day 3 and day 7 with one new idea each. /dashboard drafts them.', COURSE, 'code'),
    check('held', 'Booked calls that happened',
          'Nine in ten booked calls happen.',
          'A no-show is a lost deal you already won once.',
          'Send a reminder the day before and an hour before, with the agenda.', 'Course target', 'code'),
])

# ---------------------------------------------------------------- stage 3: sales calls

CALL_ITEMS_FULL = (
    check('agenda', 'Opened with an agenda',
          'Within two minutes: why you are here, what you will cover, what happens at the end.',
          'An agenda puts you in charge of the call and makes the close expected.',
          'Open with: "I\'ll ask about X, show you Y, and if it fits we agree next steps."', COURSE, 'calls'),
    check('rapport', 'A real connection',
          'You genuinely got along over something real you both share: sports, food, travel, work, '
          'entrepreneurship, investing. Not just a polite, warm chat.',
          'People buy from people they like and feel like them. Small talk is forgotten. A shared interest is remembered.',
          'Ask one question about them in the first minutes, and follow what lights them up until you find what you share.', COURSE, 'calls'),
    check('discovery', 'Found the problem and its cost',
          'Asked what happens now, what it costs them, and why now.',
          'The cost of the problem is what makes your price feel small.',
          'Ask: "What is this costing you each month?" and "Why fix it now?"', COURSE, 'calls'),
    check('qualify', 'Budget, timeline and decision maker',
          'All three known before you say a price.',
          'A price said before the budget is a guess. A deal without the decision maker stalls.',
          'Ask: "What budget did you have in mind?", "When do you need it?", "Who else decides?"', COURSE, 'calls'),
    check('proof', 'Proof that fits their worry',
          'A result or case like theirs, aimed at their biggest worry.',
          'Proof that answers their worry closes; generic proof does not.',
          'Find their worry first, then tell the one story that answers it.', COURSE, 'calls'),
    check('clear', 'Crystal clear what you deliver',
          'By the end they can say back what they get.',
          'A confused client never says yes.',
          'Recap the deliverables in three lines and ask: "Does that cover it?"', COURSE, 'calls'),
    check('price', 'Said the price',
          'A number or a range, out loud, on the call.',
          'Price hidden until later means a cold "no" by message.',
          'Say the price on the call and stop talking until they answer.', COURSE, 'calls'),
    check('objections', 'Handled objections',
          'Every worry asked for and answered before you hang up.',
          'An objection left open becomes the silent no.',
          'Ask: "What would stop you from going ahead?" and answer each one.', COURSE, 'calls'),
    check('next', 'Booked the next step',
          'In the calendar, on Upwork, with who does what by when.',
          'Calls without a next step drift into silence.',
          'End with a date: "I\'ll send the offer by 3pm, can we decide Thursday?"', COURSE, 'calls'),
)

RECORDINGS = part('recordings', 'Call recordings', [
    check('transcripts', 'Every call recorded',
          'A transcript for every held call, from Fireflies, Fathom, Otter, tl;dv, Zoom or Upwork.',
          'Calls cannot be coached from memory. No transcript, no coaching.',
          'Connect a note taker to your calendar so every call is recorded.', COURSE, 'code'),
])

ON_CALL = part('on_call', 'On the call', list(CALL_ITEMS_FULL))

TALK = part('talk', 'Talk time and length', [
    check('talk_time', 'Who did the talking',
          'The client talks at least half the time.',
          'Winning calls are mostly listening.',
          'Ask a question, then wait. Count to three before you answer.', GONG, 'code'),
    check('length', 'Call length',
          '30 minutes or more.',
          'Short calls skip discovery, and the offer misses.',
          'Book 30 minutes and use the agenda to fill it.', COURSE, 'code'),
])

AFTER = part('after', 'After the call', [
    check('fast', 'Offer within 30 minutes',
          'A decision-ready offer within 30 minutes of the call.',
          'Interest is highest straight after the call and drops by the hour.',
          'Run /sales-call-proposal as soon as you hang up.', 'Course target', 'code'),
])

# ---------------------------------------------------------------- stage 4: closing

OFFER = part('offer', 'Your offer', [
    check('clear', 'Clear on its own',
          'No "what is included?" questions once it lands.',
          'Questions after the offer mean it did not stand on its own, and decisions wait.',
          'Outcome, scope, not included, price and start date, each in its own short part.', 'Your threads', 'code'),
    check('price', 'Price fits the value and their budget',
          'Tied to the result they want and inside the budget they gave you.',
          'A price with no link to the result feels expensive at any number.',
          'Open the offer with the result and its value, then the price.', COURSE, 'claude'),
    check('free_start', 'Offered to move it forward',
          'A free demo or a small piece done free, so they see it working before they pay.',
          'Seeing it work removes the risk and starts the project in your hands.',
          'Offer one small free piece: "Happy to build the first page free so you can see it."', COURSE, 'claude'),
    check('urgency', 'A real reason to decide now',
          'A true deadline: their launch, your start date, a price that holds until a date.',
          'Without a reason to decide, "I\'ll think about it" wins. Never invent a deadline.',
          'Tie the start to their own date: "To be live before your sale on the 20th, we start Monday."', PERSUASION, 'claude'),
    check('scarcity', 'Honest limits on your time',
          'Only when true: how many projects you take, when your next slot opens.',
          'A real limit makes the yes feel like a win. A fake one costs trust.',
          'Say it once if it is true: "I take two projects a month and have one slot left."', PERSUASION, 'claude'),
    check('guarantee', 'Risk taken off the table',
          'A guarantee you approved: on delivery, on revisions, or on the result.',
          'Risk is the main reason a client waits.',
          'Add one guarantee you can keep, in one line.', COURSE, 'claude'),
])

DECISION = part('decision', 'The decision', [
    check('ask', 'Asked for the decision',
          'One clear ask with a date: "Shall I send the contract for Monday?"',
          'An offer with no ask waits for the client to make the next move.',
          'End every offer with one yes-or-no question and a date.', COURSE, 'claude'),
    check('negotiation', 'Held your price',
          'When they push back, you trade scope or terms, not just drop the price.',
          'Dropping the price at the first push teaches them to push again.',
          'Answer "too expensive" with: "We could start with X for Y, and add Z later."', COURSE, 'claude'),
    check('followed', 'Followed up',
          'A message on day 3 and day 7 while they decide.',
          'Most offers are won in the follow-up.',
          'Day 3: one new idea. Day 7: "Should I keep your slot open?"', COURSE, 'code'),
    check('closed', 'Offers that closed',
          'At least one in five offers closes.',
          'The result of everything above.',
          'Fix the weakest check above first.', 'Course target', 'code'),
])

STAGES = {
    'replies': [PROPOSAL, BIO_PART, BIO_VIDEO, HABITS],
    'conversations': [SPEED, SENT, FOLLOW],
    'calls': [RECORDINGS, ON_CALL, TALK, AFTER],
    'closing': [OFFER, DECISION],
}
CALL_ITEMS = tuple(c['key'] for c in CALL_ITEMS_FULL)
THREAD_KEYS = tuple(c['key'] for c in THREAD_ITEMS)


def all_checks():
    """(area, part key, check) for every check, in the order the dashboard shows them."""
    return [(area, p['key'], c) for area in AREAS for p in STAGES[area] for c in p['items']]


def text():
    out = ['The standard Upwork scorecard', '']
    for n, area in enumerate(AREAS, 1):
        out.append(f'Stage {n}: {TITLES[area]}. {SUBTITLES[area]}')
        for p in STAGES[area]:
            out.append(f'  {p["name"]}')
            for c in p['items']:
                out.append(f'    - {c["name"]} [{c["how"]}] Good: {c["good"]} Why: {c["why"]} Fix: {c["fix"]} ({c["source"]})')
        out.append('')
    return '\n'.join(out)


if __name__ == '__main__':
    print(text())
