import sys; sys.path.insert(0,'/root/w/repo9')
from guardrails.redactor import *
import guardrails.redactor as G, inspect
r=next(v for v in vars(G).values() if inspect.isclass(v) and hasattr(v,'redact_text'))()
import base64
ok=bad=0
for t in ['Authorization: Basic YWFhYTphYWFhYWE=','authorization=Basic YWFhYTphYWFhYWE= path=/x','curl -H "Authorization: Basic YWFhYTphYWFhYWE="','sent header Basic YWFhYTphYWFhYWE= to payments','basic understanding of incidents','basic authentication configuration']: print(t,'->',r.redact_text(t))
import random; random.seed(3); n=0
for i in range(2000):
    s=''.join(random.choices('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789',k=random.randint(6,16)))
    b=base64.b64encode(f'app:{s}'.encode()).decode(); n+= b in r.redact_text('Authorization: Basic '+b+' sent')
print('left in clear',n,'of 2000')
