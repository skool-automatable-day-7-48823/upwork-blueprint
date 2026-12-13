#!/usr/bin/env python3
"""Every source /analytics needs before it fills in the scorecard: ready or not, and how to get it.

Every member's scorecard is only the same when every member brings the same sources, so /analytics
gets each missing one before it judges anything, and diagnosis.py refuses to save the week while a
required one is missing (Jono, 13 December 2026). Only the call recorder may stay missing: some
members will not record their calls, and the scorecard then shows every call check as a gap.

    python3 code/sources.py      print every source, ready or not, and the route to each missing one
"""
import datetime
import json
import sys

import pipeline
import reviews

FRESH_HOURS = 24
NOTE_TAKERS = ('Fireflies, Fathom (free) or Meetily (free and open source, runs on your own computer: '
               'github.com/Zackriya-Solutions/meetily)')


def source(key, name, ready, note, route, required=True):
    return {'key': key, 'name': name, 'ready': bool(ready), 'note': note, 'route': '' if ready else route,
            'required': required}


def synced_hours(now):
    try:
        raw = json.loads((pipeline.data_dir() / 'sync.json').read_text(encoding='utf-8')).get('synced_at')
        at = datetime.datetime.fromisoformat(str(raw).replace('Z', '+00:00'))
    except (OSError, ValueError, TypeError, json.JSONDecodeError, AttributeError):
        return None
    if at.tzinfo is None:
        at = at.replace(tzinfo=datetime.timezone.utc)
    hours = (now - at).total_seconds() / 3600
    return hours if hours >= 0 else None


def upwork(now):
    hours = synced_hours(now)
    ready = hours is not None and hours <= FRESH_HOURS
    note = 'Never synced.' if hours is None else f'Synced {round(hours)} hours ago.'
    return source('upwork', 'Upwork connected and synced today', ready, note,
                  'Connect Upwork (README, "Connect Upwork"), then run /dashboard to sync your proposals, messages and calls.')


def profile_source(found):
    return source('profile', 'Your profile saved', found is not None,
                  'Saved.' if found is not None else 'Not saved yet.',
                  'Run /profile to save your title, bio, rate, skills, photo, portfolio and bio video link.')


def bio_video(found, transcript):
    if found is None:
        return source('bio_video', 'Your bio video transcribed', False, 'Needs your saved profile first.',
                      'Run /profile first, then: python3 code/loom.py bio <your video link>.')
    if not found.get('video'):
        return source('bio_video', 'Your bio video transcribed', True,
                      'No video on your profile. The scorecard marks it bad until you record one.', '')
    return source('bio_video', 'Your bio video transcribed', transcript.is_file(),
                  'Transcribed.' if transcript.is_file() else 'Not transcribed yet.',
                  'python3 code/loom.py bio <your video link>. If it stops on a missing tool, run ./setup.sh first.')


def recorder(jobs, now):
    held = reviews.held_in_window(jobs, now)
    recorded = len(list(reviews.held_calls(jobs, now)))
    note = ('No calls held in the last 28 days. Set up a note taker before your next one.' if not held
            else f'{recorded} of {len(held)} calls held in the last 28 days have a full transcript.')
    return source('recorder', 'Every sales call recorded', recorded == len(held), note,
                  f'Record every sales call with an AI note taker and tell the client it is recorded: {NOTE_TAKERS}. '
                  'Then connect it or paste each full transcript.', required=False)


def check(jobs, now, found, transcript):
    """Every source in the order /analytics gets them. `found` is the saved profile or None."""
    return [upwork(now), profile_source(found), bio_video(found, transcript), recorder(jobs, now)]


def missing(rows, required_only=True):
    return [row for row in rows if not row['ready'] and (row['required'] or not required_only)]


def main(argv=None):
    import diagnosis
    now = datetime.datetime.now(datetime.timezone.utc)
    rows = check(pipeline.load(), now, diagnosis.profile(), diagnosis.bio_video_path())
    for row in rows:
        mark = 'ready  ' if row['ready'] else 'MISSING' if row['required'] else 'missing'
        print(f"{mark}  {row['name']}: {row['note']}" + (f"\n         Get it: {row['route']}" if row['route'] else ''))
    return 1 if missing(rows) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
