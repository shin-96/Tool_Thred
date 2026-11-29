"""Production timestamps and clearly labelled estimates, independent of the GUI."""
from datetime import datetime, timedelta, timezone

LOCAL = timezone(timedelta(hours=7))


def local_stamp(value):
    if not value: return '—'
    try: return datetime.fromisoformat(value).astimezone(LOCAL).strftime('%d/%m/%Y %H:%M:%S')
    except (ValueError, TypeError): return '—'


def clock_text(seconds):
    seconds = max(0, int(seconds))
    h, rem = divmod(seconds, 3600); m, s = divmod(rem, 60)
    return f'{h}:{m:02}:{s:02}' if h else f'{m:02}:{s:02}'


def job_timing(job, current=None):
    if not job.get('started'): return '—', '—'
    try:
        start = datetime.fromisoformat(job['started'])
        end = datetime.fromisoformat(job['finished']) if job.get('finished') else (current or datetime.now(timezone.utc))
        elapsed = max(0, (end-start).total_seconds())
        estimate = '—'; progress = float(job.get('progress', 0))
        if job['status'] == 'rendering' and .03 <= progress < 1:
            estimate = '~' + clock_text(elapsed*(1-progress)/progress)
        return clock_text(elapsed), estimate
    except (ValueError, TypeError): return '—', '—'
