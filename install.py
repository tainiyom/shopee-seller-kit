"""Install from this kit or update an existing private project from GitHub."""
from pathlib import Path
import argparse, hashlib, json, re, shutil, subprocess, tempfile

URL='https://github.com/tainiyom/shopee-seller-kit.git'
def sha(b): return hashlib.sha256(b).hexdigest()
def require(test,msg):
    if not test: raise SystemExit(msg)
def version(s):
    require(re.fullmatch(r'\d+\.\d+\.\d+',s),'Invalid version')
    return tuple(map(int,s.split('.')))
def deploy(root,project,check):
    folder=root/'plugins'/'seller-kit'
    info=json.loads((root/'version.json').read_text(encoding='utf8'))
    ver=info['version']
    version(ver)
    require(json.loads((folder/'.claude-plugin/plugin.json').read_text(encoding='utf8'))['version']==ver,'Version mismatch')
    skills={}
    for n,h in info['skills'].items():
        require(re.fullmatch('seller-[a-z0-9-]+',n),'Invalid name')
        b=(folder/'skills'/n/'SKILL.md').read_bytes()
        require(sha(b)==h and ('\nname: '+n+'\n').encode() in b,'Invalid skill '+n)
        skills[n]=b
    require(len(skills)>=23 and 'seller-start' in skills,'Incomplete kit')
    dest=project/'.agents'/'skills'
    state=project/'.seller-kit'
    for d in [project/'.agents',dest,state,state/'version.json',state/'install.py']:
        require(not d.is_symlink(),'Unsupported link '+str(d))
    record=state/'version.json'
    old=json.loads(record.read_text(encoding='utf8')) if record.exists() else {'version':'0.0.0','skills':{}}
    print('Seller Kit',old['version'],'->',ver)
    require(version(old['version'])<=version(ver),'Refusing downgrade')
    require(set(old['skills'])<=set(skills),'Review removed skills manually')
    if old['version']==ver: require(old==info,'Release changed without version bump')
    for n in skills:
        target=dest/n/'SKILL.md'
        require(not target.parent.is_symlink() and not target.is_symlink(),'Link conflict '+n)
        if target.parent.exists():
            require(target.is_file() and sha(target.read_bytes())==old['skills'].get(n),'Existing or edited skill. Back up first: '+n)
    if check: return
    if old==info and all((dest/n/'SKILL.md').exists() for n in skills):
        print('Already current')
        return
    state.mkdir(parents=True,exist_ok=True)
    if not (state/'install.py').exists():
        shutil.copyfile(Path(__file__),state/'install.py')
    with tempfile.TemporaryDirectory(dir=state) as tmp:
        staged=Path(tmp)
        changes=[]
        try:
            for n,b in skills.items():
                f=dest/n/'SKILL.md'
                f.parent.mkdir(parents=True,exist_ok=True)
                t=staged/n
                t.write_bytes(b)
                changes.append((f,f.read_bytes() if f.exists() else None))
                t.replace(f)
            temp=staged/'version.json'
            temp.write_text(json.dumps(info),encoding='utf8')
            temp.replace(record)
        except BaseException:
            for f,b in reversed(changes):
                if b is None: f.unlink(missing_ok=True)
                else: f.write_bytes(b)
            raise
    print('Installed',len(skills),'skills. Reopen project and type $seller-start')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('project',nargs='?',type=Path)
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--update',action='store_true')
    args=parser.parse_args()
    src=Path(__file__).resolve().parent
    project=(args.project or (src.parent if src.name=='.seller-kit' else Path.cwd())).resolve()
    if args.update or args.check:
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['git','clone','--depth','1','--branch','main',URL,tmp],check=True)
            deploy(Path(tmp),project,args.check)
    else:
        require(src.name!='.seller-kit','Use --check or --update')
        require(src!=project and src not in project.parents,'Choose a project outside the download')
        deploy(src,project,False)
