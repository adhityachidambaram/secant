import re,sys
P={'email':r'[\w.+-]+@[\w-]+\.[\w.]+','key-like':r'(sk-[A-Za-z0-9]{8,}|AKIA[0-9A-Z]{12,}|gh[pousr]_\w{20,}|AIza[\w-]{20,}|xox[bap]-|eyJ[\w-]{15,}|-----BEGIN)','long token':r'\b(?=\w*\d)(?=\w*[A-Za-z])[A-Za-z0-9_]{28,}\b','assign secret':r'(?i)\b(password|passwd|secret|api_?key|token)\s*[=:]\s*["\'][^"\']{4,}','private path':r'(/home/|/root/|/Users/|/mnt/|C:\\)','ip':r'\b\d{1,3}(\.\d{1,3}){3}\b','phone':r'\+?\d[\d \-]{9,}\d','people':r'(?i)priya|adhitya|harini|dharshini|chidambaram','examiner':r'(?i)examiner|hidden|47times|secant-audit','env':r'(?i)\.env\b','url':r'https?://\S+'}
for f in sys.argv[1:]:
    t=open(f,encoding='utf-8').read(); print('==',f,len(t))
    for k,p in P.items():
        h=[m.group(0)[:60] for m in re.finditer(p,t)]
        print(f'  {k}: {len(h)}',sorted(set(h))[:8] if h else '')
