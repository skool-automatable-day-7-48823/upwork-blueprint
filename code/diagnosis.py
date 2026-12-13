#!/usr/bin/env python3
"""The standard scorecard, filled in from the member's own data: every stage, every part, every check.

Every member gets the same four stages, the same parts and the same checks (standard.py), and every
check is shown, good or bad. Nothing is hidden: a check with no data says so and what to supply.

Where each answer comes from, so nothing is a guess:
    code     counted from the pipeline, the sent letters, the threads, the transcripts and the profile
    threads  each conversation reviewed once from its full thread (reviews.py), counted across threads
    calls    each call graded once from its transcript (reviews.py), counted across calls
    claude   judged from the member's own material against the printed standard, every week
A part's rating comes from its items, never typed in: anything missing is holding them back.

Each stage opens on its movers: the problem, why it is a problem and how to fix it, 1 to 3 of them,
each audited against the member's own data. Each part lists every reason it is good and every
reason it is bad. One mover of the stuck stage carries the split test, and saving starts it.

    python3 code/diagnosis.py facts            every check, measured ones filled in, calls and threads still to grade
    python3 code/diagnosis.py media            download the profile photo and portfolio images to look at
    python3 code/diagnosis.py save --file -    validate everything judged, the reviews and the movers
    python3 code/diagnosis.py show             what was saved this week
"""
import argparse
import datetime
import json
import os
import pathlib
import re
import sys
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import analytics  # noqa: E402
import application_check as letters  # noqa: E402
import leak  # noqa: E402
import pipeline  # noqa: E402
import reviews  # noqa: E402
import sources  # noqa: E402
import split_test  # noqa: E402
import standard  # noqa: E402
from reviews import (held_calls, parse, save_grades, saved_grades, saved_reviews, save_reviews,  # noqa: E402,F401
                     threads, window_start, WINDOW_DAYS)

STATUSES = standard.STATUSES
AREAS = standard.AREAS
TITLES = standard.TITLES
CALL_ITEMS = standard.CALL_ITEMS
THREAD_KEYS = standard.THREAD_KEYS
LETTERS_READ = 12
NO_DATA = f'No data for this yet in the last {WINDOW_DAYS} days.'
MEASURED = ('code', 'calls', 'threads')
LIST_MAX = 12
AREA_OF = {'weekly_volume': 'replies', 'job_fit': 'replies', 'speed_10min': 'replies', 'reply_rate': 'replies',
           'first_reply': 'conversations', 'follow_ups_on_time': 'conversations', 'reply_to_call': 'conversations',
           'invite_to_call': 'conversations', 'booked_to_held': 'conversations', 'held_to_proposal': 'calls',
           'proposal_on_time': 'calls', 'proposal_to_won': 'closing', 'offer_to_contract': 'closing'}


def item(key, status, note):
    return {'key': key, 'status': status, 'note': note}


def share_status(k, n, good=0.8, fair=0.5):
    return 'unknown' if not n else 'ok' if k / n >= good else 'weak' if k / n >= fair else 'missing'


def counted(key, k, n, note, good=0.8, fair=0.5, empty='None yet.'):
    return item(key, share_status(k, n, good, fair), note) if n else item(key, 'unknown', empty)


# ---------------------------------------------------------------- reading level

def syllables(word):
    word = word.lower()
    groups = re.findall(r'[aeiouy]+', word)
    count = len(groups) - (1 if word.endswith('e') and len(groups) > 1 else 0)
    return max(1, count)


def reading_grade(text):
    """Flesch-Kincaid grade level: the school year a reader needs."""
    words = re.findall(r"[A-Za-z']+", text)
    sentences = max(1, len(re.findall(r'[.!?]+(?:\s|$)', text)))
    if not words:
        return None
    return 0.39 * len(words) / sentences + 11.8 * sum(map(syllables, words)) / len(words) - 15.59


def grade_item(key, text, label, missing):
    grade = reading_grade(text) if text else None
    if grade is None:
        return item(key, 'unknown', missing)
    grade = max(1, grade)
    return item(key, 'ok' if grade <= 7 else 'weak' if grade <= 9 else 'missing', f'Reading grade {grade:.0f} ({label}).')


# ---------------------------------------------------------------- stage 1: proposals

def profile():
    """The member's saved profile, normalized, or None when /profile has not saved it."""
    import profile_checks
    data = pipeline.data_dir()
    try:
        raw = json.loads((data / 'profile.json').read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return None
    try:
        highlights = json.loads((data / 'highlights.json').read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        highlights = None
    return profile_checks.normalize(raw, highlights)


def bio_video_path():
    return pipeline.data_dir() / 'profile-video.md'


def bio_video_seconds():
    try:
        found = re.search(r'^Duration:\s*([\d.]+)', bio_video_path().read_text(encoding='utf-8'), re.M)
    except OSError:
        return None
    return float(found.group(1)) if found else None


def measured_habits(jobs, now, f):
    s, o = f['sent'], f['opened']
    finished = o['finished']
    out = {'goal': item('goal', 'ok' if s['sent'] >= 0.9 * s['goal'] else 'missing',
                        f"{s['sent']} sent against a goal of {s['goal']}, last {s['working_days']} working days."),
           'missed': item('missed', 'ok' if not s['days_with_none'] else 'missing',
                          f"{s['days_with_none']} of {s['working_days']} working days had none.")}
    fast = next((r for r in f['speed'] if r['band'] == '<10m'), {'sent': 0, 'replied': 0})
    known = sum(r['sent'] for r in f['speed'] if r['band'] != 'unknown')
    out['fast'] = (item('fast', 'ok' if fast['sent'] >= 0.8 * known else 'missing',
                        f"{fast['sent']} of {known} within 10 minutes; {fast['replied']} of your {o['replied']} replies came from those.")
                   if known else item('fast', 'unknown', 'No posting times saved yet.'))
    crowd = {r['band']: r for r in f['crowd']}
    busy = [crowd[b] for b in ('15-50', '50+') if b in crowd]
    calm = [crowd[b] for b in ('<5', '5-15') if b in crowd]
    busy_n, busy_r = sum(r['sent'] for r in busy), sum(r['replied'] for r in busy)
    calm_n, calm_r = sum(r['sent'] for r in calm), sum(r['replied'] for r in calm)
    if busy_n + calm_n:
        bad = busy_n >= 10 and busy_n >= 0.25 * finished and (busy_r / busy_n if busy_n else 0) < (calm_r / calm_n if calm_n else 0) / 2
        out['crowd'] = item('crowd', 'missing' if bad else 'ok',
                            f"{busy_n} of {finished} went to jobs with 15+ proposals: {busy_r} replies. Quieter jobs: {calm_r} of {calm_n}." if busy_n
                            else f"None of {finished} went to jobs with 15+ proposals.")
    else:
        out['crowd'] = item('crowd', 'unknown', 'How crowded each job was is not saved yet.')
    top = f['mix']['tracks'][0] if f['mix']['tracks'] else None
    out['mix'] = (item('mix', 'ok' if f['mix']['top_share'] >= 70 else 'weak', f"{f['mix']['top_share']}% came from one search: {top['track']}.")
                  if top else item('mix', 'unknown', 'No searches saved yet.'))
    out.update(measured_clients(jobs, now))
    return out


def measured_seen(f):
    o = f['opened']
    finished = o['finished']
    if not (finished and o['open_unknown'] < 0.5 * (finished - o['replied'])):
        return item('seen', 'unknown', 'Whether clients opened your proposals is not saved yet.')
    crowd = {r['band']: r for r in f['crowd']}
    calm = [crowd[b] for b in ('<5', '5-15') if b in crowd]
    calm_n, calm_seen = sum(r['sent'] for r in calm), sum(r.get('opened', 0) for r in calm)
    seen = finished - o['never_opened'] - o['open_unknown']
    good = (calm_n and calm_seen >= 0.7 * calm_n) or seen >= 0.5 * (finished - o['open_unknown'])
    note = f"{seen} of {finished} opened." + (f" Quieter jobs: {calm_seen} of {calm_n}." if calm_n and calm_n < finished else '')
    return item('seen', 'ok' if good else 'missing', note)


def measured_bio_video(found):
    if found is None:
        gap = 'Your profile is not saved yet. /profile saves it.'
        return {'exists': item('exists', 'unknown', gap), 'length': item('length', 'unknown', gap)}
    if not found.get('video'):
        return {'exists': item('exists', 'missing', 'No video on your profile.'),
                'length': item('length', 'missing', 'No bio video to measure.')}
    seconds = bio_video_seconds()
    length = (item('length', 'unknown', 'Not transcribed yet: python3 code/loom.py bio <video link>.') if seconds is None
              else item('length', 'ok' if 45 <= seconds <= 100 else 'weak' if seconds <= 150 else 'missing',
                        f'Your bio video runs {round(seconds)} seconds.'))
    return {'exists': item('exists', 'ok', 'Your profile has a video.'), 'length': length}


def measured_replies(jobs, now):
    f = leak.facts(jobs, now=now)
    found = profile()
    out = {'proposal': measured_letters(jobs), 'habits': measured_habits(jobs, now, f),
           'bio': {'seen': measured_seen(f), 'readable': grade_item('readable', (found or {}).get('overview'), 'your bio', 'No bio saved yet. /profile saves it.')},
           'bio_video': measured_bio_video(found)}
    sent = sent_letters(jobs)
    if sent:
        with_video = sum(bool(letters.has_video(text)) for _, text in sent)
        out['proposal']['video'] = item('video', share_status(with_video, len(sent)), f"{with_video} of your last {len(sent)} proposals had a video.")
    return out


def measured_clients(jobs, now):
    rows = leak.finished_group(jobs, now)
    facts_of = lambda job: job.get('application_facts') or {}
    out = {}
    known = [(job, ok) for job, ok in rows if facts_of(job).get('bid_band') in ('below', 'within', 'above')]
    if len(known) >= 10:
        inside = [(job, ok) for job, ok in known if facts_of(job)['bid_band'] == 'within']
        over = [(job, ok) for job, ok in known if facts_of(job)['bid_band'] == 'above']
        note = f"{len(inside)} of {len(known)} bids inside their budget: {sum(ok for _, ok in inside)} replies."
        if over:
            note += f" Over budget: {sum(ok for _, ok in over)} of {len(over)}."
        out['budget'] = item('budget', 'ok' if len(inside) >= 0.7 * len(known) else 'weak', note)
    else:
        out['budget'] = item('budget', 'unknown', 'Your bids and their budgets are not saved yet.')
    hires = lambda job: facts_of(job).get('payment_verified') is True and facts_of(job).get('client_spent_band') not in ('0', 'unknown', None)
    known = [(job, ok) for job, ok in rows if facts_of(job).get('payment_verified') in (True, False)]
    if len(known) >= 10:
        good = [(job, ok) for job, ok in known if hires(job)]
        rest = [(job, ok) for job, ok in known if not hires(job)]
        note = f"{len(good)} of {len(known)} to verified clients who have spent: {sum(ok for _, ok in good)} replies."
        if rest:
            note += f" The others: {sum(ok for _, ok in rest)} of {len(rest)}."
        out['clients'] = item('clients', 'ok' if len(good) >= 0.7 * len(known) else 'weak', note)
    else:
        out['clients'] = item('clients', 'unknown', 'Client payment and spend are not saved yet.')
    return out


def sent_letters(jobs):
    rows = []
    for job in jobs:
        path = pipeline.jobs_dir() / str(job['id']) / 'application.sent.md'
        if path.is_file() and job.get('applied_at'):
            rows.append((job, path.read_text(encoding='utf-8')))
    rows.sort(key=lambda row: str(row[0].get('applied_at')), reverse=True)
    return rows[:LETTERS_READ]


RESULT = re.compile(r'\d+(?:\.\d+)?\s?%|\$\s?\d|\b\d+x\b|\bfrom \d+ to \d+\b', re.I)
# A result in money: a currency amount, or a number next to sales, revenue, profit or money saved.
MONEY = re.compile(r'[$£€]\s?\d|\b\d[\d,.]*\s?k?\s?(?:usd|eur|gbp|dollars?)\b'
                   r'|\b\d[\d,.]*\s?[%kx]?\s+(?:more\s+|in\s+|extra\s+)?(?:sales|revenue|profit|in savings)\b'
                   r'|\b(?:sales|revenue|profit|savings)\b[^.\n]{0,25}?\d', re.I)


def result_item(found, money, n):
    """A result with a number, mostly money: numbers with none in money is weak (Jono, 13 December 2026)."""
    status = share_status(found, n)
    if status == 'ok' and money < found / 2:
        status = 'weak'
    return item('result', status, f"{found} of {n} give a result with a number. {money} of them in money.")


def measured_letters(jobs):
    sent = sent_letters(jobs)
    if not sent:
        return {}
    n = len(sent)
    def count(test):
        return sum(1 for job, text in sent if test(job, letters.letter_body(letters.split_letter(text)[0])))
    def card(body):
        return ' '.join(re.findall(r"\b[\w'$%+-]+\b", body)[:letters.CARD_WORDS]).lower()
    trade = set(re.findall(r"[\w']+", analytics.sections().get('What you do', '').lower()))
    filler = count(lambda job, body: any(re.search(p, card(body)) for p in letters.FILLER_OPENERS))
    own = count(lambda job, body: any(w in card(body) for w in re.findall(r"[\w']+", str(job.get('title', '')).lower())
                                      if len(w) > 3 and w not in trade))
    result = count(lambda job, body: bool(RESULT.search(body)))
    money = count(lambda job, body: bool(RESULT.search(body) and MONEY.search(body)))
    offer = count(lambda job, body: bool(letters.OFFER.search(body) or any(r in body.lower() for r in letters.RISK)))
    return {
        'opener': item('opener', share_status(n - filler, n), f"{n - filler} of your last {n} open without filler such as \"Hi, I'm\"."),
        'personal': item('personal', share_status(own, n), f"{own} of {n} name their job in the first lines."),
        'result': result_item(result, money, n),
        'offer': item('offer', share_status(offer, n), f"{offer} of {n} make an offer with a guarantee."),
    }


# ---------------------------------------------------------------- stage 2: messages

def booked(job):
    return bool(job.get('call_booked_at') or job.get('call_held_at') or job.get('status') in ('call', 'offer', 'won'))


def plain_minutes(minutes):
    return f'{minutes:g} minutes' if minutes < 90 else f'about {round(minutes / 60):g} hours'


def measured_thread_checks(jobs, now):
    reviewed, todo = saved_reviews(jobs, now)
    out = {}
    for key in THREAD_KEYS:
        ok, n, miss = reviews.tally(reviewed, key)
        if n:
            out[key] = item(key, share_status(ok, n), f'{ok} of {n} conversations.' + (f' On one: "{miss}"' if miss and ok < n else ''))
        else:
            out[key] = item(key, 'unknown', f"{len(todo)} conversations still to review." if todo else 'No conversations in the last 28 days.')
    return out


def measured_messaging(jobs, snapshot, now):
    kpis = snapshot.get('kpis', {})
    out = {'speed': {}, 'sent': measured_thread_checks(jobs, now), 'follow_ups': {}}
    minutes = (kpis.get('first_reply') or {}).get('value')
    out['speed']['median'] = item('median', 'unknown' if not analytics.number(minutes) else 'ok' if minutes <= 5 else 'weak' if minutes <= 15 else 'missing',
                                  f"Typically {plain_minutes(minutes)}." if analytics.number(minutes) else 'No answer times saved yet.')
    mine, answered, live = [], 0, 0
    for job, messages in reviews.live_threads(jobs, now):
        own = [m for m in messages if m.get('from') == 'me']
        live += 1
        mine += [m.get('text', '') for m in own]
        first = parse(own[0]['at'])
        # A client who wrote back, or booked the call, answered well; one who went quiet did not.
        if any(m.get('from') == 'client' and parse(m['at']) > first for m in messages) or booked(job):
            answered += 1
    # Graded as one text, so a two-word "Sounds good" cannot drag the grade below zero.
    said = [t.strip() for t in mine if t.strip()]
    text = ' '.join(t if t[-1] in '.!?' else t + '.' for t in said)
    out['sent']['grade'] = grade_item('grade', text, f'across {len(said)} messages', 'No messages of yours saved yet.')
    out['sent']['wrote_back'] = counted('wrote_back', answered, live, f"{answered} of {live} clients wrote back or booked a call after your reply.",
                                        0.6, 0.3, 'No conversations saved yet.')
    row = kpis.get('follow_ups_on_time') or {}
    out['follow_ups']['on_time'] = counted('on_time', row.get('k'), row.get('n'), f"{row.get('k')} of {row.get('n')} follow-ups went out on their day.",
                                           0.9, 0.5, 'None were due yet.')
    row = kpis.get('booked_to_held') or {}
    out['follow_ups']['held'] = counted('held', row.get('k'), row.get('n'), f"{row.get('k')} of {row.get('n')} booked calls happened.",
                                        0.9, 0.7, 'No booked calls came due yet.')
    return out


# ---------------------------------------------------------------- stage 3: sales calls

STAMP = re.compile(r'^\s*([^:\[]{1,80}?):\s*\[(\d{1,2}):(\d{2})(?::(\d{2}))?\]')
WORDS_PER_SECOND = 2.0   # 120 words a minute, a slow talker: a turn never runs longer than its words need
PAUSE_S = 5


def talk_time(text):
    """Seconds each side spoke, from the transcript's timestamps. A turn runs to the next one, but
    never longer than its words take to say, so a silence, a screen share or the last "thanks" before
    the call ends is not counted as talking."""
    member = re.search(r'^Member:\s*(.+)$', text, re.M)
    duration = re.search(r'^Duration:\s*(\d+(?:\.\d+)?)', text, re.M)
    turns = []
    for line in text.splitlines():
        m = STAMP.match(line)
        if m:
            parts = [int(x) for x in m.groups()[1:] if x is not None]
            seconds = parts[0] * 3600 + parts[1] * 60 + parts[2] if len(parts) == 3 else parts[0] * 60 + parts[1]
            turns.append((m.group(1).strip(), seconds, len(line[m.end():].split())))
    if not member or len(turns) < 2:
        return None
    end = float(duration.group(1)) if duration else turns[-1][1] + turns[-1][2] / WORDS_PER_SECOND + PAUSE_S
    spoke = {'member': 0.0, 'client': 0.0}
    for (name, start, words), nxt in zip(turns, turns[1:] + [(None, end, 0)]):
        side = 'member' if name.casefold() == member.group(1).strip().casefold() else 'client'
        spoke[side] += max(0, min(nxt[1], end, start + words / WORDS_PER_SECOND + PAUSE_S) - start)
    total = spoke['member'] + spoke['client']
    return {'member_share': spoke['member'] / total if total else None, 'length_s': end}


def call_gap(jobs, now):
    """Why the calls cannot be read yet, in one line, or None when every held call has a transcript."""
    held = reviews.held_in_window(jobs, now)
    bare = [job for job in held if not (pipeline.jobs_dir() / str(job['id']) / 'call.md').is_file()]
    if not held:
        return f'No calls held in the last {WINDOW_DAYS} days.'
    if len(bare) == len(held):
        return f"No transcript saved for your {len(held)} call{'s' if len(held) != 1 else ''} yet. Fireflies, Fathom or Otter saves them."
    return None


def measured_calls(jobs, snapshot, now):
    out = {'recordings': {}, 'on_call': {}, 'talk': {}, 'after': {}}
    held = reviews.held_in_window(jobs, now)
    with_text = sum((pipeline.jobs_dir() / str(job['id']) / 'call.md').is_file() for job in held)
    out['recordings']['transcripts'] = counted('transcripts', with_text, len(held), f'{with_text} of {len(held)} held calls have a transcript.',
                                               1.0, 0.5, f'No calls held in the last {WINDOW_DAYS} days.')
    graded, todo = saved_grades(jobs, now)
    gap = call_gap(jobs, now) or (f"{len(todo)} call{'s' if len(todo) != 1 else ''} still to grade." if todo and not graded else None)
    for key in CALL_ITEMS:
        ok, n, miss = reviews.tally(graded, key)
        out['on_call'][key] = (item(key, share_status(ok, n), f"{ok} of {n} calls." + (f' On one: "{miss}"' if miss and ok < n else ''))
                               if n else item(key, 'unknown', gap or 'Did not apply to any graded call.'))
    stats = [s for s in (talk_time(path.read_text(encoding='utf-8')) for _, path in held_calls(jobs, now)) if s and s['member_share'] is not None]
    if stats:
        share = round(100 * sum(s['member_share'] for s in stats) / len(stats))
        minutes = round(sum(s['length_s'] for s in stats) / len(stats) / 60)
        out['talk']['talk_time'] = item('talk_time', 'ok' if share <= 50 else 'weak' if share <= 60 else 'missing',
                                        f"You talked {share}% of the time, across {len(stats)} calls.")
        out['talk']['length'] = item('length', 'ok' if minutes >= 30 else 'weak' if minutes >= 20 else 'missing',
                                     f"Your calls run {minutes} minutes on average.")
    else:
        gap = call_gap(jobs, now) or 'No timestamped transcript to measure yet.'
        out['talk'] = {key: item(key, 'unknown', gap) for key in ('talk_time', 'length')}
    row = (snapshot.get('kpis') or {}).get('proposal_on_time') or {}
    out['after']['fast'] = counted('fast', row.get('k'), row.get('n'), f"{row.get('k')} of {row.get('n')} calls got their offer within 30 minutes.",
                                   0.9, 0.5, 'No calls needed an offer yet.')
    return out


# ---------------------------------------------------------------- stage 4: closing

def measured_offers(jobs, snapshot, now):
    five = {s['key']: s['count'] for s in (snapshot.get('funnel_five') or {}).get('steps', [])}
    offer, deal = five.get('offer', 0), five.get('deal', 0)
    closed = item('closed', 'unknown' if not offer else 'ok' if deal / offer >= 0.2 else 'missing',
                  f"{deal} of {offer} offers closed." if offer else 'No offers decided yet.')
    unclear, followed, with_thread, open_ones = 0, 0, 0, 0
    for job, messages in threads(jobs):
        sent = parse(job.get('proposal_sent_at'))
        if not sent or sent < window_start(now):
            continue
        after = [m for m in messages if parse(m['at']) > sent]
        with_thread += 1
        unclear += any(m.get('from') == 'client' and '?' in m.get('text', '') for m in after)
        if not job.get('won_at') and now - sent > datetime.timedelta(days=3):
            open_ones += 1
            followed += any(m.get('from') == 'me' and parse(m['at']) > sent + datetime.timedelta(days=1) for m in after)
    clear = counted('clear', with_thread - unclear, with_thread,
                    f"{unclear} of {with_thread} offers got questions back about what it includes or costs.", empty='No offers sent yet.')
    follow = counted('followed', followed, open_ones, f"{followed} of {open_ones} open offers got a follow-up.",
                     empty='No open offer older than 3 days.')
    return {'offer': {'clear': clear}, 'decision': {'followed': follow, 'closed': closed}}


# ---------------------------------------------------------------- facts

def latest_snapshot():
    snapshot = analytics.last()
    if not isinstance(snapshot, dict) or not snapshot.get('verdict'):
        pipeline.abort('no weekly review is saved yet. Run /analytics first.')
    return snapshot


def measure_all(jobs, snapshot, now):
    return {'replies': measured_replies(jobs, now), 'conversations': measured_messaging(jobs, snapshot, now),
            'calls': measured_calls(jobs, snapshot, now), 'closing': measured_offers(jobs, snapshot, now)}


def spec_item(c, found=None):
    status, note = (found['status'], found['note']) if found else (None, None)
    return dict(key=c['key'], name=c['name'], standard=c['good'], why=c['why'], fix=c['fix'], source=c['source'], how=c['how'],
                status=status, note=note)


def filled(measured):
    """The whole standard with measured items filled in; code items with nothing measured say so."""
    areas = {}
    for area in AREAS:
        parts = []
        for p in standard.STAGES[area]:
            rows = []
            for c in p['items']:
                row = spec_item(c, measured.get(area, {}).get(p['key'], {}).get(c['key']))
                if c['how'] in MEASURED and row['status'] is None:
                    row.update(status='unknown', note=NO_DATA)
                rows.append(row)
            parts.append({'key': p['key'], 'name': p['name'], 'items': rows})
        areas[area] = {'title': TITLES[area], 'parts': parts}
    return areas


def facts(now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    snapshot = latest_snapshot()
    stuck = AREA_OF.get(snapshot['verdict'].get('kpi'))
    if not stuck:
        pipeline.abort('this week has no focus step yet.')
    jobs = pipeline.load()
    _, calls_todo = saved_grades(jobs, now)
    _, threads_todo = saved_reviews(jobs, now)
    live = split_test.running(split_test.load_tests())
    test = {k: live.get(k) for k in ('id', 'stage', 'a', 'b', 'started_at', 'mover')} if live else None
    calls_in_test = [u['job_id'] for u in live['units']] if live and live['stage'] == 'call' else []
    return {'week': snapshot['week'], 'stuck': stuck, 'areas': filled(measure_all(jobs, snapshot, now)),
            'calls_to_grade': calls_todo, 'threads_to_review': threads_todo, 'test': test, 'calls_in_test': calls_in_test,
            'bio_video_transcript': str(bio_video_path()) if bio_video_path().is_file() else None,
            'sources': sources.check(jobs, now, profile(), bio_video_path())}


# ---------------------------------------------------------------- save

def rating(items):
    if any(i['status'] == 'missing' for i in items): return 'holding_back'
    if any(i['status'] == 'weak' for i in items): return 'weak'
    if any(i['status'] == 'ok' for i in items): return 'fine'
    return 'unknown'


def need(condition, message):
    if not condition:
        pipeline.abort(message)


def lines(value, name, low, high, size):
    need(isinstance(value, list) and low <= len(value) <= high, f'{name}: {low} to {high} entries.')
    return [' '.join(str(v).split())[:size] for v in value]


def reasons(given, name):
    """Every reason a part is good and every reason it is bad, written out, nothing left out."""
    out = {}
    for key in ('good', 'bad'):
        value = given.get(key) or []
        need(isinstance(value, list) and len(value) <= LIST_MAX, f'{name}.{key}: a list of up to {LIST_MAX} lines.')
        out[key] = [' '.join(str(v).split())[:300] for v in value if str(v).strip()]
    return out


NUMBER = re.compile(r'\d+(?:[.,]\d+)?')
CASES = re.compile(r'\bof (?:your )?(?:last )?(\d+)\b')
MIN_CASES = 3


def audit_mover(i, m, clean, index, label='movers', area=None):
    """A mover is real only when the member's own data shows the problem: it cites measured items that
    are missing or weak, across enough cases, and every number in its why comes from those items.
    A gap against a standard alone (how a profile looks) stays in the checks; it is not a mover."""
    name = f'{label}[{i}] "{clean["title"]}"'
    paths = m.get('evidence')
    need(isinstance(paths, list) and paths, f'{name}: evidence, the items that prove it, as "area.part.item" from facts.')
    need(not area or all(str(path).startswith(area + '.') for path in paths), f'{name}: evidence comes from this stage, {area}.')
    cited = []
    for path in paths:
        found = index.get(str(path))
        need(found and found['status'] != 'unknown', f'{name}: {path} is not a checked item.')
        need(found['status'] in ('missing', 'weak'), f'{name}: {path} is {found["status"]}. A mover fixes something missing or weak.')
        cited.append(found)
    data = [c for c in cited if c['how'] in MEASURED]
    need(data, f'{name}: nothing measured backs it. A gap against a standard alone stays in the checks; it is not a mover.')
    sizes = [int(n) for c in data for n in CASES.findall(c['note'])]
    need(not sizes or max(sizes) >= MIN_CASES, f'{name}: {max(sizes or [0])} cases is too few to call it real. It needs {MIN_CASES} or more.')
    known = set(NUMBER.findall(' '.join(c['note'] for c in cited)))
    invented = [n for n in NUMBER.findall(clean['why']) if n not in known]
    need(not invented, f'{name}: {", ".join(invented)} in why is not in the cited items. Every number comes from their data.')
    return [{'path': str(path), 'name': c['name'], 'source': c['source']} for path, c in zip(paths, cited)]


def stage_movers(area, given, built, index, stuck):
    """The problem, why it is a problem and how to fix it: 1 to 3 per stage, each audited. Needed on the
    stuck stage, and on calls or messages once enough reviews show a problem; any other stage may."""
    raw = given.get('movers') or []
    need(isinstance(raw, list) and len(raw) <= 3, f'{area}.movers: 1 to 3.')
    graded = [i for p in built['parts'] for i in p['items'] if i['how'] in ('calls', 'threads') and i['status'] in ('missing', 'weak')]
    sizes = [int(n) for i in graded for n in CASES.findall(i['note'])]
    needed = area == stuck or (graded and max(sizes or [0]) >= MIN_CASES)
    need(raw or not needed, f'{area}.movers: the problem, why it is a problem and how to fix it, for {TITLES[area]}, each with its evidence.')
    out = []
    for i, m in enumerate(raw):
        need(isinstance(m, dict) and all(str(m.get(k) or '').strip() for k in ('title', 'why', 'do')),
             f'{area}.movers[{i}]: a title (the problem), why (the data behind it) and do (how to fix it).')
        clean = {k: ' '.join(str(m[k]).split())[:400] for k in ('title', 'why', 'do')}
        if m.get('habit') is True:
            clean['habit'] = True
        clean['evidence'] = audit_mover(i, m, clean, index, f'{area}.movers', area)
        out.append(clean)
    return out


TEST_STAGES = {'replies': ('profile', 'proposal'), 'conversations': ('messages',), 'calls': ('call', 'after-call'), 'closing': ('close',)}


def shown_test(test):
    return {'stage': test['stage'], 'a': test['a'], 'b': test['b'], 'since': str(test.get('started_at') or '')[:10]}


def mover_test(payload, areas, stuck, live):
    """Hang the split test on a mover. A running test stays on the first mover of its stage; otherwise
    exactly one mover of the stuck stage names a new test, which save starts, unless every one of them
    is a habit. Returns the new test to start, or None."""
    raw = {a: (payload['areas'].get(a) or {}).get('movers') or [] for a in AREAS}
    named = [(a, i) for a in AREAS for i, m in enumerate(raw[a]) if isinstance(m, dict) and m.get('test')]
    if live:
        area = next(a for a, stages in TEST_STAGES.items() if live['stage'] in stages)
        need(not named, f"a {live['stage']} test is already running; leave test out, it stays on its mover.")
        need(areas[area]['movers'], f"the {live['stage']} test is still running but {TITLES[area]} has no movers. "
                                    'Ship or stop it first: python3 code/split_test.py status')
        areas[area]['movers'][0]['test'] = shown_test(live)
        return None
    if not named and all(m.get('habit') for m in areas[stuck]['movers']):
        return None
    need(len(named) == 1 and named[0][0] == stuck,
         f'one mover of the stuck stage, {TITLES[stuck]}, carries the split test: "test": {{"stage", "a" (what they do now), '
         '"b" (the whole change)}. Give it to the biggest one that can be tested. Only when every one is a habit '
         '("habit": true: volume, speed, a required bio video) is there no test.')
    area, i = named[0]
    test = raw[area][i]['test']
    label = f'{area}.movers[{i}].test'
    stages = TEST_STAGES[area]
    need(isinstance(test, dict) and test.get('stage') in stages, f'{label}.stage for {TITLES[area]}: ' + ', '.join(stages))
    need(str(test.get('a') or '').strip() and str(test.get('b') or '').strip(), f'{label}: a (what they do now) and b (the change), one line each.')
    checks = test.get('b_checks') or []
    need(isinstance(checks, list) and all(c in split_test.FEATURES.get(test['stage'], {}) for c in checks),
         f'{label}.b_checks for {test["stage"]}: ' + (', '.join(split_test.FEATURES.get(test['stage'], {})) or 'none'))
    days = test.get('days')
    if days is not None:
        need(test['stage'] == 'messages' and isinstance(days, dict) and days.get('A') and days.get('B'),
             f'{label}.days: {{"A": [3, 7], "B": [1, 2, 3, 4, 5]}}, for a messages test only.')
        days = {side: split_test.rhythm(','.join(str(d) for d in days[side])) for side in ('A', 'B')}
    mover = areas[area]['movers'][i]
    mover['test'] = {'stage': test['stage'], 'a': ' '.join(str(test['a']).split())[:300], 'b': ' '.join(str(test['b']).split())[:300]}
    return {'area': area, 'mover': i, 'stage': test['stage'], 'a': test['a'], 'b': test['b'], 'checks': checks, 'days': days, 'title': mover['title']}


def judged_item(area, part, base, mine):
    """One check as saved: measured ones exactly as code counted them, judged ones as Claude read them."""
    label = f"{area}.{part}.{base['key']}"
    if base['how'] in MEASURED:
        need(not mine.get(base['key']), f'{label}: measured by code; leave it out.')
        status, note = (base['status'], base['note']) if base['status'] else ('unknown', NO_DATA)
    else:
        given = mine.get(base['key'])
        need(isinstance(given, dict), f'{label}: judge every check on every stage, every week. '
                                      'With nothing to judge, say so: status unknown and the reason.')
        status, note = given.get('status'), ' '.join(str(given.get('note') or '').split())
        need(status in STATUSES and note, f'{label}: status ({", ".join(STATUSES)}) and a note from their own material.')
    return dict(key=base['key'], name=base['name'], status=status, note=note[:300], standard=base['standard'],
                why=base['why'], fix=base['fix'], source=base['source'], how=base['how'])


def validate(payload, expected):
    need(isinstance(payload, dict) and isinstance(payload.get('areas', {}), dict), 'send {"areas": {...}, "calls": [...], "threads": [...]}.')
    need('movers' not in payload, 'movers live on each stage: areas.<stage>.movers.')
    gaps = sources.missing(expected.get('sources') or [])
    need(not gaps, 'get every source before the scorecard is filled in. ' + ' '.join(f"{g['name']}: {g['route']}" for g in gaps))
    stuck = expected['stuck']
    need(not expected.get('calls_to_grade'),
         'grade every call first, whatever the stuck stage: ' + ', '.join(c['job_id'] for c in expected.get('calls_to_grade') or []))
    need(not expected.get('threads_to_review'),
         'review every conversation first, whatever the stuck stage: ' + ', '.join(t['job_id'] for t in expected.get('threads_to_review') or []))
    areas = {}
    for area in AREAS:
        given = payload['areas'].get(area) or {}
        parts_given = {p.get('key'): p for p in given.get('parts') or [] if isinstance(p, dict)}
        coach = lines(given['coach'], f'{area}.coach', 1, 5, 300) if given.get('coach') else []
        rows = []
        for part in expected['areas'][area]['parts']:
            mine_part = parts_given.get(part['key']) or {}
            mine = {i.get('key'): i for i in mine_part.get('items') or [] if isinstance(i, dict)}
            items = [judged_item(area, part['key'], base, mine) for base in part['items']]
            said = reasons(mine_part, f"{area}.{part['key']}")
            need(said['good'] or said['bad'] or all(i['status'] == 'unknown' for i in items),
                 f"{area}.{part['key']}: write out every reason it is good and every reason it is bad, from their own material.")
            rows.append({'key': part['key'], 'name': part['name'], 'rating': rating(items), **said, 'items': items})
        areas[area] = {'title': TITLES[area], 'coach': coach, 'parts': rows}
    index = {f"{area}.{p['key']}.{i['key']}": dict(i, part=p['name']) for area in AREAS for p in areas[area]['parts'] for i in p['items']}
    for area in AREAS:
        areas[area]['movers'] = stage_movers(area, payload['areas'].get(area) or {}, areas[area], index, stuck)
    plan = mover_test(payload, areas, stuck, expected.get('test'))
    return {'week': expected['week'], 'stuck': stuck, 'areas': areas, 'saved_at': pipeline.now_iso(), 'new_test': plan}


def diagnosis_path():
    return pipeline.data_dir() / 'diagnosis.json'


def load():
    """The saved scorecard, or None. diagnosis_view.view() is what the dashboard reads."""
    try:
        value = json.loads(diagnosis_path().read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) and isinstance(value.get('areas'), dict) else None


# ---------------------------------------------------------------- commands

def cmd_facts(args):
    print(json.dumps(facts(), indent=2))


def cmd_media(args):
    """Download the profile photo and portfolio images so they can be looked at, not assumed."""
    data = pipeline.data_dir()
    found = profile()
    if found is None:
        pipeline.abort('no saved profile. /profile saves it (get_profile action=get to data/profile.json).')
    try:
        highlights = json.loads((data / 'highlights.json').read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        highlights = {}
    out = data / 'profile-media'
    out.mkdir(parents=True, exist_ok=True)
    urls = [('photo', found.get('photo'))]
    for i, p in enumerate(highlights.get('portfolio_projects') or []):
        for key in ('thumbnail', 'thumbnailUrl', 'image', 'cover'):
            if isinstance(p, dict) and isinstance(p.get(key), str):
                urls.append((f'portfolio_{i + 1}', p[key]))
                break
    saved = []
    for name, url in urls:
        if not isinstance(url, str) or not url.startswith('https://'):
            continue
        path = out / f'{name}.jpg'
        try:
            with urllib.request.urlopen(url, timeout=20) as response:
                path.write_bytes(response.read(5_000_000))
            saved.append(str(path))
        except OSError as problem:
            print(f'{name}: could not download ({problem})', file=sys.stderr)
    video = found.get('video')
    print(json.dumps({'saved': saved, 'bio_video': video if isinstance(video, str) else bool(video)}, indent=2))


def cmd_save(args):
    raw = sys.stdin.read() if args.file == '-' else pathlib.Path(args.file).read_text(encoding='utf-8')
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as problem:
        pipeline.abort(f'not JSON: {problem}')
    now = datetime.datetime.now(datetime.timezone.utc)
    for key, writer in (('calls', save_grades), ('threads', save_reviews)):
        if payload.get(key):
            need(isinstance(payload[key], list), f'{key}: one graded object each.')
            writer(payload[key], pipeline.load(), now)
    result = validate(payload, facts(now))
    plan = result.pop('new_test')
    jobs = pipeline.load()
    result['reviews'] = {'conversation': saved_reviews(jobs, now)[0], 'call': saved_grades(jobs, now)[0]}
    if plan:
        test = split_test.start(plan['stage'], plan['a'], plan['b'], plan['checks'], plan['days'], plan['title'])
        result['areas'][plan['area']]['movers'][plan['mover']]['test'] = shown_test(test)
        print(f"Split test started on {test['stage']}: {test['b']}")
    path = diagnosis_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.json.tmp')
    temp.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    os.replace(temp, path)
    print(f"Saved: stuck at {TITLES[result['stuck']].lower()}, {len(result['areas'][result['stuck']]['movers'])} movers there, "
          f"{len(payload.get('calls') or [])} calls and {len(payload.get('threads') or [])} conversations graded now.")


def cmd_show(args):
    value = load()
    if not value:
        print('No checks saved yet. /analytics saves them.')
        return
    print(f"Stuck at {TITLES.get(value['stuck'], value['stuck'])} ({value['week']})")
    for area in AREAS:
        stage = value['areas'].get(area) or {}
        print(f"\n{TITLES[area]}")
        for m in stage.get('movers') or []:
            print(f"* Problem: {m['title']}. Why: {m['why']} Fix: {m['do']}")
            if m.get('test'):
                print(f"  Split testing ({m['test']['stage']}): A {m['test']['a']} | B {m['test']['b']}")
        for p in stage.get('parts') or []:
            print(f"- {p['name']}: {p['rating']}")
            for i in p['items']:
                print(f"    [{i['status']}] {i['name']}: {i['note']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='command', required=True)
    sub.add_parser('facts').set_defaults(func=cmd_facts)
    sub.add_parser('media').set_defaults(func=cmd_media)
    p = sub.add_parser('save')
    p.add_argument('--file', required=True)
    p.set_defaults(func=cmd_save)
    sub.add_parser('show').set_defaults(func=cmd_show)
    args = ap.parse_args(argv)
    args.func(args)


if __name__ == '__main__':
    main()
