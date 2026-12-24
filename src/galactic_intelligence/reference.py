"""Presentation-only names. Local reference data never alters snapshots or fingerprints."""
import hashlib,json,re,math,xml.etree.ElementTree as ET
from pathlib import Path
from .command import map_member,reference_extras
from .industry import catalogue
# Seed: Culture station location review, plus Grand Exchange I (Egosoft game-data example).
SECTORS={f'cluster_{k}_sector{v}_macro':n for k,v,n in [('01','001','Grand Exchange I'),('31','001',"Heretic's End"),('13','001','Second Contact II Flashpoint'),('100','001','Asteroid Belt'),('08','001','Silent Witness I'),('32','001',"Tharka's Cascade XV"),('32','002',"Tharka's Cascade XVII"),('29','001',"Hatikvah's Choice I"),('30','001','Morning Star III'),('112','002','Savage Spur II'),('108','001','Saturn 1'),('48','001','Getsu Fune')]}
RACES={'arg':'Argon','bor':'Boron','ter':'Terran','tel':'Teladi','gen':'Commonwealth / generic','par':'Paranid','spl':'Split','xen':'Xenon'}
MAP_URL='https://veanturverse.com/guides/x4-universe-map.html'
REF=re.compile(r'\{(\d+),(\d+)\}')


def strip_annotations(value):
    """Remove unescaped parenthesised localisation comments, preserving escapes.
    Keep unmatched delimiters rather than silently deleting a malformed label.
    """
    out=[]; pending=[]; depth=0; i=0
    while i<len(value):
        ch=value[i]
        if ch=='\\' and i+1<len(value) and value[i+1] in '()\\':
            (pending if depth else out).append(value[i:i+2]);i+=2;continue
        if ch=='(':
            if depth==0:pending=[]
            pending.append(ch);depth+=1
        elif ch==')' and depth:
            pending.append(ch);depth-=1
            if depth==0:pending=[]
        else:(pending if depth else out).append(ch)
        i+=1
    if depth:out.extend(pending)
    return ''.join(out)

def display_text(value):
    return ' '.join(re.sub(r'\\([()\\])',r'\1',value).split())

def sector_name(r,refs=None):
    return r.get('name') or (refs or {}).get('sectors',{}).get(r['macro'].lower()) or SECTORS.get(r['macro'].lower()) or r['macro'].removesuffix('_macro')

def blueprint_label(w,refs=None):
    from .app import ware,SHIP_NAMES
    if w in (refs or {}).get('wares',{}):return (refs or {})['wares'][w]
    if w+'_macro' in SHIP_NAMES:return SHIP_NAMES[w+'_macro']
    p=w.split('_')
    if len(p)>4 and p[0]=='module' and p[2]=='prod':return f'{ware(p[3])} production ({RACES.get(p[1],p[1])}, {p[4]})'
    if len(p)>5 and p[0]=='module' and p[2]=='stor':return f'{RACES.get(p[1],p[1])} {p[3].title()} storage ({p[4].upper()}, {p[5]})'
    if len(p)>5 and p[0] in ('shield','turret','engine','weapon'):
        return f'{RACES.get(p[1],p[1])} {p[2].upper()} {p[3].title()} {p[0]} ({p[4]}, {p[5].upper()})'
    if w.startswith('paintmod_'):return 'Paint modification '+p[-1]
    if w.startswith('clothingmod_'):return 'Clothing modification '+p[-1]
    return w # no fabricated exact localisation

TARGETS=('t/0001.xml','t/0001-l044.xml','libraries/mapdefaults.xml','libraries/wares.xml')

def reference_files(folder):
    """Read selected members of standard CAT/DAT archives without extracting to disk.
    Later numeric catalogs within one source replace earlier members. Loose XML wins.
    No arbitrary mods or general X4 diff/extension load-order engine.
    """
    folder=Path(folder);found={}
    cats=[p for p in folder.glob('*.cat') if re.fullmatch(r'(?:ext_|subst_)?\d+',p.stem,re.I)]
    cats.sort(key=lambda p:(p.stem.startswith('subst_'),int(p.stem.split('_')[-1]),p.name))
    for cat in cats:
        offset=0;selected={}
        for line in cat.read_text(encoding='utf-8-sig').splitlines():
            if not line.strip():continue
            try: name,size,stamp,md5=line.rsplit(None,3);size=int(size)
            except ValueError as e:raise ValueError(f'Unsupported catalog index: {cat.name}') from e
            if size<0:raise ValueError('Invalid CAT entry size')
            name=name.replace('\\','/').lower()
            if name in TARGETS or map_member(name):selected[name]=(offset,size,md5)
            offset+=size
        if selected:
            with cat.with_suffix('.dat').open('rb') as f:
                for name,(offset,size,md5) in selected.items():
                    if size>64*1024*1024:raise ValueError('Reference XML member too large')
                    f.seek(offset);data=f.read(size)
                    if len(data)!=size or hashlib.md5(data).hexdigest().lower()!=md5.lower():raise ValueError(f'CAT checksum mismatch: {cat.name} / {name}')
                    found[name]=data
    for target in TARGETS:
        parent=folder/target.split('/')[0];name=target.split('/')[-1]
        if parent.is_dir():
            for f in parent.iterdir():
                if f.is_file() and f.name.lower()==name:found[target]=f.read_bytes();break
    for p in (folder/"maps"/"xu_ep2_universe").glob("*.xml"):
        target=p.relative_to(folder).as_posix().lower()
        if map_member(target):found[target]=p.read_bytes()
    return found

def read_reference(root):
    """Read local base/DLC catalogs or already-extracted XML. Full documents and root additions only.
    Arbitrary XPath diff operations are not merged; ambiguous mappings omitted.
    """
    root=Path(root);texts={};badtext=set();raw={'sectors':{},'wares':{},'ships':{}};amb={k:set() for k in raw};warnings=[];files=0
    folders=[root]+sorted(p for p in (root/'extensions').glob('*') if p.is_dir() and p.name.startswith('ego_dlc_'))
    def put(d,b,k,v):
        if k in d and d[k]!=v:b.add(k)
        else:d[k]=v
    sources=[(folder,reference_files(folder)) for folder in folders]
    for folder,assets in sources:
        for name in ('t/0001.xml','t/0001-l044.xml'):
            if name not in assets:continue
            tree=ET.fromstring(assets[name]);files+=1
            for page in tree.iter('page'):
                for t in page.findall('t'):
                    put(texts,badtext,(page.get('id'),t.get('id')),''.join(t.itertext()))
    def resolve(v,stack=()):
        if not v:return None
        def sub(m):
            k=m.groups()
            if k in stack or k in badtext or k not in texts:raise ValueError('unresolved text')
            n=resolve(texts[k],stack+(k,))
            if not n:raise ValueError('unresolved text')
            return n
        try:
            s=REF.sub(sub,strip_annotations(v)).strip();return s if s and '{' not in s else None
        except (ValueError,RecursionError):return None
    for folder,assets in sources:
        for name,key,tag,ident in [('mapdefaults.xml','sectors','dataset','macro'),('wares.xml','wares','ware','id')]:
            path='libraries/'+name
            if path not in assets:continue
            tree=ET.fromstring(assets[path]);files+=1
            nodes=list(tree.findall(tag))
            if tree.tag=='diff':
                nodes=[n for a in tree.findall('add') if a.get('sel') in ('/defaults','/wares') for n in a.findall(tag)];warnings.append(f'{folder.name}/{name}: only root-level additions supported')
            for n in nodes:
                k=n.get(ident,'').lower();prop=n.find('properties/identification');v=n.get('name') if key=='wares' else prop.get('name') if prop is not None else None
                if not k or not v or (key=='sectors' and '_sector' not in k):continue
                put(raw[key],amb[key],k,v)
                if key=='wares' and k.startswith('ship_'):
                    for c in n.findall('component'):
                        if c.get('ref'):put(raw['ships'],amb['ships'],c.get('ref').lower(),v)
    if not files:raise ValueError('No X4 reference XML found. Select the game installation or extracted data root.')
    result={key:{k:display_text(n) for k,v in d.items() if k not in amb[key] and (n:=resolve(v))} for key,d in raw.items()}
    if not any(result.values()):raise ValueError('No resolvable names found. Include English localisation XML.')
    result.update(reference_extras(sources));result['catalogue']=catalogue(sources);result['name_format']=2;result['source']='User-selected local X4 reference XML (version not verified)';result['warnings']=warnings;return result

def load_cache(path):
    if not path:return {}
    try:
        d=json.loads(Path(path).read_text(encoding='utf-8'));out={k:{a:b for a,b in d.get(k,{}).items() if isinstance(a,str) and isinstance(b,str)} for k in ('sectors','wares','ships')}
        geometry=d.get('geometry',{});recipes=d.get('recipes',[])
        if isinstance(geometry,dict):out['geometry']={k:r for k,r in geometry.items() if isinstance(k,str) and isinstance(r,dict) and all(isinstance(r.get(f),str) for f in ('cluster','connection')) and all(type(r.get(f)) in (float,int) and math.isfinite(r[f]) and abs(r[f])<1e12 for f in ('x','z','local_x','local_z'))}
        if isinstance(recipes,list):out['recipes']=[r for r in recipes if isinstance(r,dict) and all(isinstance(r.get(f),str) for f in ('ware','method','source')) and all(type(r.get(f)) is int and r[f]>0 for f in ('seconds','amount')) and isinstance(r.get('inputs'),dict) and all(isinstance(k,str) and type(v) is int and v>0 for k,v in r['inputs'].items())]
        cat=d.get('catalogue',{});out['catalogue']={k:r for k,r in cat.items() if isinstance(k,str) and isinstance(r,dict) and isinstance(r.get('components'),list) and all(isinstance(c,str) for c in r['components']) and isinstance(r.get('builds'),list) and all(isinstance(b,dict) and isinstance(b.get('method'),str) and type(b.get('amount')) is int and b['amount']>0 and isinstance(b.get('inputs'),dict) and all(isinstance(w,str) and type(v) is int and v>0 for w,v in b['inputs'].items()) for b in r['builds']) and (r.get('price') is None or isinstance(r['price'],list) and len(r['price'])==3 and all(type(v) is int and v>=0 for v in r['price']) and r['price']==sorted(r['price']))} if isinstance(cat,dict) else {}
        for k in ('reference_warnings','source'):
            if k in d:out[k]=d[k]
        return out
    except (OSError,ValueError,AttributeError):return {}
