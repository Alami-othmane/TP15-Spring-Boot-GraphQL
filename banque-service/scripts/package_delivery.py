"""Prépare une archive de dépôt sans caches, target ni images de travail."""
from pathlib import Path
import hashlib, json, zipfile

ROOT=Path(__file__).resolve().parents[1]
ZIP=ROOT.parent/'TP15_GraphQL_Alami_Merrouni_Othmane.zip'
excluded_dirs={'target','.git','.idea','__pycache__','pdf-review'}
excluded_files={'application.pid','inspect-browser.cjs'}
def deliverable(p):
    return (p.is_file() and not any(part in excluded_dirs for part in p.relative_to(ROOT).parts)
            and p.name not in excluded_files and 'inspection' not in p.name and p.suffix!='.pyc')

files=sorted(p for p in ROOT.rglob('*') if deliverable(p))
manifest=ROOT/'livrables'/'manifest-sha256.json'
entries=[]
for p in files:
    if p==manifest:continue
    entries.append({'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,
                    'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
manifest.write_text(json.dumps({'files':entries},ensure_ascii=False,indent=2),encoding='utf-8')
files=sorted(p for p in ROOT.rglob('*') if deliverable(p))
with zipfile.ZipFile(ZIP,'w',zipfile.ZIP_DEFLATED,compresslevel=8) as archive:
    for p in files:archive.write(p,Path('banque-service')/p.relative_to(ROOT))
with zipfile.ZipFile(ZIP) as archive:
    assert archive.testzip() is None
    names=archive.namelist()
    assert len([n for n in names if '/screenshots/' in n and n.endswith('.png')])==22
    assert 'banque-service/pom.xml' in names
    assert 'banque-service/src/main/resources/graphql/schema.graphqls' in names
    assert any(n.endswith('BanqueGraphQlIntegrationTest.java') for n in names)
    assert any(n.endswith('.pdf') for n in names)
    assert all('/target/' not in n and '/pdf-review/' not in n for n in names)
print(f'Archive : {ZIP}\nFichiers : {len(files)}\nTaille : {ZIP.stat().st_size:,} octets\nCRC ZIP : OK')
