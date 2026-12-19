"""One opt-in recurring meeting per owner. The caller holds the queue transaction lock."""
from meeting import PREFIX

INTERVALS = (86400, 604800)


def get_schedule(c, owner):
    row = c.execute('SELECT enabled,brief,interval_seconds,next_run FROM meeting_schedule WHERE owner=?', (owner,)).fetchone()
    return dict(row) if row else {'enabled': 0, 'brief': '', 'interval_seconds': 86400, 'next_run': 0}


def save_schedule(c, owner, enabled, brief, interval, now):
    if type(enabled) is not int or enabled not in (0, 1):
        raise ValueError('Кесте күйі жарамсыз')
    if type(interval) is not int or interval not in INTERVALS:
        raise ValueError('Кесте аралығы жарамсыз')
    if not isinstance(brief, str) or len(brief.strip()) > 900 or (enabled and not brief.strip()):
        raise ValueError('Тапсырма 1–900 таңба болуы керек')
    c.execute('INSERT INTO meeting_schedule(owner,enabled,brief,interval_seconds,next_run) VALUES(?,?,?,?,?) ON CONFLICT(owner) DO UPDATE SET enabled=excluded.enabled,brief=excluded.brief,interval_seconds=excluded.interval_seconds,next_run=excluded.next_run',
              (owner, enabled, brief.strip(), interval, now + interval if enabled else 0))


def enqueue_due(c, now):
    """Coalesce missed periods: at most one new task per owner per call."""
    rows = c.execute('SELECT owner,brief,interval_seconds FROM meeting_schedule WHERE enabled=1 AND next_run<=? ORDER BY next_run LIMIT 100', (now,)).fetchall()
    count = 0
    for r in rows:
        u = r['owner']
        active = c.execute("SELECT count(*) FROM tasks WHERE owner=? AND status IN ('queued','running')", (u,)).fetchone()[0]
        daily = c.execute('SELECT count(*) FROM tasks WHERE owner=? AND created>?', (u, now-86400)).fetchone()[0]
        duplicate = c.execute("SELECT count(*) FROM tasks WHERE owner=? AND kind='operations' AND question=? AND status IN ('queued','running')", (u, PREFIX+r['brief'])).fetchone()[0]
        if duplicate:
            next_run = now + r['interval_seconds']
        elif active >= 5 or daily >= 50:
            next_run = now + 300
        else:
            c.execute("INSERT INTO tasks(owner,question,status,created,kind) VALUES(?,?,'queued',?,'operations')", (u,PREFIX+r['brief'],now))
            c.execute('INSERT INTO events(owner,message,created) VALUES(?,?,?)', (u,'Кесте бойынша AI жиналыс кезекке қосылды',now))
            next_run = now + r['interval_seconds']
            count += 1
        c.execute('UPDATE meeting_schedule SET next_run=? WHERE owner=?', (next_run,u))
    return count
