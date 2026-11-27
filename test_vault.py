from unittest.mock import patch
import sys,tempfile,pathlib,threading,urllib.request,json,urllib.error,shutil
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));import server as s
with tempfile.TemporaryDirectory() as tmp:
 s.FILE=pathlib.Path(tmp)/'vault.enc'; s.ROOT=pathlib.Path(tmp); srv=s.start(); threading.Thread(target=srv.serve_forever,daemon=True).start(); token=''
 def req(path,data=None,expected=200):
  r=urllib.request.Request('http://'+s.HOST+'/api/'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json','X-Vault-Token':token})
  try: response=urllib.request.urlopen(r); status=response.status; result=json.load(response)
  except urllib.error.HTTPError as e: status=e.code;result=json.load(e)
  assert status==expected,(path,status,result);return result
 assert not req('status')['initialized'];req('state',expected=401)
 a=req('setup',{'password':'StrongTestPassword123!'});token=a['token'];recovery=a['recovery'];req('put',{'label':'Test','username':'u','password':'SecretTest123!','category':'Work'});req('put',{'label':'Test2','password':'SecretTest123!'});state=req('state');assert all(e['duplicate'] and 'password' not in e for e in state['entries']);i=state['entries'][0]['id'];assert req('read',{'id':i})['password']=='SecretTest123!';req('put',{'id':i,'label':'Test','username':'u','password':'SecretTest123!','category':'Work','website':'example.com/login'});assert req('read',{'id':i})['website']=='https://example.com/login';
 with patch.object(s.webbrowser,'open',return_value=True) as launch:
  req('open-website',{'id':i});launch.assert_called_once_with('https://example.com/login',new=2)
  req('open-website',{'id':'missing'},expected=400);assert launch.call_count==1
 for bad in ['javascript:alert(1)','file:///etc/passwd','https://user:pass@example.com','https://example.com:99999','https://exa mple.com']:
  req('put',{'label':'Invalid','password':'test','website':bad},expected=400)
 req('flag',{'id':i,'field':'pinned'});req('delete',{'id':i});req('restore',{'id':i,'group':'deleted'});req('put',{'group':'notes','title':'Note','text':'private note'});req('put',{'group':'totp','title':'OTP','secret':'JBSWY3DPEHPK3PXP'});state=req('state');assert len(req('read',{'group':'totp','id':state['totp'][0]['id']})['code'])==6;assert 'private note' not in s.FILE.read_text() and 'SecretTest123!' not in s.FILE.read_text();backup=req('backup');req('lock',{});req('state',expected=401);token=req('login',{'password':'StrongTestPassword123!'})['token'];req('import',{'backup':backup,'password':'StrongTestPassword123!'});token=req('recover',{'password':recovery,'newPassword':'NewMasterPassword123!'})['token'];assert len(req('state')['entries'])==2;
 with patch.object(s.webbrowser,'open',return_value=True) as launch:
  req('game-launch',{});launch.assert_called_once_with('http://127.0.0.1:8766',new=2);req('state',expected=401);req('game-launch',{},expected=401)
 srv.shutdown();print('PASS: setup, login, authorization, encryption, duplicates, pin, delete/restore, notes, TOTP, backup/restore, recovery')
