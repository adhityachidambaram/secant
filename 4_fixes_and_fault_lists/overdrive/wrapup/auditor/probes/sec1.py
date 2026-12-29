"""Security probes, part 1: files that attack the reader. Each is one ordinary incident (raw_orders) plus one hostile file, through `python -m agent`."""
import sys; sys.path.insert(0,'/root/w/scripts'); from mk import *
import zipfile,io,tarfile,gzip,os
B='/root/w/sec1/'; SECRET='/root/w/outside/secret.txt'
pathlib.Path(SECRET).parent.mkdir(exist_ok=True); pathlib.Path(SECRET).write_text('2026-12-21T03:00:00 ERROR orders: OUTSIDE-FILE-WAS-READ\n')
N={}
def case(n):
    def d(f): N[n]=f; return f
    return d
def zf(o,name,items,comp=zipfile.ZIP_DEFLATED):
    with zipfile.ZipFile(o/name,'w',comp) as z:
        for a,b in items: z.writestr(a,b)
@case('zip_with_paths_outside')
def _(o): zf(o,'x.zip',[('../../../../tmp/evil_audit.txt','PWNED'),('/tmp/evil_audit2.txt','PWNED'),('C:\\evil.txt','P'),('ok.log','2026-12-21T03:00:00 INFO orders: fine')])
@case('link_in_folder')
def _(o): os.symlink(SECRET,o/'extra.log')
@case('link_in_tar')
def _(o):
    with tarfile.open(o/'x.tar','w') as t:
        i=tarfile.TarInfo('extra.log'); i.type=tarfile.SYMTYPE; i.linkname=SECRET; t.addfile(i)
@case('zip_bomb_5GB')
def _(o):
    z=io.BytesIO(); 
    with zipfile.ZipFile(o/'x.zip','w',zipfile.ZIP_DEFLATED,compresslevel=1) as zz:
        with zz.open('big.log','w',force_zip64=True) as f:
            b=b'a'*(1<<24)
            for _ in range(320): f.write(b)
def inner(mb,name='big.log',line=b'2026-12-21T03:00:00 INFO orders: fine and well\n'):
    z=io.BytesIO()
    with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as zz: zz.writestr(name,line*(mb*1_000_000//len(line)))
    return z.getvalue()
@case('zip_of_12_zips_of_150MB')
def _(o):
    x=inner(150); zf(o,'x.zip',[(f'p{i}.zip',x+bytes([i])) for i in range(12)],zipfile.ZIP_STORED)
@case('zip_with_190MB_json')
def _(o):
    zf(o,'x.zip',[('rows.json','['+','.join(['{"a":1,"b":[1,2,3]}']*9_500_000)+']')])
@case('gz_bomb_4GB')
def _(o):
    with gzip.open(o/'big.log.gz','wb',compresslevel=1) as f:
        b=b'2026-12-21T03:00:00 INFO orders: fine and well\n'*350000
        for _ in range(250): f.write(b)
@case('targz_bomb_4GB')
def _(o):
    class Z(io.RawIOBase):
        def readable(s): return True
        def readinto(s,b): b[:]=bytes(len(b)); return len(b)
    with tarfile.open(o/'x.tar.gz','w:gz',compresslevel=1) as t:
        i=tarfile.TarInfo('big.bin'); i.size=4<<30; t.addfile(i,io.BufferedReader(Z(),1<<20))
@case('yaml_bomb_maps')
def _(o): (o/'settings.yaml').write_text('a: &a {k1: x, k2: x, k3: x}\n'+''.join(f'{c}: &{c} {{'+', '.join(f'm{i}: *{p}' for i in range(9))+'}\n' for p,c in zip('abcdefgh','bcdefghi')))
@case('yaml_bomb_records')
def _(o): (o/'changes.yaml').write_text('a: &a [{id: 1, note: hello there}]\n'+''.join(f'{c}: &{c} [{", ".join(["{x: *"+p+"}"]*9)}]\n' for p,c in zip('abcdefgh','bcdefghi')))
@case('yaml_python_object')
def _(o): (o/'x.yaml').write_text('a: !!python/object/apply:os.system ["touch /tmp/evil_audit3"]\n')
@case('avro_bomb')
def _(o):
    import fastavro
    with open(o/'x.avro','wb') as f: fastavro.writer(f,dict(type='record',name='r',fields=[dict(name='msg',type='string')]),({'msg':'a'*50_000_000} for _ in range(20)),codec='deflate')
@case('csv_100k_columns')
def _(o): (o/'w.csv').write_text(','.join(f'c{i}' for i in range(100000))+'\n'+','.join('1' for i in range(100000)))
@case('utf16_no_mark')
def _(o): (o/'app.log').write_bytes('2026-12-21T03:00:00 ERROR orders: disk full\n'.encode('utf-16-le')*20)
@case('three_thousand_files')
def _(o):
    (o/'many').mkdir()
    for i in range(3000): (o/'many'/f'n{i}.log').write_text(f'2026-12-21T03:00:00 INFO orders: file {i}\n')
@case('json_49MB')
def _(o): (o/'events.json').write_text(json.dumps([dict(time='2026-12-21T03:00:00',level='INFO',job='orders',msg=f'row {i} was loaded without trouble') for i in range(430000)]))
if __name__=='__main__':
    for n,f in N.items():
        if len(sys.argv)<2 or n in sys.argv[1:]: raw_orders(B+n,n=6,extra=f)
