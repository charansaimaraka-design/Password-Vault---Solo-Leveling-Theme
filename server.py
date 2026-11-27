import base64, json, os, secrets, time, threading, webbrowser, sys, tempfile, hashlib, hmac, struct
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
ROOT=Path(__file__).resolve().parent; PORT=8765; FILE=ROOT/'vault.enc'; HOST=f'127.0.0.1:{PORT}'
IMG={'.jpg':'image/jpeg','.jpeg':'image/jpeg','.png':'image/png','.webp':'image/webp','.gif':'image/gif'}
lock=threading.RLock(); session=None; last_fail=0
b64=lambda b:base64.urlsafe_b64encode(b).decode(); dec=lambda s:base64.urlsafe_b64decode(s)
def derive(password,salt): return Scrypt(salt=dec(salt),length=32,n=2**15,r=8,p=1).derive(password.encode())
def seal(key,data,aad):
 n=secrets.token_bytes(12); return b64(n+AESGCM(key).encrypt(n,data,aad))
def unseal(key,blob,aad):
 b=dec(blob); return AESGCM(key).decrypt(b[:12],b[12:],aad)
def wrap(key,password,kind):
 salt=b64(secrets.token_bytes(16)); return {'salt':salt,'box':seal(derive(password,salt),key,kind.encode())}
def unwrap(w,password,kind): return unseal(derive(password,w['salt']),w['box'],kind.encode())
def atomic(obj):
 fd,p=tempfile.mkstemp(dir=ROOT,prefix='.vault-');
 try:
  with os.fdopen(fd,'w') as f: json.dump(obj,f); f.flush(); os.fsync(f.fileno())
  os.replace(p,FILE)
 finally:
  if os.path.exists(p): os.unlink(p)
def save(s):
 s['env']['data']=seal(s['key'],json.dumps(s['data']).encode(),b'vault-v1'); atomic(s['env'])
def fresh(): return {'entries':[],'deleted':[],'notes':[],'totp':[],'history':[],'settings':{'idle':5,'clipboard':30,'theme':'blue','wallpaper':'auto','sound':False}}
def activity(d,msg): d['history'].insert(0,{'time':int(time.time()),'message':msg}); del d['history'][200:]
def strength(p):
 import re
 return min(4, int(len(p)>=8)+int(len(p)>=12)+int(len(p)>=16)+int(len(p)>=12 and sum(bool(re.search(x,p)) for x in [r'[a-z]',r'[A-Z]',r'[0-9]',r'[^a-zA-Z0-9]'])>=3)) if p.lower() not in ['password','password123','12345678','qwerty123','admin123'] else 0
def expire():
 global session
 if session and time.monotonic()-session['last']>=session['data']['settings']['idle']*60: session=None
def sweeper():
 while True:
  time.sleep(2)
  with lock: expire()
def code(secret):
 k=base64.b32decode(secret.upper().replace(' ','').rstrip('=')+'='*((-len(secret.replace(' ','').rstrip('=')))%8)); digest=hmac.new(k,struct.pack('>Q',int(time.time())//30),hashlib.sha1).digest(); i=digest[-1]&15; return f'{(struct.unpack(">I",digest[i:i+4])[0]&0x7fffffff)%1000000:06d}'
def normalize_website(value):
 if not isinstance(value,str): raise ValueError('Website URL must be text')
 value=value.strip()
 if not value: return ''
 if any(c.isspace() or ord(c)<32 or ord(c)==127 for c in value) or '\\' in value: raise ValueError('Invalid website URL')
 if '://' not in value:
  if ':' in value.split('/')[0] and not value.split('/')[0].rsplit(':',1)[-1].isdigit(): raise ValueError('Only HTTP and HTTPS website URLs are allowed')
  value='https://'+value
 try:
  u=urlsplit(value); port=u.port
  if u.scheme.lower() not in ('http','https') or not u.hostname or u.username is not None or u.password is not None: raise ValueError()
  if any(c in u.hostname for c in '%<>"') or not u.hostname.strip('.'): raise ValueError()
 except ValueError: raise ValueError('Enter a valid HTTP or HTTPS website URL')
 return value
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a): pass
 def send(self,status,data,ctype='application/json'):
  if ctype=='application/json': data=json.dumps(data).encode()
  self.send_response(status); self.send_header('Content-Type',ctype); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; frame-src 'self'; frame-ancestors 'self'; connect-src 'self'"); self.end_headers(); self.wfile.write(data)
 def do_GET(self): self.route('GET')
 def do_POST(self): self.route('POST')
 def route(self,method):
  global session,last_fail
  if self.headers.get('Host')!=HOST or (self.headers.get('Origin') and self.headers['Origin']!='http://'+HOST): return self.send(403,{'error':'Invalid origin'})
  path=self.path
  try:
   if method=='GET' and path in ('/','/index.html','/app.js','/upgrade.css'):
    name='index.html' if path=='/' else path[1:]; return self.send(200,(ROOT/name).read_bytes(),{'html':'text/html; charset=utf-8','js':'application/javascript','css':'text/css'}[name.rsplit('.',1)[1]])
   if method=='GET' and path=='/api/backgrounds': return self.send(200,sorted(p.name for p in (ROOT/'backgrounds').iterdir() if p.suffix.lower() in IMG))
   if method=='GET' and path.startswith('/bg/'):
    p=ROOT/'backgrounds'/Path(unquote(path[4:])).name
    if p.is_file() and p.suffix.lower() in IMG: return self.send(200,p.read_bytes(),IMG[p.suffix.lower()])
   b={}
   if method=='POST':
    n=int(self.headers.get('Content-Length','0'))
    if not 0<n<=20_000_000 or self.headers.get('Content-Type','').split(';')[0]!='application/json': return self.send(400,{'error':'Invalid request'})
    b=json.loads(self.rfile.read(n))
   with lock:
    expire()
    if path=='/api/status': return self.send(200,{'initialized':FILE.exists()})
    if path in ['/api/setup','/api/login','/api/recover'] and method=='POST':
     if time.monotonic()-last_fail<2: return self.send(429,{'error':'Retry after two seconds'})
     p=str(b.get('password','')); recovery=None
     try:
      if path=='/api/setup':
       if FILE.exists() or len(p)<12: raise ValueError('Use a master password of at least 12 characters; setup is one-time.')
       key=secrets.token_bytes(32); recovery=secrets.token_urlsafe(32); env={'version':1,'master':wrap(key,p,'master'),'recovery':wrap(key,recovery,'recovery')}; d=fresh()
       old=ROOT/'passwords.txt'
       if old.exists():
        for line in old.read_text(encoding='utf-8').splitlines():
         x=line.split('\t');
         if len(x)==3: d['entries'].append(dict(zip(('label','username','password'),x),id=secrets.token_hex(12),category='Other',website='',favorite=False,pinned=False))
      else:
       env=json.loads(FILE.read_text()); kind='master' if path=='/api/login' else 'recovery'; key=unwrap(env[kind],p,kind); d=json.loads(unseal(key,env['data'],b'vault-v1'))
       if kind=='recovery':
        new=str(b.get('newPassword',''))
        if len(new)<12: raise ValueError('New master password must be at least 12 characters')
        recovery=secrets.token_urlsafe(32); env['master']=wrap(key,new,'master'); env['recovery']=wrap(key,recovery,'recovery')
      s={'key':key,'env':env,'data':d,'token':secrets.token_urlsafe(32),'last':time.monotonic()}; activity(d,'Vault unlocked'); save(s); session=s
      if path=='/api/setup' and old.exists(): old.unlink()
      return self.send(200,{'token':s['token'],'recovery':recovery})
     except Exception as e:
      last_fail=time.monotonic(); return self.send(400,{'error':str(e) if isinstance(e,ValueError) and str(e) else 'Unlock failed'})
    if not session or not secrets.compare_digest(self.headers.get('X-Vault-Token',''),session['token']): return self.send(401,{'error':'Vault locked'})
    s=session; d=s['data']
    if path=='/api/game-launch' and method=='POST':
     session=None
     from game_server import HOST as GAME_HOST
     return self.send(200,{'ok':webbrowser.open('http://'+GAME_HOST,new=2)})
    if path=='/api/lock': session=None; return self.send(200,{'ok':True})
    if path=='/api/ping': return self.send(200,{'ok':True})
    if path=='/api/touch': s['last']=time.monotonic(); return self.send(200,{'ok':True})
    if path=='/api/state':
     counts={}
     for e in d['entries']: counts[e['password']]=counts.get(e['password'],0)+1
     entries=[dict({k:v for k,v in e.items() if k!='password'},weak=strength(e['password'])<3,duplicate=counts[e['password']]>1) for e in d['entries']]
     return self.send(200,dict(d,entries=entries,deleted=[{k:v for k,v in e.items() if k!='password'} for e in d['deleted']],notes=[{'id':e['id'],'title':e['title']} for e in d['notes']],totp=[{'id':e['id'],'title':e['title']} for e in d['totp']]))
    if path=='/api/backup': return self.send(200,s['env'])
    if method!='POST': return self.send(404,{'error':'Not found'})
    s['last']=time.monotonic(); action=path.split('/')[-1]; ident=b.get('id'); group=b.get('group','entries')
    if group not in ('entries','deleted','notes','totp'): raise ValueError('Invalid group')
    arr=d[group]; item=next((e for e in arr if e['id']==ident),None)
    if action=='open-website':
     if group!='entries' or not item: raise ValueError('Account not found')
     url=normalize_website(item.get('website',''))
     if not url: raise ValueError('No website URL saved')
     if not webbrowser.open(url,new=2): raise ValueError('Could not open the default browser')
     return self.send(200,{'ok':True})
    if action=='read':
     if not item or group=='deleted': raise ValueError('Not found')
     return self.send(200,{'code':code(item['secret'])} if group=='totp' else item)
    if action=='put':
     keys={'entries':['label','username','password','category','website','favorite','pinned'],'notes':['title','text'],'totp':['title','secret']}[group]
     v={k:b.get(k,False if k in ('favorite','pinned') else '') for k in keys}; v['id']=ident if item else secrets.token_hex(12)
     if group=='entries' and (not v['label'] or not v['password']): raise ValueError('Label and password required')
     if group=='entries': v['website']=normalize_website(v['website'])
     if group=='totp': code(v['secret'])
     if item: arr[arr.index(item)]=v
     else: arr.append(v)
    elif action=='flag' and item and group=='entries':
     field=b.get('field');
     if field not in ('favorite','pinned'): raise ValueError('Invalid flag')
     item[field]=not item.get(field,False)
    elif action=='delete' and item:
     arr.remove(item)
     if group=='entries': item['deletedAt']=int(time.time()); d['deleted'].append(item)
    elif action=='restore' and item and group=='deleted': arr.remove(item); item.pop('deletedAt',None); d['entries'].append(item)
    elif action=='settings':
     v=b['settings']; d['settings']={'idle':max(1,min(120,int(v['idle']))),'clipboard':max(5,min(120,int(v['clipboard']))),'theme':v['theme'] if v['theme'] in ('blue','purple','red') else 'blue','wallpaper':str(v['wallpaper']),'sound':bool(v['sound'])}
    elif action=='import':
     env=b['backup']; key=unwrap(env['master'],b['password'],'master'); restored=json.loads(unseal(key,env['data'],b'vault-v1')); assert env['version']==1 and all(k in restored for k in fresh()); atomic(env); session=None; return self.send(200,{'ok':True})
    else: raise ValueError('Invalid action or item')
    activity(d,action+' '+group); save(s); return self.send(200,{'ok':True})
  except Exception as e: return self.send(400,{'error':str(e) if isinstance(e,ValueError) and str(e) else 'Request failed'})
def start():
 server=ThreadingHTTPServer(('127.0.0.1',PORT),Handler); threading.Thread(target=sweeper,daemon=True).start(); return server
if __name__=='__main__':
 from game_server import start_game
 game_server=start_game(); server=start(); threading.Timer(.5,lambda:webbrowser.open('http://'+HOST)).start(); server.serve_forever()
