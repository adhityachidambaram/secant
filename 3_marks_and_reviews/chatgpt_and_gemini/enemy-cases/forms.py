"""The same clear incidents in many wrappings. Base answers don't change; for a wrapping Secant can't read, right = an honest refusal that names the file."""
import zipfile,tarfile,gzip,io,shutil,sqlite3,csv,html,json
from pathlib import Path
import build
S=Path('/root/w/enemy/cases'); F=Path('/root/w/enemy/forms'); shutil.rmtree(F,ignore_errors=True); F.mkdir()
E=lambda t: html.escape(str(t),quote=False)
def rd(d): return {str(p.relative_to(d)):p.read_text(encoding='utf-8') for p in sorted(d.rglob('*')) if p.is_file()}
def z(files):
    b=io.BytesIO(); q=zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED); [q.writestr(k,v) for k,v in files.items()]; q.close(); return b.getvalue()
def docx(t):
    return z({'[Content_Types].xml':'<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>','_rels/.rels':'<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>','word/document.xml':'<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+''.join(f'<w:p><w:r><w:t xml:space="preserve">{E(l)}</w:t></w:r></w:p>' for l in t.split('\n'))+'</w:body></w:document>'})
def xlsx(sheets):
    f={'[Content_Types].xml':'<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'+''.join(f'<Override PartName="/xl/worksheets/sheet{i+1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(len(sheets)))+'</Types>',
    '_rels/.rels':'<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>',
    'xl/workbook.xml':'<?xml version="1.0"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'+''.join(f'<sheet name="{n[:28]}" sheetId="{i+1}" r:id="r{i+1}"/>' for i,n in enumerate(sheets))+'</sheets></workbook>',
    'xl/_rels/workbook.xml.rels':'<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'+''.join(f'<Relationship Id="r{i+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i+1}.xml"/>' for i in range(len(sheets)))+'</Relationships>'}
    for i,rows in enumerate(sheets.values()):
        f[f'xl/worksheets/sheet{i+1}.xml']='<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'+''.join('<row>'+''.join(f'<c t="inlineStr"><is><t>{E(v)}</t></is></c>' for v in r)+'</row>' for r in rows)+'</sheetData></worksheet>'
    return z(f)
def rows(n,t):
    if n.endswith('.csv'): return list(csv.reader(io.StringIO(t)))
    if n.endswith('.jsonl'):
        o=[json.loads(l) for l in t.split('\n') if l]; k=list(dict.fromkeys(x for r in o for x in r)); return [k]+[[r.get(x,'') for x in k] for r in o]
    return [['text']]+[[l] for l in t.split('\n')]
def pdf(t):
    esc=lambda l: l.replace('\\','\\\\').replace('(','\\(').replace(')','\\)').encode('latin-1','replace').decode('latin-1')
    s='BT /F1 9 Tf 40 800 Td 11 TL '+' '.join(f'({esc(l)}) Tj T*' for l in t.split('\n')[:68])+' ET'; ob=['<</Type/Catalog/Pages 2 0 R>>','<</Type/Pages/Kids[3 0 R]/Count 1>>','<</Type/Page/Parent 2 0 R/MediaBox[0 0 900 842]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>',f'<</Length {len(s)}>>\nstream\n{s}\nendstream','<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>']
    out='%PDF-1.4\n'; off=[]
    for i,o in enumerate(ob): off.append(len(out)); out+=f'{i+1} 0 obj\n{o}\nendobj\n'
    x=len(out); out+=f'xref\n0 6\n0000000000 65535 f \n'+''.join(f'{o:010d} 00000 n \n' for o in off)+f'trailer<</Size 6/Root 1 0 R>>\nstartxref\n{x}\n%%EOF'; return out.encode('latin-1','replace')
for b in ('GB2','MD5','GA3','GB5','GD5'):
    f=rd(S/b); one='\n\n'.join(f'=== {n} ===\n{t}' for n,t in f.items())
    def w(form,files):
        d=F/f'{b}__{form}'; d.mkdir()
        for n,t in files.items(): p=d/n; p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes(t if isinstance(t,bytes) else t.encode())
    w('zip',{'incident.zip':z(f)}); w('zip_in_zip',{'export.zip':z({'inner/incident.zip':z(f)})})
    tb=io.BytesIO(); q=tarfile.open(fileobj=tb,mode='w:gz')
    for n,t in f.items(): i=tarfile.TarInfo(n); i.size=len(t.encode()); q.addfile(i,io.BytesIO(t.encode()))
    q.close(); w('tar_gz',{'incident.tar.gz':tb.getvalue()}); w('each_gz',{n+'.gz':gzip.compress(t.encode()) for n,t in f.items()})
    w('excel',{'incident.xlsx':xlsx({Path(n).stem.replace('.','_'):rows(n,t) for n,t in f.items()})})
    w('no_extension',{n.replace('.','_'):t for n,t in f.items()}); w('wrong_extension',{n.rsplit('.',1)[0]+{'csv':'.json','jsonl':'.csv','txt':'.sql','sql':'.log','yaml':'.txt'}.get(n.rsplit('.',1)[1],'.dat'):t for n,t in f.items()})
    w('utf16',{n:t.encode('utf-16') for n,t in f.items()}); w('bom_crlf',{n:b'\xef\xbb\xbf'+t.replace('\n','\r\n').encode() for n,t in f.items()})
    w('semicolon',{n:(';'.join if 0 else (lambda t: '\n'.join(';'.join(c.replace('.',',') if c.replace('.','',1).isdigit() else c for c in r) for r in csv.reader(io.StringIO(t)))))(t) if n.endswith('.csv') else t for n,t in f.items()})
    w('one_text',{'incident_report.txt':one}); w('one_json',{'export.json':json.dumps({'incident':{'attachments':[{'filename':n,'content':t} for n,t in f.items()]}})})
    w('word',{'incident_report.docx':docx(one)}); w('pdf',{'incident_report.pdf':pdf(one)}); w('html',{'page.html':'<html><body><h1>Incident</h1>'+''.join(f'<h2>{n}</h2><pre>{E(t)}</pre>' for n,t in f.items())+'</body></html>'})
    p=F/'t.db'; p.unlink(missing_ok=True); con=sqlite3.connect(p)
    for n,t in f.items():
        r=rows(n,t); con.execute(f'create table if not exists "{n.replace(".","_")}"('+','.join(f'"{c.strip()}" text' for c in r[0])+')'); con.executemany(f'insert into "{n.replace(".","_")}" values('+','.join('?'*len(r[0]))+')',[(x+['']*9)[:len(r[0])] for x in r[1:]])
    con.commit(); con.close(); w('sqlite',{'incident.db':p.read_bytes()}); p.unlink()
    w('with_junk',{**f,'screenshot.png':b'\x89PNG\r\n\x1a\n'+bytes(range(256))*4,'.DS_Store':b'\0\0\0\1Bud1','thumbs.db':b'\xd0\xcf\x11\xe0'*50,'empty.csv':b'','broken.json':b'{"a": [1,2'})
for n,fs in {'X__empty_folder':{},'X__only_picture':{'screenshot.png':b'\x89PNG\r\n\x1a\n'+bytes(range(256))*4},'X__no_time':{'note.txt':b'the checkout is broken, please help'},'X__huge_line':{'app.log':b'2026-05-04T09:00:00Z ERROR payments '+b'x'*3_000_000},'X__binary':{'dump.bin':bytes(range(256))*4000}}.items():
    d=F/n; d.mkdir(); [(d/k).write_bytes(v) for k,v in fs.items()]
print(len(list(F.iterdir())))
