#!/usr/bin/python3
"""Local-only Finder image contact sheet. SVG bytes are rendered directly by the browser."""
import argparse
import datetime
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import re
import secrets
import select
import shutil
import struct
import subprocess
import sys
import threading
import time
from urllib.parse import unquote, urlparse

BASE=Path(__file__).resolve().parent
DATA=Path(os.environ.get('IMAGE_REVIEW_DATA_DIR',str(Path.home()/'Library/Application Support/KeyboardMaestroTools/image_review'))).expanduser()
SUPPORTED={'.png','.jpg','.jpeg','.svg','.gif','.webp','.avif','.bmp','.ico','.apng'}
MIME={'.svg':'image/svg+xml','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.gif':'image/gif','.webp':'image/webp','.avif':'image/avif','.bmp':'image/bmp','.ico':'image/x-icon','.apng':'image/apng'}

def atomic_json(p,value):
    temp=p.with_suffix(p.suffix+'.tmp')
    with temp.open('w',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2)
    temp.chmod(0o600);os.replace(temp,p)

def notify(message):
    script='on run argv\ndisplay notification (item 1 of argv) with title "이미지 바둑판 검수"\nend run'
    try:subprocess.run(['/usr/bin/osascript','-e',script,message],capture_output=True,timeout=10)
    except (OSError,subprocess.TimeoutExpired):pass

def finder_selection():
    script='var finder=Application("Finder"); JSON.stringify(finder.selection().map(function(x){return x.url();}));'
    p=subprocess.run(['/usr/bin/osascript','-l','JavaScript','-e',script],capture_output=True,text=True,timeout=20)
    if p.returncode:raise RuntimeError('Finder 선택 항목을 읽지 못했습니다. macOS의 Finder 제어 권한을 허용하세요. '+p.stderr.strip())
    values=json.loads(p.stdout)
    return [Path(unquote(urlparse(x).path)) for x in values if urlparse(x).scheme=='file']

def svg_dimensions(p):
    with p.open('rb') as f:text=f.read(256*1024).decode('utf-8',errors='replace')
    match=re.search(r'<(?:[\w-]+:)?svg\b([^>]*)>',text,re.I|re.S)
    if not match:return None,None
    attrs={k.lower():v for k,_,v in re.findall(r'([\w:.-]+)\s*=\s*([\'"])(.*?)\2',match[1],re.S)}
    viewbox=re.split(r'[\s,]+',attrs.get('viewbox','').strip())
    ratio=None
    if len(viewbox)==4:
        try:
            vw,vh=float(viewbox[2]),float(viewbox[3]);ratio=vw/vh if vw>0 and vh>0 else None
        except ValueError:pass
    def pixels(s):
        m=re.fullmatch(r'\s*(\d+(?:\.\d*)?|\.\d+)\s*(px|pt|pc|mm|cm|in)?\s*',s or '')
        return float(m[1])*{'px':1,'pt':96/72,'pc':16,'mm':96/25.4,'cm':96/2.54,'in':96,None:1}[m[2]] if m else None
    w,h=pixels(attrs.get('width')),pixels(attrs.get('height'))
    if w and not h and ratio:h=w/ratio
    if h and not w and ratio:w=h*ratio
    if not w and not h and ratio:w,h=vw,vh
    return (round(w,2) if w else None),(round(h,2) if h else None)

def dimensions(p):
    if p.suffix.lower()=='.svg':return svg_dimensions(p)
    try:
        from PIL import Image
        with Image.open(p) as image:return image.size
    except (ImportError,OSError,ValueError):pass
    # Core formats still expose dimensions on a clean Mac without Pillow.
    try:
        with p.open('rb') as f:
            head=f.read(32)
            if head.startswith(b'\x89PNG\r\n\x1a\n') and len(head)>=24:return struct.unpack('>II',head[16:24])
            if head[:6] in (b'GIF87a',b'GIF89a') and len(head)>=10:return struct.unpack('<HH',head[6:10])
            if head[:2]==b'BM' and len(head)>=26:
                width,height=struct.unpack('<ii',head[18:26]);return abs(width),abs(height)
            if head[:2]==b'\xff\xd8':
                f.seek(2)
                while True:
                    byte=f.read(1)
                    if not byte:return None,None
                    if byte!=b'\xff':continue
                    while byte==b'\xff':byte=f.read(1)
                    if not byte:return None,None
                    marker=byte[0]
                    if marker in (0xd8,0xd9) or 0xd0<=marker<=0xd7:continue
                    length=f.read(2)
                    if len(length)!=2:return None,None
                    length=int.from_bytes(length,'big')
                    if marker in (0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf):
                        body=f.read(5)
                        return (int.from_bytes(body[3:5],'big'),int.from_bytes(body[1:3],'big')) if len(body)==5 else (None,None)
                    if length<2:return None,None
                    f.seek(length-2,1)
    except (OSError,ValueError,struct.error):pass
    return None,None

def build_manifest(paths):
    seen=set();items=[];skipped=[]
    for value in paths:
        p=Path(value).expanduser().absolute()
        if str(p) in seen:continue
        seen.add(str(p))
        if p.suffix.lower() not in SUPPORTED or not p.is_file():skipped.append(str(p));continue
        try:
            stat=p.stat();width,height=dimensions(p)
            identity=hashlib.sha256((str(p)+'\0'+str(stat.st_size)+'\0'+str(stat.st_mtime_ns)).encode()).hexdigest()[:24]
            items.append({'id':identity,'name':p.name,'path':str(p),'bytes':stat.st_size,'mtime':stat.st_mtime,'mtime_ns':stat.st_mtime_ns,'width':width,'height':height,'extension':p.suffix.lower().lstrip('.')})
        except (OSError,ValueError) as error:skipped.append(f'{p}: {error}')
    if not items:raise RuntimeError('선택한 이미지가 없습니다. Finder에서 PNG·JPG·SVG 등의 파일을 선택하고 ⌃⌥⌘I를 누르세요.')
    fingerprint=hashlib.sha256('\n'.join(sorted(x['id'] for x in items)).encode()).hexdigest()
    return {'createdAt':datetime.datetime.now().isoformat(),'fingerprint':fingerprint,'items':items,'skipped':skipped}

def serve(manifest_path):
    manifest=json.loads(Path(manifest_path).read_text());items={x['id']:x for x in manifest['items']}
    secret=secrets.token_urlsafe(24);prefix='/'+secret
    state_dir=DATA/'state';state_dir.mkdir(parents=True,exist_ok=True,mode=0o700)
    state_path=state_dir/(manifest['fingerprint']+'.json')
    try:checked=set(json.loads(state_path.read_text()).get('checked',[]))&items.keys()
    except (FileNotFoundError,json.JSONDecodeError):checked=set()
    state_lock=threading.Lock();last_activity=[time.monotonic()];stop=threading.Event()
    template=(BASE/'image_review.html').read_text()
    # The generated HTML contains no remote resources and never embeds SVG markup.
    def page_html():
        with state_lock:current_checks=list(checked)
        return template.replace('__REVIEW_CONFIG__',json.dumps({'base':prefix,'token':secret,'items':manifest['items'],'skipped':len(manifest['skipped']),'checked':current_checks},ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026'))
    (Path(manifest_path).parent/'index.html').write_text(page_html())

    class Handler(BaseHTTPRequestHandler):
        protocol_version='HTTP/1.1'
        def log_message(self,fmt,*args):
            with (Path(manifest_path).parent/'server.log').open('a') as f:f.write(datetime.datetime.now().isoformat()+' '+fmt%args+'\n')
        def valid(self):
            if self.headers.get('Host')!=f'127.0.0.1:{self.server.server_port}':return False
            return urlparse(self.path).path.startswith(prefix+'/')
        def send(self,status,data,mime='application/json; charset=utf-8',extra=None):
            self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer')
            if self.close_connection:self.send_header('Connection','close')
            for k,v in (extra or {}).items():self.send_header(k,v)
            self.end_headers()
            try:self.wfile.write(data)
            except (BrokenPipeError,ConnectionResetError):pass
        def json(self,status,value):self.send(status,json.dumps(value,ensure_ascii=False).encode())
        def do_GET(self):
            if not self.valid():self.json(404,{'error':'Not found'});return
            last_activity[0]=time.monotonic();route=urlparse(self.path).path[len(prefix):]
            if route=='/':
                csp="default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
                self.send(200,page_html().encode(),'text/html; charset=utf-8',{'Content-Security-Policy':csp});return
            if route.startswith('/image/'):
                identity=route.removeprefix('/image/');item=items.get(identity)
                if not item:self.json(404,{'error':'Unknown image'});return
                try:
                    p=Path(item['path']);stat=p.stat()
                    if stat.st_size!=item['bytes'] or stat.st_mtime_ns!=item['mtime_ns']:
                        self.json(409,{'error':'파일이 검수 시작 후 변경되었습니다. Finder에서 다시 열어 주세요.'});return
                    with p.open('rb') as file:
                        self.send_response(200);self.send_header('Content-Type',MIME.get(p.suffix.lower(),'application/octet-stream'));self.send_header('Content-Length',str(stat.st_size));self.send_header('X-Content-Type-Options','nosniff');self.send_header('Cache-Control','private, max-age=3600');self.send_header('Content-Security-Policy',"default-src 'none'; img-src data:; font-src data:; style-src 'unsafe-inline'; sandbox");self.end_headers()
                        shutil.copyfileobj(file,self.wfile,1024*1024)
                except (BrokenPipeError,ConnectionResetError):pass
                except OSError:self.json(404,{'error':'원본 파일을 읽지 못했습니다.'})
                return
            if route=='/api/health':self.json(200,{'images':len(items),'checked':len(checked)});return
            self.json(404,{'error':'Not found'})
        def do_POST(self):
            if not self.valid() or self.headers.get('X-Review-Token')!=secret:self.close_connection=True;self.json(403,{'error':'Forbidden'});return
            expected=f'http://127.0.0.1:{self.server.server_port}'
            if self.headers.get('Origin') not in (None,expected):self.close_connection=True;self.json(403,{'error':'Origin mismatch'});return
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=1024*1024:raise ValueError('invalid request size')
                data=json.loads(self.rfile.read(size));identity=data.get('id')
            except (ValueError,json.JSONDecodeError):self.close_connection=True;self.json(400,{'error':'Invalid JSON'});return
            route=urlparse(self.path).path[len(prefix):];last_activity[0]=time.monotonic()
            if route=='/api/checks':
                identities=data.get('ids');value=data.get('checked')
                if not isinstance(identities,list) or not identities or len(identities)>len(items) or not isinstance(value,bool) or any(not isinstance(x,str) or x not in items for x in identities):
                    self.json(400,{'error':'Invalid image selection'});return
                with state_lock:
                    if value:checked.update(identities)
                    else:checked.difference_update(identities)
                    atomic_json(state_path,{'checked':sorted(checked),'updatedAt':datetime.datetime.now().isoformat()})
                self.json(200,{'ok':True,'count':len(set(identities))});return
            if route=='/api/check':
                if identity not in items or not isinstance(data.get('checked'),bool):self.json(400,{'error':'Unknown image'});return
                with state_lock:
                    if data['checked']:checked.add(identity)
                    else:checked.discard(identity)
                    atomic_json(state_path,{'checked':sorted(checked),'updatedAt':datetime.datetime.now().isoformat()})
                self.json(200,{'ok':True});return
            if route=='/api/reveal':
                if identity not in items:self.json(400,{'error':'Unknown image'});return
                script='on run argv\ntell application "Finder"\nreveal POSIX file (item 1 of argv)\nactivate\nend tell\nend run'
                try:
                    p=subprocess.run(['/usr/bin/osascript','-e',script,items[identity]['path']],capture_output=True,text=True,timeout=15)
                    if p.returncode:raise RuntimeError(p.stderr.strip())
                    self.json(200,{'ok':True})
                except (OSError,RuntimeError,subprocess.TimeoutExpired):self.json(500,{'error':'Finder에서 파일을 열지 못했습니다. Finder 제어 권한을 확인하세요.'})
                return
            if route=='/api/stop':self.json(200,{'ok':True});stop.set();return
            self.json(404,{'error':'Not found'})

    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);server.daemon_threads=True;server.timeout=1
    url=f'http://127.0.0.1:{server.server_port}{prefix}/'
    atomic_json(Path(manifest_path).parent/'session.json',{'url':url,'pid':os.getpid(),'count':len(items),'state':str(state_path),'createdAt':manifest['createdAt']})
    print(json.dumps({'url':url,'count':len(items),'skipped':len(manifest['skipped'])}),flush=True)
    try:
        while not stop.is_set() and time.monotonic()-last_activity[0]<6*60*60:server.handle_request()
    finally:server.server_close()

def launch(paths,no_open=False):
    DATA.mkdir(parents=True,exist_ok=True,mode=0o700)
    manifest=build_manifest(paths)
    session=DATA/'sessions'/(datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+secrets.token_hex(3));session.mkdir(parents=True,mode=0o700)
    file=session/'manifest.json';atomic_json(file,manifest)
    log=(session/'errors.log').open('ab')
    child=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--serve',str(file)],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=log,start_new_session=True)
    ready,_,_=select.select([child.stdout],[],[],20)
    if not ready:
        child.terminate();raise RuntimeError('검수 페이지 시작 시간이 초과되었습니다. '+str(session/'errors.log'))
    line=child.stdout.readline()
    if not line:raise RuntimeError('검수 서버가 시작되지 않았습니다. '+(session/'errors.log').read_text()[-500:])
    status=json.loads(line);child.stdout.close();log.close()
    if not no_open:subprocess.run(['/usr/bin/open',status['url']],check=True)
    print(json.dumps({**status,'session':str(session)},ensure_ascii=False))
    return status

def main():
    p=argparse.ArgumentParser();p.add_argument('--serve');p.add_argument('--finder',action='store_true');p.add_argument('--no-open',action='store_true');p.add_argument('files',nargs='*');args=p.parse_args()
    if args.serve:serve(args.serve);return
    paths=finder_selection() if args.finder else args.files
    launch(paths,args.no_open)

if __name__=='__main__':
    try:main()
    except Exception as e:
        print(str(e),file=sys.stderr);notify(str(e));raise SystemExit(1)
