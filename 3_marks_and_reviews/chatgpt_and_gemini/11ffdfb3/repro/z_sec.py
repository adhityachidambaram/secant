"""Secrets hidden? Made-up values in many shapes, none real."""
import sys; sys.path.insert(0,'/root/w/repo9')
import inspect
from guardrails import redactor as G
print([n for n in dir(G) if 'edact' in n]); 
R=next(v for n,v in vars(G).items() if inspect.isclass(v) and hasattr(v,'redact_text')); r=R()
a='aB3dE6gH9jK2mN5pQ8rS1tU4vW7xY0zZ'
S=dict(aws='AKIA'+'IOSFODNN7EXAMPLE',aws_secret='aws_secret_access_key='+a+'abcd1234',github='ghp_'+a+'1234',gitlab='glpat-'+a[:20],slack='xoxb-123456789012-'+a[:24],stripe='sk_live_'+a[:24],openai='sk-proj-'+a,anthropic='sk-ant-api03-'+a,hf='hf_'+a+'ab',sendgrid='SG.'+a[:22]+'.'+a+a[:11],google='AIza'+a+'abc',jwt='eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0In0.'+a,basic='Authorization: Basic dXNlcjpwYXNzd29yZDEyMw==',bearer='Authorization: Bearer '+a,url='postgres://app:S3cr3tPw@db.shop.example/orders',url2='mongodb+srv://u:p4ss%40w@c.example',pem='-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBg\n-----END PRIVATE KEY-----',pw_eq='password=hunter2x',pw_words='the password is hunter2x',pw_json='{"db_password": "hunter2x"}',pw_yaml='passwd: hunter2x',pw_cli='mysql -u root -phunter2x',pw_flag='--password hunter2x',pw_de='passwort=hunter2x',pin='PIN 4821',token_q='https://x.example/cb?access_token='+a,sig='https://acc.blob.core.example/x?sig='+a+'%3D',npm='npm_'+a+'1234',pypi='pypi-AgEIcHlwaS5vcmc'+a,digitalocean='dop_v1_'+'0123456789abcdef'*4,telegram='123456789:AAE'+a,twilio='SK'+'0123456789abcdef'*2,azure='AccountKey='+a+a[:32]+'==',cookie='Cookie: session='+a,setcookie='Set-Cookie: sid='+a+'; HttpOnly',apikey_hdr='X-Api-Key: '+a,email='ana.rao@shop.example',phone='call +91 98400 12345',phone2='mobile 9840012345',phone3='customer 98400-12345',card='4111 1111 1111 1111',iban='DE89 3704 0044 0532 0130 00',aadhaar='1234 5678 9012',ipv4='from 203.0.113.7',ipv6='from 2001:db8::7334',env='SECRET_KEY_BASE='+a,k8s='client-key-data: '+a+a,ssh='ssh-rsa AAAAB3NzaC1yc2E'+a,otp='your code is 492817',pwd_space='pwd = "hunter 2x"',b64pw='DB_PASS=aHVudGVyMng=',conn='Server=db;User Id=app;Password=S3cr3tPw;')
left=[]
for k,v in S.items():
    o=r.redact_text('2026-12-28 01:00 worker '+v+' done')
    if v.split('=')[-1].split(' ')[-1] in o or o.endswith(v+' done'): left.append(k+' -> '+o[24:110])
print(len(S)-len(left),'of',len(S),'masked; left:'); print('\n'.join(left))
