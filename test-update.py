"""Simulated GitHub responses, real FPK unpack, Unix gateway, database and supervisor."""
import os,json,subprocess, tempfile,pathlib,shutil,hashlib,time,socket,http.client,sqlite3
root=pathlib.Path(__file__).resolve().parent
candidate=json.loads((root/'app/server/runtime.json').read_bytes())['version']
major,minor,patch=map(int,candidate.split('.'))
broken_version=f'{major}.{minor}.{patch+1}'
class UnixHTTP(http.client.HTTPConnection):
 def __init__(self,p):super().__init__('localhost',timeout=3);self.p=p
 def connect(self):self.sock=socket.socket(socket.AF_UNIX);self.sock.settimeout(3);self.sock.connect(str(self.p))
with tempfile.TemporaryDirectory() as t:
 t=pathlib.Path(t); app=t/'app';shutil.copytree(pathlib.Path(os.environ['FEILE_BASELINE'])/'app',app);pkg=t/'pkg';pkg.mkdir();data=t/'data';data.mkdir();sock=app/'app.sock';fixture=t/'fixture.json'
 def package(version,broken=False):
  src=t/'build';shutil.copytree(root,src,dirs_exist_ok=True);p=src/'manifest';p.write_text(p.read_text().replace('version='+candidate,'version='+version));(src/'app/server/runtime.json').write_text(json.dumps({'protocol':1,'version':version}));
  if broken:(src/'app/server/server.js').write_text('throw Error("test startup failure")');
  subprocess.run(['python',str(src/'build-fpk.py'),'--out-dir',str(t)],check=True);shutil.rmtree(src);return t/f'feilefinance-{version}.fpk'
 def publish(v,broken=False,bad_hash=False):
  fp=package(v,broken);digest=hashlib.sha256(fp.read_bytes()).hexdigest();asset={'name':fp.name,'size':fp.stat().st_size,'digest':'sha256:'+('0'*64 if bad_hash else digest),'browser_download_url':f'https://github.com/laolang6252/feilefinance/releases/download/v{v}/{fp.name}'};fixture.write_text(json.dumps({'release':{'tag_name':'v'+v,'draft':False,'prerelease':False,'body':'fixture','assets':[asset]},'file':str(fp)}));return fp
 mock=t/'mock.cjs';mock.write_text("const fs=require('node:fs');const real=global.fetch;global.fetch=async (url,opts)=>{const u=String(url);if(u.startsWith('https://api.github.com/')||u.startsWith('https://github.com/')){const f=JSON.parse(fs.readFileSync(process.env.FIXTURE));return new Response(u.startsWith('https://api.')?JSON.stringify(f.release):fs.readFileSync(f.file),{status:200});}return real(url,opts);};")
 env={**os.environ,'TRIM_APPDEST':str(app),'TRIM_PKGVAR':str(pkg),'TRIM_DATA_SHARE_PATHS':str(data),'FIXTURE':str(fixture),'NODE_OPTIONS':'--require='+str(mock)}
 log=open(t/'test.log','w+');p=subprocess.Popen(['node',str(app/'server/supervisor.js')],env=env,stdout=log,stderr=log)
 def req(path,method='GET',body=None,csrf=None,expected=200):
  c=UnixHTTP(sock);h={'X-Trim-Userid':'test-user','Content-Type':'application/json'}
  if body is not None and csrf:body={**body,'_csrf':csrf}
  c.request(method,'/app/feilefinance/api/'+path,None if body is None else json.dumps(body).encode(),h);r=c.getresponse();s=r.status;result=json.loads(r.read());c.close();assert s==expected,(s,result);return result
 def until(fn,timeout=25):
  end=time.time()+timeout
  while time.time()<end:
   try:
    x=fn()
    if x:return x
   except (OSError,AssertionError,http.client.HTTPException):pass
   time.sleep(.2)
  raise AssertionError('timeout')
 try:
  s=until(lambda:req('state'));token=s['csrfToken'];cat=next(c for c in s['categories'] if c['name']=='静电膜');acc=s['accounts'][0];r=req('entries','POST',{'flowType':'expense','amount':6480,'categoryId':cat['id'],'accountId':acc['id'],'date':s['date'],'quantity':'5000','quantityUnit':'个'},token);req('mcp','PUT',{'enabled':True,'port':38913,'host':'127.0.0.1'},token);until(lambda:req('mcp')['status']=='运行中');mcp=req('mcp');assert req('mcp/test','POST',{},token)['tools']==9;print('PASS MCP real handshake and tool list')
  publish(candidate,bad_hash=True);assert req('update/check')['available'];req('update/install','POST',{'confirm':True,'version':candidate},token,expected=500);assert req('state')['version']=='1.0.2';print('PASS reject SHA mismatch, original service intact')
  publish(candidate);assert req('update/check')['version']==candidate;res=req('update/install','POST',{'confirm':True,'version':candidate},token);assert res['restarting'];until(lambda:req('state')['version']==candidate);until(lambda:req('update/status')['last']['state']=='success');assert req('entries')[0]['id']==r['id'];assert req('mcp')['token']==mcp['token'];backup=data/'update-backups'/res['backup'];assert backup.exists();con=sqlite3.connect(backup);assert con.execute('select amount from entry').fetchone()[0]==6480;assert con.execute('pragma integrity_check').fetchone()[0]=='ok';con.close();print('PASS real online runtime switch, backup, entries and MCP token retained')
  s=req('state');token=s['csrfToken'];publish(broken_version,broken=True);req('update/install','POST',{'confirm':True,'version':broken_version},token);until(lambda:req('update/status')['last']['state']=='rollback');assert req('state')['version']==candidate and req('entries')[0]['id']==r['id'];print('PASS failed new startup rolls back to previous runtime')
  publish('1.0.2');assert not req('update/check')['available'];print('PASS downgrade blocked')
 finally:
  p.terminate();p.wait(timeout=7);log.seek(0);print(log.read());log.close()
