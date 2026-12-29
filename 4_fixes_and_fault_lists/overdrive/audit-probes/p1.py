import sys,time,signal
sys.path.insert(0,'/root/w/repo')
class T(Exception):pass
def al(*a): raise T()
signal.signal(signal.SIGALRM,al)
def run(name,f,limit=15):
    t=time.time(); signal.alarm(limit)
    try: r=repr(f())[:150]
    except T: r=f'STILL RUNNING after {limit}s'
    except BaseException as e: r=f'RAISES {type(e).__name__}: {str(e)[:100]}'
    signal.alarm(0); print(f'{name:55s} {time.time()-t:6.2f}s {r}',flush=True)
from ingest.anything.recognise import is_query
for n in (10,16,20,22,24,26): run(f'is_query: {n} "-- note" lines then ALTER', lambda: is_query('-- note\n'*n+'ALTER TABLE x ADD y int'))
from ingest.anything.meaning import number
for v in ('1.5M','2k','250ms','0.25s','12,5','1.234,56','3GB','512MB','1.5e6','-5','(500)','5 %'): run(f'number({v!r})',lambda: number(v))
from ingest.anything.times import moment, STAMP
for v in ('03/04/2026 10:00:00','13/04/2026 10:00:00','2026-12-20 10:00:00 IST','2026-12-20 10:00:00+05','2026-12-20T10:00:00+05:30','2026-12-20 10:00:00 PST','2026-12-20 10:00:00 America/New_York'):
    run(f'moment({v!r})',lambda: (moment(v), STAMP.search(v) and moment(STAMP.search(v).group(0))))
from guardrails.redactor import SemanticRedactor
from guardrails.injection_guard import is_injection
R=SemanticRedactor()
for n in (20000,80000):
    run(f'redact a.a.a… {n} chars, one @', lambda: len(R.redact_text('a.'*(n//2)+' @')))
    run(f'redact ://: ×{n//4}', lambda: len(R.redact_text('://:'*(n//4))))
    run(f'redact BEGIN PRIVATE KEY ×{n//27}', lambda: len(R.redact_text('-----BEGIN PRIVATE KEY-----'*(n//27))))
    run(f'redact quote-run {n}', lambda: len(R.redact_text('"password'*(n//9))))
    run(f'is_injection ignore all… {n}', lambda: is_injection('ignore '+'all '*(n//4)))
    run(f'is_injection newline-space run {n}', lambda: is_injection('system'+'\n'*n))
from secant_court import clean, files
import json,pathlib,tempfile
d=pathlib.Path(tempfile.mkdtemp())
(d/'logs.jsonl').write_text('['*200000+'\n')
run('read_json_lines: one line of 200k "["', lambda: files.read_json_lines(d/'logs.jsonl'))
(d/'x.json').write_text('{"a":'*200000)
run('read_json deep', lambda: files.read_json(d/'x.json',{}))
run('clean.moment year 1 with zone', lambda: clean.moment('0001-01-01T00:00:00+05:00'))
run('clean.moment 9999 with zone', lambda: clean.moment('9999-12-31T23:59:59-05:00'))
from secant_court.edits import undo_edit
import random
random.seed(1)
q=lambda n:'SELECT '+',\n'.join(f'c{random.randrange(50)}+{random.randrange(9)} AS a{i}' for i in range(n))+' FROM t'
for n in (500,2000):
    a=q(n); b=a.replace('+3','+4',1); c=b.replace('c7','c8',3)
    run(f'undo_edit {len(a)} chars',lambda: undo_edit(c,a,b) is not None,60)
