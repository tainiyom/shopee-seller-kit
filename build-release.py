from pathlib import Path as P
import hashlib,json,zipfile,shutil,re,sys
p=P(__file__).resolve().parent
v=sys.argv[1]
assert re.fullmatch(r'\d+\.\d+\.\d+',v)
def save(f,obj): f.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def load(f):return json.loads(f.read_text(encoding='utf8'))
a=p/'.claude-plugin/marketplace.json'
plugin=p/'plugins/seller-kit'
b=plugin/'.claude-plugin/plugin.json'
m=load(a)
item=load(b)
item['version']=m['plugins'][0]['version']=v
save(a,m)
save(b,item)
skills=sorted(plugin.glob('skills/seller-*/SKILL.md'))
assert len(skills)>=23
save(p/'version.json',dict(version=v,skills={f.parent.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in skills}))
f=p/'README.md'
f.write_text(re.sub(r'รุ่น \d+\.\d+\.\d+','รุ่น '+v,f.read_text(encoding='utf8')),encoding='utf8')
files=[a,b,*skills]+[p/n for n in 'README.md SKILLS.md WORKSHOP.md demo.csv ads.csv settings.example.md install.py version.json Seller-Private.txt build-release.py'.split()]
with zipfile.ZipFile(p.parent/('seller-kit-v'+v+'.zip'),'w',8) as z:
 for f in files:
  assert not f.is_symlink() and (f.name=='build-release.py' or not re.search(r'/Users/|docs.google.com|@gmail.com|ghp_|github_pat_',f.read_text(encoding='utf8')))
  z.write(f,f.relative_to(p))
