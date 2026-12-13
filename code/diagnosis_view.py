#!/usr/bin/env python3
"""What the dashboard's analytics page reads: the standard scorecard, always whole.

Every member sees the same four stages, parts and checks, in the same order (standard.py). The
saved week (diagnosis.py save) fills them in. With nothing saved yet, code's own counts fill what
they can and every other check still shows, marked not checked, so the page never changes shape.
Beside each part sits the member's own material, word for word: the latest proposal, the bio, the
bio video transcript. Messages lists every reviewed conversation and Sales calls every graded call.

    python3 code/diagnosis_view.py        the page's data as JSON
"""
import datetime
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import analytics  # noqa: E402
import application_check as letters  # noqa: E402
import diagnosis  # noqa: E402
import pipeline  # noqa: E402
import reviews  # noqa: E402
import sources  # noqa: E402
import standard  # noqa: E402

NOT_YET = 'Not checked yet. Run /analytics.'
TEXT_MAX = 8000
COUNTED = ('ok', 'weak', 'missing', 'unknown')


def latest_snapshot():
    snapshot = analytics.last()
    return snapshot if isinstance(snapshot, dict) and snapshot.get('verdict') else None


def saved_scorecard():
    """The saved week in the standard's shape, or None: a file from before the standard is ignored."""
    saved = diagnosis.load()
    if not saved or not all(isinstance((saved['areas'].get(a) or {}).get('parts'), list) for a in standard.AREAS):
        return None
    return saved


def live_measures(jobs, snapshot, now):
    """Code's own counts, for a member who has not run /analytics yet. Never fatal: a failure is named."""
    try:
        return diagnosis.measure_all(jobs, snapshot or {}, now)
    except (OSError, ValueError, KeyError, TypeError, SystemExit) as problem:
        print(f'The live checks could not be counted: {problem}', file=sys.stderr)
        return {}


def material(part_key, jobs):
    """The member's own material shown beside a part in full, or what to supply when it is missing."""
    if part_key == 'proposal':
        sent = diagnosis.sent_letters(jobs)
        if not sent:
            return {'label': 'Your latest proposal', 'missing': 'No sent proposal saved yet. /proposal saves each one you send.'}
        job, text = sent[0]
        body = letters.letter_body(letters.split_letter(text)[0]).strip()
        return {'label': f"Your latest proposal: {job.get('title', 'untitled job')}", 'date': str(job.get('applied_at'))[:10],
                'body': body[:TEXT_MAX]}
    if part_key == 'bio':
        found = diagnosis.profile()
        if not found:
            return {'label': 'Your bio', 'missing': 'Your profile is not saved yet. /profile saves it.'}
        body = '\n\n'.join(v for v in (found.get('title'), found.get('overview')) if v)
        return {'label': 'Your bio', 'body': body[:TEXT_MAX] or None, 'missing': None if body else 'Your profile has no bio yet.'}
    if part_key == 'bio_video':
        path = diagnosis.bio_video_path()
        if path.is_file():
            text = path.read_text(encoding='utf-8')
            body = re.sub(r'^(#.*|Duration:.*|Words per minute:.*|Video:.*)\n', '', text, flags=re.M).strip()
            return {'label': 'Your bio video, word for word', 'body': body[:TEXT_MAX]}
        found = diagnosis.profile()
        missing = ('No video on your profile.' if found and not found.get('video')
                   else 'Not transcribed yet: python3 code/loom.py bio <video link>.')
        return {'label': 'Your bio video, word for word', 'missing': missing}
    return None


def full_item(check, saved=None, measured=None):
    found = saved or measured or {}
    status = found.get('status') if found.get('status') in standard.STATUSES else 'unknown'
    return {'key': check['key'], 'name': check['name'], 'status': status, 'note': found.get('note') or NOT_YET,
            'standard': check['good'], 'why': check['why'], 'fix': check['fix'], 'source': check['source'], 'how': check['how']}


def full_part(area, spec, saved_part, measured, jobs, sample_text=None):
    saved_items = {i.get('key'): i for i in (saved_part or {}).get('items') or []}
    items = [full_item(c, saved_items.get(c['key']), measured.get(area, {}).get(spec['key'], {}).get(c['key'])) for c in spec['items']]
    return {'key': spec['key'], 'name': spec['name'], 'rating': diagnosis.rating(items),
            'counts': {s: sum(i['status'] == s for i in items) for s in COUNTED},
            'good': list((saved_part or {}).get('good') or []), 'bad': list((saved_part or {}).get('bad') or []),
            'items': items, 'text': (sample_text or material(spec['key'], jobs)) if spec.get('text') else None}


def review_rows(rows):
    keep = ('job_id', 'title', 'date', 'better', 'right', 'wrong', 'checks', 'messages', 'followed')
    return [{k: row.get(k) for k in keep if k in row} for row in sorted(rows, key=lambda r: str(r.get('date')), reverse=True)]


def funnel_stage(funnel, area):
    key = standard.FUNNEL_KEY[area]
    return next((s for s in (funnel or {}).get('stages') or [] if s.get('key') == key), None)


def view(now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc)
    jobs = pipeline.load()
    snapshot = latest_snapshot()
    saved = saved_scorecard()
    measured = {} if saved else live_measures(jobs, snapshot, now)
    funnel = (snapshot or {}).get('funnel_five') or ((saved or {}).get('funnel') if (saved or {}).get('sample') else None)
    if not funnel:
        try:
            funnel = analytics.funnel_five(jobs, now.astimezone(pipeline.member_zone()).date())
        except (OSError, ValueError, KeyError, TypeError) as problem:
            print(f'The funnel could not be counted: {problem}', file=sys.stderr)
            funnel = None
    verdict = (snapshot or {}).get('verdict') or {}
    stuck = (saved or {}).get('stuck') or diagnosis.AREA_OF.get(verdict.get('kpi'))
    calls, calls_todo = reviews.saved_grades(jobs, now)
    convos, convos_todo = reviews.saved_reviews(jobs, now)
    # Reviews read fresh from beside each call and thread; the week's saved copy stands in when none are live.
    week_reviews = (saved or {}).get('reviews') or {}
    # Only the demo's sample brings its own words; a member's material is always read fresh from their files.
    sample_texts = ((saved or {}).get('material') or {}) if (saved or {}).get('sample') else {}
    stages = []
    for n, area in enumerate(standard.AREAS, 1):
        saved_area = (saved or {}).get('areas', {}).get(area) or {}
        saved_parts = {p.get('key'): p for p in saved_area.get('parts') or []}
        stage = {'key': area, 'number': n, 'title': standard.TITLES[area], 'question': standard.SUBTITLES[area],
                 'stuck': area == stuck, 'funnel': funnel_stage(funnel, area),
                 'movers': list(saved_area.get('movers') or []), 'coach': list(saved_area.get('coach') or []),
                 'parts': [full_part(area, p, saved_parts.get(p['key']), measured, jobs, sample_texts.get(p['key'])) for p in standard.STAGES[area]]}
        if area == 'conversations':
            stage['reviews'] = {'kind': 'conversation', 'rows': review_rows(convos or week_reviews.get('conversation') or []), 'todo': len(convos_todo)}
        if area == 'calls':
            stage['reviews'] = {'kind': 'call', 'rows': review_rows(calls or week_reviews.get('call') or []), 'todo': len(calls_todo)}
        stages.append(stage)
    return {'checked': bool(saved), 'week': (saved or {}).get('week') or (snapshot or {}).get('week'),
            'saved_at': (saved or {}).get('saved_at'), 'stuck': stuck, 'headline': verdict.get('headline'),
            'reason': verdict.get('reason') or verdict.get('sentence') or (saved or {}).get('reason'), 'funnel': funnel, 'stages': stages,
            'sample': bool((saved or {}).get('sample')),
            # Every source the scorecard needs, ready or not; the sample brings its own.
            'sources': [] if (saved or {}).get('sample') else sources.check(jobs, now, diagnosis.profile(), diagnosis.bio_video_path()),
            'labels': {'calls': {c['key']: c['name'] for c in standard.CALL_ITEMS_FULL},
                       'conversation': {c['key']: c['name'] for c in standard.THREAD_ITEMS}}}


if __name__ == '__main__':
    print(json.dumps(view(), indent=2, default=str))
