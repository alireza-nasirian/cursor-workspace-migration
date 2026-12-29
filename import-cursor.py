#!/usr/bin/env python3
"""Two-stage local migration; no network, no SQLite rewriting."""
import argparse, json, pathlib, shutil, subprocess, sys, datetime, ntpath
from urllib.parse import urlparse, unquote
P = pathlib.Path
home = P.home()
user = home / 'Library/Application Support/Cursor/User'
chome = home / '.cursor'

def stop_if_running():
    r = subprocess.run(['pgrep','-if',r'Cursor\.app/'],capture_output=True)
    if r.returncode == 0: sys.exit('Quit Cursor completely (Cmd+Q), then retry.')

def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def copy(src,dst):
    if src.is_dir(): shutil.copytree(src,dst,symlinks=True)
    else: shutil.copy2(src,dst)
def winpath(uri):
    u=urlparse(uri)
    if u.scheme!='file': return None
    s=unquote(u.path)
    if u.netloc: s='//'+u.netloc+s
    elif len(s)>2 and s[0]=='/' and s[2]==':': s=s[1:]
    return ntpath.normcase(ntpath.normpath(s))
def folders(root):
    if not root.exists(): return
    for d in root.iterdir():
        try:
            obj=read(d/'workspace.json')
            if isinstance(obj.get('folder'),str): yield d,obj['folder']
        except (OSError,ValueError,AttributeError): continue

def macpath(uri):
    u=urlparse(uri)
    return P(unquote(u.path)).resolve() if u.scheme=='file' and not u.netloc else None

def main():
    if sys.platform != 'darwin': sys.exit('Run the importer on macOS only.')
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('phase',choices=['prepare','remap']); ap.add_argument('backup',type=P)
    ap.add_argument('--projects-dir',type=P,default=home/'Projects')
    args=ap.parse_args(); stop_if_running()
    b=args.backup.expanduser().resolve(); manifest=read(b/'manifest.json')
    dest=args.projects_dir.expanduser().resolve(); state=dest/'.cursor-migration.json'
    if args.phase=='prepare':
        if state.exists(): sys.exit('Migration state already exists. Use remap or choose a new projects directory.')
        entries=[]; used=set()
        for e in manifest['projects']:
            name=e['name']
            if not name or name in ('.','..') or P(name).name != name or '\\' in name:
                sys.exit('Invalid project name in manifest')
            candidate=dest/name; n=2
            while candidate.exists() or candidate.is_symlink() or candidate.name.casefold() in used:
                candidate=dest/f'{name}-{n}'; n+=1
            used.add(candidate.name.casefold()); entries.append(dict(e,mac=str(candidate)))
        if not (b/'User').is_dir(): sys.exit('Missing exported User directory.')
        if dest == b or b in dest.parents: sys.exit('Projects directory cannot be inside export.')
        for e in entries:
            source=(b/P(e['backup'].replace('\\','/'))).resolve()
            if b not in source.parents or not source.is_dir(): sys.exit('Invalid project backup: '+e['name'])
        print('This will replace selected Mac Cursor storage, not merge existing chats. Original Mac data will be backed up.')
        if input('Type MIGRATE to continue: ')!='MIGRATE': return
        snapshot=home/('Cursor-before-migration-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')); snapshot.mkdir(mode=0o700)
        for root,label in [(user,'User'),(chome,'CursorHome')]:
            if root.exists(): copy(root,snapshot/label)
        print('Mac backup:',snapshot)
        dest.mkdir(parents=True,exist_ok=True); user.mkdir(parents=True,exist_ok=True); chome.mkdir(exist_ok=True)
        for e in entries: copy(b/P(e['backup'].replace('\\','/')),P(e['mac']))
        def restore(src,dst):
            if not src.exists(): return
            if dst.is_symlink() or dst.is_file(): dst.unlink()
            elif dst.exists(): shutil.rmtree(dst)
            copy(src,dst)
        for name in ['globalStorage','workspaceStorage','History','settings.json','keybindings.json','snippets','profiles','tasks.json']:
            restore(b/'User'/name,user/name)
        for name in ['plans','projects','chats','rules','skills','commands','agents']:
            restore(b/'CursorHome'/name,chome/name)
        state.write_text(json.dumps({'entries':entries,'backup':str(b),'snapshot':str(snapshot)},indent=2))
        print('\nOpen each of these folders in Cursor, then quit Cursor completely:')
        for e in entries: print(e['mac'])
        print('Then run the remap phase. Keep the export intact.')
    else:
        saved=read(state)
        if saved['backup']!=str(b): sys.exit('Backup differs from prepare phase.')
        old=list(folders(b/'User/workspaceStorage')); new=list(folders(user/'workspaceStorage'))
        for e in saved['entries']:
            old_matches=[d for d,u in old if winpath(u)==ntpath.normcase(ntpath.normpath(e['windows']))]
            new_matches=[d for d,u in new if macpath(u)==P(e['mac']).resolve()]
            if len(old_matches)!=1 or len(new_matches)!=1:
                print(f"SKIP {e['name']}: {len(old_matches)} Windows and {len(new_matches)} Mac workspace matches; manual review needed."); continue
            src,dst=old_matches[0],new_matches[0]
            if not (src/'state.vscdb').exists(): print('SKIP missing database:',src); continue
            snap=P(saved['snapshot'])/('remap-'+dst.name+'-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')); copy(dst,snap)
            # Keep Mac workspace.json. Replace the database and all matching sidecars as a set.
            for f in dst.glob('state.vscdb*'):
                if f.is_file(): f.unlink()
            for f in src.glob('state.vscdb*'):
                if f.is_file(): copy(f,dst/f.name)
            print(f"Remapped {e['name']}: {src.name} -> {dst.name}")
        print('Open Cursor and verify chats, plans and transcripts. Unmatched and multi-root workspaces remain in the original export.')
if __name__=='__main__': main()
