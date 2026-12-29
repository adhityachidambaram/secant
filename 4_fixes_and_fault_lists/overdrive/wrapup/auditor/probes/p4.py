import sys; sys.path.insert(0,'/root/w/scripts'); from mk import *
B='/root/w/b4/'
# a. ordinary-looking files that must not stop the run
def yb(o): (o/'settings.yaml').write_text('a: &a [x,x,x,x,x,x,x,x,x]\n'+''.join(f'{c}: &{c} [{",".join(["*"+p]*9)}]\n' for p,c in zip('abcdefgh','bcdefghi')))
raw_orders(B+'yaml_400_bytes',extra=yb)
def mig(o):
    c=[dict(id='c1',at='2026-12-20T10:00:00',title='Migration 0042',after='\n'.join(f'-- step {i}: see the runbook' for i in range(40))+'\nALTER TABLE orders ADD COLUMN note text',before='',author='x')]
    (o/'changes.json').write_text(json.dumps(c))
raw_orders(B+'change_with_40_comment_lines',extra=mig)
def note(o): (o/'notes.txt').write_text('\n'.join(f'-- agreed point {i}' for i in range(40))+'\nthanks')
raw_orders(B+'note_with_40_dashed_lines',extra=note)
def deep(o): (o/'app.jsonl').write_text('{"time":"2026-12-21T03:00:00","level":"INFO","msg":"ok","job":"orders"}\n'+'['*100000+'\n')
raw_orders(B+'one_deep_log_line',extra=deep)
def nl(o): (o/'app.log').write_text('2026-12-21T03:00:00 INFO orders: started\n'+'2026-12-21T03:00:01 ERROR orders: system '+'\t'*60000+'x\n')
raw_orders(B+'log_line_60k_tabs',extra=nl)
def em(o): (o/'app.log').write_text('2026-12-21T03:00:00 INFO orders: started\n2026-12-21T03:00:01 ERROR orders: '+'a.'*200000+' @\n')
raw_orders(B+'log_line_400k_dots',extra=em)
