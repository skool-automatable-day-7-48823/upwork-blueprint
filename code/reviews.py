#!/usr/bin/env python3
"""Every sales call and every client conversation, graded once from its own source and saved beside it.

    a call          jobs/<id>/call.md       ->  jobs/<id>/call-grade.json
    a conversation  jobs/<id>/thread.json   ->  jobs/<id>/thread-review.json

Each grade carries the fingerprint of the source it was read from and the checklist it was graded
against, so it is graded again only when the transcript or thread changes, or the checklist does.
Each one says what went right, what went wrong and the one thing to do better, so the dashboard can
coach across all of them. The checklists live in standard.py.
"""
import datetime
import hashlib
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pipeline  # noqa: E402
import split_test  # noqa: E402
import standard  # noqa: E402

WINDOW_DAYS = 28
GRADES = ('ok', 'weak', 'missing', 'na')
LIST_MAX = 8
LINE_MAX = 300


def parse(value):
    try:
        stamp = datetime.datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    except ValueError:
        return None
    return stamp if stamp.tzinfo else stamp.replace(tzinfo=datetime.timezone.utc)


def window_start(now):
    return now - datetime.timedelta(days=WINDOW_DAYS)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def need(condition, message):
    if not condition:
        pipeline.abort(message)


def clean(value, size=LINE_MAX):
    return ' '.join(str(value or '').split())[:size]


def right_wrong(given, label):
    """What went right and what went wrong: lists of short lines, at least one between them."""
    out = {}
    for key in ('right', 'wrong'):
        value = given.get(key) or []
        need(isinstance(value, list) and len(value) <= LIST_MAX, f'{label}.{key}: a list of up to {LIST_MAX} short lines.')
        out[key] = [clean(v) for v in value if clean(v)]
    need(out['right'] or out['wrong'], f'{label}: say what went right and what went wrong, from the source itself.')
    return out


def checks_for(given, keys, label):
    checks = given.get('checks') or {}
    need(set(checks) == set(keys), f'{label}: grade every check: ' + ', '.join(keys))
    for key, value in checks.items():
        need(isinstance(value, dict) and value.get('status') in GRADES,
             f'{label}.{key}: status is ok, weak, missing or na (does not apply to this one).')
    return {k: {'status': v['status'], 'quote': clean(v.get('quote'), 200)} for k, v in checks.items()}


def tally(graded, key):
    """How many graded sources got this check right, out of those it applied to, and one quote where it missed."""
    rows = [g['checks'][key] for g in graded if key in g.get('checks', {}) and g['checks'][key]['status'] != 'na']
    ok = sum(r['status'] == 'ok' for r in rows)
    miss = next((r.get('quote') for r in rows if r['status'] != 'ok' and r.get('quote')), '')
    return ok, len(rows), miss


# ---------------------------------------------------------------- calls

def held_calls(jobs, now):
    start = window_start(now)
    for job in jobs:
        held = parse(job.get('call_held_at'))
        path = pipeline.jobs_dir() / str(job['id']) / 'call.md'
        if held and held >= start and path.is_file():
            yield job, path


def held_in_window(jobs, now):
    start = window_start(now)
    return [job for job in jobs if (parse(job.get('call_held_at')) or start - datetime.timedelta(days=1)) >= start]


def grade_path(job):
    return pipeline.jobs_dir() / str(job['id']) / 'call-grade.json'


def read_json(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return None


def saved_grades(jobs, now):
    """Every held call in the window with a current grade, and the ones still to grade."""
    graded, todo = [], []
    for job, path in held_calls(jobs, now):
        grade = read_json(grade_path(job))
        current = (isinstance(grade, dict) and grade.get('transcript_sha') == sha(path)
                   and set(grade.get('checks') or {}) == set(standard.CALL_ITEMS))
        if current:
            graded.append(dict(grade, job_id=str(job['id']), title=job.get('title', ''), date=str(job.get('call_held_at'))[:10]))
        else:
            todo.append({'job_id': str(job['id']), 'title': job.get('title', ''), 'transcript': str(path)})
    return graded, todo


def save_grades(given, jobs, now):
    """Write each graded call beside its transcript. A call in a running call test also says which
    way it actually went, A or B."""
    by_id = {str(job['id']): job for job in jobs}
    held = {str(job['id']): path for job, path in held_calls(jobs, now)}
    live = split_test.running(split_test.load_tests())
    in_test = {u['job_id'] for u in live['units']} if live and live['stage'] == 'call' else set()
    for call in given:
        jid = str((call or {}).get('job_id'))
        label = f'calls.{jid}'
        need(jid in held, f'calls: {jid} is not a call held in the last {WINDOW_DAYS} days with a saved transcript.')
        checks = checks_for(call, standard.CALL_ITEMS, label)
        better = clean(call.get('better'))
        need(better, f'{label}: say in one line how this call could have gone better.')
        record = {'graded_at': pipeline.now_iso(), 'transcript_sha': sha(held[jid]), 'better': better,
                  **right_wrong(call, label), 'checks': checks}
        if jid in in_test:
            need(call.get('followed') in ('A', 'B'), f'{label}: this call is in the call test; from the transcript, did it go the A way or the B way?')
            record['followed'] = call['followed']
        grade_path(by_id[jid]).write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')


# ---------------------------------------------------------------- conversations

def thread_file(job):
    return pipeline.jobs_dir() / str(job['id']) / 'thread.json'


def review_path(job):
    return pipeline.jobs_dir() / str(job['id']) / 'thread-review.json'


def messages_of(job):
    thread = read_json(thread_file(job))
    if not isinstance(thread, dict):
        return []
    return sorted((m for m in thread.get('messages') or [] if isinstance(m, dict) and parse(m.get('at'))),
                  key=lambda m: parse(m['at']))


def threads(jobs):
    for job in jobs:
        messages = messages_of(job)
        if messages:
            yield job, messages


def live_threads(jobs, now):
    """Conversations to review: the client wrote in the window and the member answered at least once."""
    start = window_start(now)
    for job, messages in threads(jobs):
        if any(m.get('from') == 'client' and parse(m['at']) >= start for m in messages) and any(m.get('from') == 'me' for m in messages):
            yield job, messages


def saved_reviews(jobs, now):
    """Every live conversation with a current review, and the ones still to review."""
    reviewed, todo = [], []
    for job, messages in live_threads(jobs, now):
        review = read_json(review_path(job))
        current = (isinstance(review, dict) and review.get('thread_sha') == sha(thread_file(job))
                   and set(review.get('checks') or {}) == set(standard.THREAD_KEYS))
        last = str(messages[-1].get('at'))[:10]
        if current:
            reviewed.append(dict(review, job_id=str(job['id']), title=job.get('title', ''), date=last, messages=len(messages)))
        else:
            todo.append({'job_id': str(job['id']), 'title': job.get('title', ''), 'thread': str(thread_file(job)), 'messages': len(messages)})
    return reviewed, todo


def save_reviews(given, jobs, now):
    """Write each reviewed conversation beside its thread, tied to the thread it was read from."""
    by_id = {str(job['id']): job for job, _ in live_threads(jobs, now)}
    for thread in given:
        jid = str((thread or {}).get('job_id'))
        label = f'threads.{jid}'
        need(jid in by_id, f'threads: {jid} is not a conversation with a client message in the last {WINDOW_DAYS} days.')
        checks = checks_for(thread, standard.THREAD_KEYS, label)
        better = clean(thread.get('better'))
        need(better, f'{label}: say in one line what to send differently next time.')
        record = {'reviewed_at': pipeline.now_iso(), 'thread_sha': sha(thread_file(by_id[jid])), 'better': better,
                  **right_wrong(thread, label), 'checks': checks}
        review_path(by_id[jid]).write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
