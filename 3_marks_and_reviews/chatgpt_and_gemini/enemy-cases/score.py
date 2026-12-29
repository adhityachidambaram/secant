import json,sys,collections
A=json.load(open('answers.json')); H=set(json.load(open('held.json')))
def grade(id,o):
    a=A[id]; 
    if o['status'] in('crash','timeout','import'): return o['status']
    if o['status']=='refused': return 'right' if a['verdict']=='not enough' else 'refused'
    root=o.get('root') or ''; su=o.get('susp') or {}; said=' '.join([root,*(o.get('causes') or [])]+[su[c][1] for c in {root,*(o.get('causes') or [])} if c in su]).lower().replace(' ','_') if root else ''
    ids=' '.join([root,*(o.get('causes') or [])]).lower()
    hit=lambda names: any(n.lower().replace(' ','_') in said for n in names)
    closed=o['verdict'] in('FALSE_ALARM','NO_INCIDENT') or o.get('falsealarm'); sure=o['band'] in('MEDIUM','HIGH')
    none=not root or 'INSUFF' in str(o['verdict'])
    if a['verdict']=='healthy': return 'right' if closed else 'no verdict on a healthy day' if none else 'healthy blamed'+(' SURE' if sure else '')
    if closed: return 'closed as fine'+(' SURE' if sure else '')
    if a['verdict']=='not enough': return 'right' if none or not sure else 'sure without evidence'
    if none: return 'no answer'
    full=lambda names: any(n.lower() in ids.replace(' ','_') or (any(ch.isdigit() for ch in n) and n.lower() in said) for n in names)
    if full(a['cause']) and (not a['second'] or full(a['second'])): return 'right'
    if not a['second'] and hit(a['cause']): return 'only quoted in the text'
    if a['second'] and (full(a['cause']) or full(a['second'])): return 'one of two'
    if any(p.lower() in said for p in a['place']): return 'place only'
    return 'WRONG'+(' SURE' if sure else '')
def unread(o): s=o.get('src') or {}; return s.get('not_used') or []
if __name__=='__main__':
    R={v:json.load(open(f'res_{v}.json')) for v in ('w10o','wmain')}
    for v,r in R.items():
        print(v,'open',collections.Counter(grade(i,o) for i,o in r.items() if i not in H)); print(v,'held',collections.Counter(grade(i,o) for i,o in r.items() if i in H))
    for i in sorted(A):
        if i in H: continue
        o=R['w10o'][i]; print(i,A[i]['verdict'][:6],A[i]['cause'][:2],'|',grade(i,o),'| main:',grade(i,R['wmain'][i]),'|',o.get('verdict'),o.get('root'),o.get('band'),'|',o.get('err','')[:160].replace('\n',' '),'| not used:',unread(o)[:3])
