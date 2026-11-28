"""Simulate an fnOS lifecycle upgrade from the shipped V1.0.1 FPK. No real NAS required."""
import tempfile, pathlib, os, subprocess, tarfile, json, http.client, socket, sys
root=pathlib.Path(__file__).resolve().parent
old=pathlib.Path(sys.argv[1]);new=pathlib.Path(sys.argv[2])
version=json.loads((root/'app/server/runtime.json').read_bytes())['version']
class UnixHTTP(http.client.HTTPConnection):
 def __init__(self,p):super().__init__('localhost');self.p=p
 def connect(self):self.sock=socket.socket(socket.AF_UNIX);self.sock.connect(str(self.p))
with tempfile.TemporaryDirectory() as t:
 t=pathlib.Path(t);data=t/'data';data.mkdir();pkg=t/'pkg';pkg.mkdir();app=t/'app';app.mkdir()
 env={**os.environ,'TRIM_APPDEST':str(app),'TRIM_PKGVAR':str(pkg),'TRIM_DATA_SHARE_PATHS':str(data),'TRIM_TEMP_LOGFILE':str(t/'error')}
 def extract(f,outer):
  outer.mkdir();subprocess.run(['tar','xzf',str(f),'-C',str(outer)],check=True);subprocess.run(['tar','xzf',str(outer/'app.tgz'),'-C',str(app)],check=True)
 def cmd(outer,action):subprocess.run(['bash',str(outer/'cmd/main'),action],env=env,check=True)
 def req(p,m='GET',b=None,csrf=None):
  c=UnixHTTP(app/'app.sock');h={'X-Trim-Userid':'tester','Content-Type':'application/json'}
  if b is not None and csrf:b={**b,'_csrf':csrf}
  c.request(m,'/app/feilefinance/api/'+p,None if b is None else json.dumps(b).encode(),h);r=c.getresponse();d=json.loads(r.read());c.close();assert r.status==200,(r.status,d);return d
 a=t/'old';extract(old,a);cmd(a,'start')
 try:
  s=req('state');token=s['csrfToken'];cat=next(c for c in s['categories'] if c['name']=='静电膜');r=req('entries','POST',{'flowType':'expense','amount':6480,'categoryId':cat['id'],'accountId':s['accounts'][0]['id'],'date':s['date'],'quantity':'5000','quantityUnit':'个'},token);mcp=req('mcp');parent=next(c for c in s['categories'] if c['name']=='手表货款');c=req('categories','POST',{'type':'expense','name':'歌迪','parentId':parent['id']},token)
 finally:cmd(a,'stop')
 b=t/'new';b.mkdir()
 with tarfile.open(new) as bundle:
  bundle.extractall(b,filter='data')
 subprocess.run(['bash',str(b/'cmd/upgrade_init')],env=env,check=True)
 import sqlite3
 snapshots=list((data/'update-backups').glob('native-before-*.db'))
 assert len(snapshots)==1
 with sqlite3.connect(snapshots[0]) as snapshot:
  assert snapshot.execute('PRAGMA quick_check').fetchone()==('ok',)
  assert snapshot.execute('SELECT id FROM entry').fetchone()==(r['id'],)
 subprocess.run(['tar','xzf',str(b/'app.tgz'),'-C',str(app)],check=True)
 cmd(b,'start')
 try:
  s=req('state');assert s['version']==version;assert any(x['id']==c['id'] for x in s['categories']);assert req('entries')[0]['id']==r['id'];assert req('mcp')['token']==mcp['token'];assert req('update/status')['canInstall'];print('PASS V1.0.2 FPK → candidate FPK lifecycle, old category, entry, MCP token retained')
 finally:cmd(b,'stop')
