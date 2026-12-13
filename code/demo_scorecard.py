#!/usr/bin/env python3
"""A filled-in sample scorecard for the demo dashboard (cockpit.py --demo). Never the member's own.

It shows what a finished weekly check-in looks like: every check judged, every part's good and bad
written out, the problem and fix on the stuck stage, and every conversation and call reviewed.
The sample person is a Shopify conversion freelancer; nothing here is a real client.
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import diagnosis  # noqa: E402
import standard  # noqa: E402

# area.part.check -> (status, what was found)
FOUND = {
    'replies.proposal.opener': ('missing', '3 of your last 12 open without filler such as "Hi, I\'m".'),
    'replies.proposal.personal': ('weak', '7 of 12 name their job in the first lines.'),
    'replies.proposal.offer': ('missing', '2 of 12 make an offer with a guarantee.'),
    'replies.proposal.result': ('weak', '11 of 12 give a result with a number. 0 of them in money.'),
    'replies.proposal.proof': ('weak', 'Proof is a generic "worked with 30+ stores". No named store like theirs.'),
    'replies.proposal.order': ('missing', 'About you comes first, the offer last. The client reads 6 lines before learning what they get.'),
    'replies.proposal.tone': ('weak', 'Polite but stiff: "I am writing to express my interest". Two letters use bullet markdown.'),
    'replies.proposal.close': ('weak', 'Ends on a question, then just "Sam". No warm, human close.'),
    'replies.proposal.video': ('missing', '2 of your last 12 proposals had a video.'),
    'replies.proposal.video_opens': ('ok', 'Both videos open on the problem: "If your store gets traffic but not sales..."'),
    'replies.proposal.video_screen': ('ok', 'The +38% skincare store and its numbers are on screen in both.'),
    'replies.proposal.video_energy': ('weak', 'Camera below eye level, no smile until the last 10 seconds.'),
    'replies.bio.title': ('ok', '"Shopify CRO: more sales from the traffic you already have" names the result.'),
    'replies.bio.hook': ('missing', 'Opens with "I am a Shopify expert with 6 years of experience". No "you", no risk reversal.'),
    'replies.bio.social_proof': ('weak', 'Two brands named, but only in the last paragraph.'),
    'replies.bio.results': ('weak', 'Three results with numbers, but only one in money, and second: +$41k a month.'),
    'replies.bio.offer': ('weak', 'Lists 14 services. No simple stages a client can picture.'),
    'replies.bio.fear': ('missing', 'Nothing on "will it break my store?", the fear in 4 of the last 10 job posts.'),
    'replies.bio.cta': ('missing', 'Ends on "Thanks for visiting my profile!". No warm, human close.'),
    'replies.bio.readable': ('weak', 'Reading grade 10 (your bio).'),
    'replies.bio.photo': ('ok', 'Clear, smiling, good light.'),
    'replies.bio.rate': ('ok', '$25 an hour with 3 reviews: fits the proof.'),
    'replies.bio.skills': ('weak', '11 of 20 skill slots filled.'),
    'replies.bio.portfolio': ('weak', '2 pieces. Neither shows a Shopify store.'),
    'replies.bio.seen': ('ok', '31 of 48 opened. Quieter jobs: 19 of 22.'),
    'replies.bio_video.exists': ('ok', 'Your profile has a video.'),
    'replies.bio_video.hook': ('missing', 'First 18 seconds: name, city, years of experience. The client comes up at 0:41.'),
    'replies.bio_video.proof': ('ok', 'Shows the +38% store with its before and after.'),
    'replies.bio_video.offer': ('weak', 'Says "I do audits, speed, apps and design". No stages.'),
    'replies.bio_video.cta': ('missing', 'Ends on "Thanks for watching!". No warm, human close.'),
    'replies.bio_video.length': ('missing', 'Your bio video runs 174 seconds.'),
    'replies.bio_video.camera': ('weak', 'Good sound. Window behind you, face in shadow.'),
    'replies.habits.goal': ('ok', '52 sent against a goal of 50, last 20 working days.'),
    'replies.habits.missed': ('ok', '0 of 20 working days had none.'),
    'replies.habits.fast': ('weak', '21 of 48 within 10 minutes; 4 of your 5 replies came from those.'),
    'replies.habits.crowd': ('ok', '9 of 48 went to jobs with 15+ proposals: 0 replies. Quieter jobs: 5 of 39.'),
    'replies.habits.mix': ('ok', '81% came from one search: Shopify CRO.'),
    'replies.habits.budget': ('ok', '40 of 48 bids inside their budget: 5 replies.'),
    'replies.habits.clients': ('ok', '37 of 48 to verified clients who have spent: 5 replies.'),
    'conversations.speed.median': ('ok', 'Typically 4 minutes.'),
    'conversations.sent.answered': ('ok', '5 of 5 conversations.'),
    'conversations.sent.qualify': ('weak', '3 of 5 conversations. On one: "Sounds great, let me know!"'),
    'conversations.sent.asks_call': ('ok', '4 of 5 conversations.'),
    'conversations.sent.warm': ('ok', '5 of 5 conversations.'),
    'conversations.sent.confident': ('weak', '3 of 5 conversations. On one: "I can also lower my rate if needed"'),
    'conversations.sent.free_work': ('ok', '4 of 5 conversations.'),
    'conversations.sent.grade': ('ok', 'Reading grade 6 (across 19 messages).'),
    'conversations.sent.wrote_back': ('ok', '4 of 5 clients wrote back or booked a call after your reply.'),
    'conversations.follow_ups.on_time': ('weak', '3 of 5 follow-ups went out on their day.'),
    'conversations.follow_ups.held': ('ok', '3 of 3 booked calls happened.'),
    'calls.recordings.transcripts': ('ok', '3 of 3 held calls have a transcript.'),
    'calls.on_call.agenda': ('missing', '0 of 3 calls. On one: "So, tell me about the project"'),
    'calls.on_call.rapport': ('ok', '3 of 3 calls.'),
    'calls.on_call.discovery': ('weak', '2 of 3 calls.'),
    'calls.on_call.qualify': ('missing', '1 of 3 calls. On one: "I\'ll send a quote after this"'),
    'calls.on_call.proof': ('ok', '3 of 3 calls.'),
    'calls.on_call.clear': ('ok', '3 of 3 calls.'),
    'calls.on_call.price': ('missing', '0 of 3 calls. On one: "Let me put numbers together"'),
    'calls.on_call.objections': ('weak', '2 of 3 calls.'),
    'calls.on_call.next': ('weak', '2 of 3 calls.'),
    'calls.talk.talk_time': ('weak', 'You talked 58% of the time, across 3 calls.'),
    'calls.talk.length': ('ok', 'Your calls run 34 minutes on average.'),
    'calls.after.fast': ('weak', '2 of 3 calls got their offer within 30 minutes.'),
    'closing.offer.clear': ('ok', '0 of 2 offers got questions back about what it includes or costs.'),
    'closing.offer.price': ('weak', '$2,400 fixed. Inside their budget, but the offer never ties it to the $9k a month the leak costs them.'),
    'closing.offer.free_start': ('missing', 'Neither offer offers a free first piece or demo.'),
    'closing.offer.urgency': ('missing', 'No date to decide by, though one client said their sale starts on the 20th.'),
    'closing.offer.scarcity': ('unknown', 'Not used. Only use it if it is true: you have not said how many projects you take.'),
    'closing.offer.guarantee': ('ok', 'Revisions until the checkout passes testing, in one line.'),
    'closing.decision.ask': ('weak', 'One offer ends "Let me know what you think". The other asks for Monday.'),
    'closing.decision.negotiation': ('missing', 'Dropped from $2,400 to $1,900 within an hour of "a bit over budget".'),
    'closing.decision.followed': ('weak', '1 of 2 open offers got a follow-up.'),
    'closing.decision.closed': ('unknown', 'No offers decided yet.'),
}

REASONS = {
    'replies.proposal': (['A result with a number in 11 of 12 letters.', 'Both videos open on the client\'s problem.'],
                         ['9 of 12 open with "Hi, I\'m" or "I am writing", the only lines a client sees in the list.',
                          'Only 2 of 12 make an offer with a guarantee.', 'About you comes first and the offer last.',
                          'No result is in money: "+38% conversion", never the sales it made.',
                          'Only 2 of 12 carry a video.', 'Proof is generic: no store named that is like theirs.',
                          'Ends on a question and your name, with no warm close.']),
    'replies.bio': (['The title names the result.', 'Three results with numbers.', 'Clear, friendly photo.'],
                    ['Opens on you, not the client: "I am a Shopify expert...".', 'No answer to "will it break my store?".',
                     'Only one result is in money, and it is second. Lead with +$41k a month.',
                     'Ends on "Thanks for visiting", not a warm close.', 'Lists 14 services instead of 3 simple stages.', 'Grade 10: long sentences.',
                     '9 empty skill slots. 2 portfolio pieces, neither a Shopify store.']),
    'replies.bio_video': (['Shows the +38% store with its before and after.', 'Clear sound.'],
                          ['The first 18 seconds are about you. The client appears at 0:41.', '174 seconds: twice the length.',
                           'Ends on "Thanks for watching", not a warm close.', 'Window behind you, face in shadow.']),
    'replies.habits': (['52 sent against a goal of 50, no missed days.', '81% to one kind of job.', 'Inside budget on 40 of 48.'],
                       ['Only 21 of 48 within 10 minutes, yet 4 of 5 replies came from those.']),
    'conversations.speed': (['Typically answers in 4 minutes.'], []),
    'conversations.sent': (['Answers every question first.', 'Asks for a call in 4 of 5.', 'Grade 6: easy to read.'],
                           ['Offered a lower rate unasked in 2 conversations.', 'No question about their goal in 2 of 5.']),
    'conversations.follow_ups': (['Every booked call happened.'], ['2 of 5 follow-ups went out late.']),
    'calls.recordings': (['Every call has a Fireflies transcript.'], []),
    'calls.on_call': (['A real connection on every call: dogs, football, a trip to Lisbon.', 'Proof aimed at their worry on every call.'],
                      ['No agenda on any call.', 'Price never said on the call: 0 of 3.', 'Budget asked on only 1 of 3.']),
    'calls.talk': (['Calls run 34 minutes.'], ['You talked 58% of the time.']),
    'calls.after': (['2 of 3 offers went out within 30 minutes.'], ['One offer went out the next day.']),
    'closing.offer': (['Both offers are clear on their own.', 'A delivery guarantee in one line.'],
                      ['No free first piece offered.', 'No reason to decide now, though the client named their sale date.',
                       'Price not tied to the $9k a month the leak costs them.']),
    'closing.decision': ([], ['Dropped the price by $500 at the first push.', 'One offer ends with "Let me know what you think".',
                              'One open offer got no follow-up.']),
}

MOVERS = [{'title': 'Your proposals open on you, not on their job',
           'why': 'Only 3 of your last 12 open without filler, and only 2 of 12 make an offer with a guarantee.',
           'do': 'Rebuild the template in the course order: their problem in line one, the offer and guarantee in line two, then the video, then proof.',
           'evidence': [{'path': 'replies.proposal.opener', 'name': 'First two lines are about them', 'source': 'Course method'},
                        {'path': 'replies.proposal.offer', 'name': 'Offer and guarantee', 'source': 'Course method'}],
           'test': {'stage': 'proposal', 'a': 'Hi, I\'m Sam... letter, offer last', 'b': 'Problem first, offer and guarantee, video, proof, warm close'}},
          {'title': 'Almost no proposal carries a video',
           'why': 'Only 2 of your last 12 proposals had a video.',
           'do': 'Record one 2-minute video per service and attach it to every proposal. Customise the letter, not the video.',
           'habit': True, 'evidence': [{'path': 'replies.proposal.video', 'name': 'A video with every proposal', 'source': 'Course method'}]}]

CALL_MOVERS = [{'title': 'You never say the price on the call',
                'why': '0 of 3 calls had the price said out loud, and the budget was asked on 1 of 3.',
                'do': 'Ask the budget in the first 10 minutes, then say the price before you hang up and wait for the answer.',
                'evidence': [{'path': 'calls.on_call.price', 'name': 'Said the price', 'source': 'Course method'},
                             {'path': 'calls.on_call.qualify', 'name': 'Budget, timeline and decision maker', 'source': 'Course method'}]}]


# The sample's own words, shown beside each part the way a member's own would be.
MATERIAL = {
    'proposal': {'label': 'Your latest proposal: Shopify checkout drop-off audit', 'date': '2026-12-10', 'body': (
        "Hi, I'm Sam, a Shopify expert with 6 years of experience helping stores grow.\n\n"
        "I am writing to express my interest in your project. I have worked with 30+ stores and I am confident I can help.\n\n"
        "On one store I raised conversion by 38% in six weeks.\n\n"
        "My services include audits, speed, apps and design.\n\n"
        "Is the checkout the main place customers drop off?\n\nSam")},
    'bio': {'label': 'Your bio', 'body': (
        "Shopify CRO: more sales from the traffic you already have\n\n"
        "I am a Shopify expert with 6 years of experience. I offer audits, page speed, app setup, theme edits, A/B tests, "
        "analytics, email flows, product pages, collections, checkout, upsells, reviews, migrations and design.\n\n"
        "- Raised conversion 38% for a skincare store\n- Added $41k a month for a coffee brand\n- Cut load time by 2.1 seconds\n\n"
        "Clients include Northfield Coffee and Lumen Skin.\n\nThanks for visiting my profile!")},
    'bio_video': {'label': 'Your bio video, word for word', 'body': (
        "00:00 Hi, my name is Sam and I'm a Shopify developer based in Leeds.\n"
        "00:09 I've been working with Shopify for about six years now.\n"
        "00:18 I started out building themes and then moved into conversion work.\n"
        "00:41 If your store gets traffic but not sales, that is exactly what I fix.\n"
        "01:05 Here is a skincare store where conversion went up 38% after we rebuilt the product page.\n"
        "01:52 I do audits, speed, apps and design.\n"
        "02:48 Thanks for watching!")},
}

# The sample's own funnel, so the boxes agree with the sample's notes.
FUNNEL = {'label': 'Proposals sent in the 4 weeks before this one', 'stages': [
    {'key': 'proposals', 'label': 'Proposals', 'in': 48, 'out': 5, 'out_label': 'got a reply', 'tone': 'bad'},
    {'key': 'messaging', 'label': 'Messaging', 'in': 5, 'out': 3, 'out_label': 'led to a call', 'tone': 'good'},
    {'key': 'calls', 'label': 'Calls', 'in': 3, 'out': 2, 'out_label': 'got an offer', 'tone': 'close'},
    {'key': 'offers', 'label': 'Offers', 'in': 2, 'out': 0, 'out_label': 'closed', 'tone': 'none'}]}


def sample_checks(keys, misses):
    return {k: {'status': 'missing' if k in misses else 'ok', 'quote': ''} for k in keys}


def reviews():
    convo = [('Shopify checkout drop-off audit', '2026-12-10', ['Answered the shipping question in line one.', 'Offered two call times.'],
              ['Offered a lower rate before they asked.'], 'Leave the rate out until they raise it.', {'confident'}),
             ('Speed up a slow theme', '2026-12-08', ['Warm, used their name.', 'Asked about their goal.'], [], 'Keep this exact rhythm.', set()),
             ('Product page redesign', '2026-12-05', ['Answered both questions.'], ['No question about their goal.', 'Never asked for a call.'],
              'End with: "Free for 15 minutes Tuesday 2pm or Wednesday 10am?"', {'qualify', 'asks_call'})]
    calls = [('Shopify checkout drop-off audit', '2026-12-09', ['Bonded over dogs: you both have labradors.', 'Told the story of the +38% store, aimed at their worry.'],
              ['No agenda: "So, tell me about the project".', 'Never asked the budget.', 'Said "I\'ll send numbers" instead of the price.'],
              'Ask the budget by minute 10 and say $2,400 on the call.', {'agenda', 'qualify', 'price'}),
             ('Speed up a slow theme', '2026-12-04', ['Asked what the slow site costs them each month.', 'Booked the next call before hanging up.'],
              ['You talked 61% of the time.', 'No agenda.', 'Price left for the offer.'], 'Open with a two-line agenda.', {'agenda', 'price'})]
    return {'conversation': [{'job_id': f'demo-c{i}', 'title': t, 'date': d, 'right': r, 'wrong': w, 'better': b, 'messages': 6 + i,
                              'checks': sample_checks(standard.THREAD_KEYS, m)} for i, (t, d, r, w, b, m) in enumerate(convo)],
            'call': [{'job_id': f'demo-k{i}', 'title': t, 'date': d, 'right': r, 'wrong': w, 'better': b,
                      'checks': sample_checks(standard.CALL_ITEMS, m)} for i, (t, d, r, w, b, m) in enumerate(calls)]}


def build():
    areas = {}
    for area in standard.AREAS:
        parts = []
        for p in standard.STAGES[area]:
            items = []
            for c in p['items']:
                status, note = FOUND[f"{area}.{p['key']}.{c['key']}"]
                items.append(dict(key=c['key'], name=c['name'], status=status, note=note, standard=c['good'], why=c['why'],
                                  fix=c['fix'], source=c['source'], how=c['how']))
            good, bad = REASONS[f"{area}.{p['key']}"]
            parts.append({'key': p['key'], 'name': p['name'], 'rating': diagnosis.rating(items), 'good': good, 'bad': bad, 'items': items})
        areas[area] = {'title': standard.TITLES[area], 'coach': [], 'parts': parts,
                       'movers': MOVERS if area == 'replies' else CALL_MOVERS if area == 'calls' else []}
    areas['calls']['coach'] = ['Across all 3 calls you explain the project well but never take control of it: no agenda, and the price is left for later.']
    return {'week': 'Example week', 'stuck': 'replies', 'saved_at': None, 'sample': True,
            'reason': 'In the 4 weeks before this one, 5 of 48 proposals got a reply. The aim is at least 15%.',
            'areas': areas, 'reviews': reviews(), 'funnel': FUNNEL, 'material': MATERIAL}


def write(folder):
    path = pathlib.Path(folder) / 'diagnosis.json'
    path.write_text(json.dumps(build(), indent=1) + '\n', encoding='utf-8')
    return path


if __name__ == '__main__':
    print(json.dumps(build(), indent=1))
