"""Reviewers' claims about reading files: answer-like names, numeric job tables, unplaced readings, rollback."""
import sys,json; sys.path.insert(0,'/root/w/repo6')
from ingest.anything import sources as S, assemble as A
print('G1/N2 expected.json with undated changes ->',S._answers(json.dumps(dict(expected='deployment records',changes=[dict(id='c1',summary='Upgrade runtime')])).encode()))
print('      same, changes dated              ->',S._answers(json.dumps(dict(expected='x',changes=[dict(id='c1',summary='Upgrade runtime',at='2026-01-01T00:00:00Z')])).encode()))
print('G2 job table with exit_code            ->',A._readings_shaped([dict(timestamp='2026-01-01T00:0%d:00Z'%i,duration_ms=5,exit_code=0) for i in range(3)]))
print('N4 job table at,runtime,attempt        ->',A._readings_shaped([dict(at='2026-01-01T00:0%d:00Z'%i,runtime_seconds=5,attempt=1) for i in range(3)]))
print('   same with a job name                ->',A._readings_shaped([dict(job='load',at='2026-01-01T00:0%d:00Z'%i,runtime_seconds=5,attempt=1) for i in range(3)]))
print('   job name and status text            ->',A._readings_shaped([dict(job='load',status='FAILED',at='2026-01-01T00:0%d:00Z'%i,runtime_seconds=5) for i in range(3)]))
import inspect,dataclasses
f=S.Found(**{x.name:None for x in dataclasses.fields(S.Found) if x.default is dataclasses.MISSING and x.default_factory is dataclasses.MISSING})
d=next(n for n in ("tables","queries","settings") if isinstance(getattr(f,n),dict)); getattr(f,d)['a']='old'; f.sample_files['x']={'one'}
k=S._keep(f); getattr(f,d)['a']='new'; getattr(f,d)['b']='added'; f.sample_files['y']={'bad file'}; S._restore(f,k)
print('R1 rollback: overwritten value kept as',getattr(f,d),'| sample_files',f.sample_files)
