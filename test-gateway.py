"""Exercise actual Unix socket server, mismatched gateway Host and authenticated browser token."""
import os, json, tempfile, subprocess, socket, http.client, time, pathlib
root=pathlib.Path(__file__).resolve().parent
class UnixHTTP(http.client.HTTPConnection):
    def __init__(self, path): super().__init__('127.0.0.1'); self.path=path
    def connect(self): self.sock=socket.socket(socket.AF_UNIX); self.sock.connect(self.path)
with tempfile.TemporaryDirectory() as tmp:
    dest=pathlib.Path(tmp)/'app'; dest.mkdir(); data=pathlib.Path(tmp)/'data'; data.mkdir()
    sock=str(dest/'app.sock'); env={**os.environ,'TRIM_APPDEST':str(dest),'TRIM_PKGVAR':tmp,'TRIM_DATA_SHARE_PATHS':str(data)}
    def start(src):
        p=subprocess.Popen(['node',str(src/'app/server/server.js')],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for _ in range(100):
            if os.path.exists(sock): break
            time.sleep(.05)
        return p
    def stop(p): p.terminate(); p.wait(timeout=5); os.path.exists(sock) and os.unlink(sock)
    def req(path,method='GET',body=None,uid='gateway-user',origin='https://nas.example:5667',token=None,ctype='application/json'):
        conn=UnixHTTP(sock); headers={'Host':'127.0.0.1','Origin':origin,'Sec-Fetch-Site':'cross-site','Content-Type':ctype}
        if uid is not None: headers['X-Trim-Userid']=uid
        if body is not None and token is not None: body={**body,'_csrf':token}
        conn.request(method,'/app/feilefinance/api/'+path,None if body is None else json.dumps(body).encode(),headers)
        r=conn.getresponse(); obj=json.loads(r.read()); h=dict(r.getheaders()); conn.close(); return r.status,obj,h
    # Seed data with previous version to verify in-place compatibility.
    old=pathlib.Path(os.environ['FEILE_BASELINE']); p=start(old)
    try:
        code,s,_=req('state'); assert code==200
        cat=next(c for c in s['categories'] if c['name']=='静电膜'); acc=s['accounts'][0]
        # Same Host accepted by old version; use its normal local request metadata.
        c=UnixHTTP(sock); b={'flowType':'expense','amount':6480,'categoryId':cat['id'],'accountId':acc['id'],'date':s['date'],'quantity':'5000','quantityUnit':'个'}
        c.request('POST','/app/feilefinance/api/entries',json.dumps({**b,'_csrf':s['csrfToken']}),{'Host':'127.0.0.1','Content-Type':'application/json','X-Trim-Userid':'gateway-user'}); r=c.getresponse(); assert r.status==200,r.read(); oldrow=json.loads(r.read()) if False else None; c.close()
        status,_,_=req('categories','POST',{'type':'expense','name':'旧版重现'}); assert status==403
        print('PASS baseline gateway rejects missing CSRF')
    finally: stop(p)
    p=start(root)
    try:
        status,s,h=req('state'); assert status==200 and 'Access-Control-Allow-Origin' not in h and h.get('Cache-Control')=='no-store'; t=s['csrfToken']; assert len(t)==64
        status,rows,_=req('entries'); assert status==200 and len(rows)==1 and rows[0]['amount']==6480 and rows[0]['quantity']=='5000'; print('PASS V1.0.2 database retained after upgrade')
        parent=next(c['id'] for c in s['categories'] if c['name']=='手表货款'); b={'type':'expense','name':'歌迪','parentId':parent}
        status,row,_=req('categories','POST',b,token=t); assert status==200 and row['name']=='歌迪'; print('PASS gateway rewritten Host + cross-site metadata + valid token: category saved')
        for bad in [None,'0'*64]:
            status,_,_=req('categories','POST',{**b,'name':'非法请求'},token=bad); assert status==403
        assert req('categories','POST',{**b,'name':'非法请求'},token=t,uid='other-user')[0]==403
        assert req('categories','POST',{**b,'name':'非法请求'},token=t,uid=None)[0]==401
        assert req('categories','POST',{**b,'name':'非法请求'},token=t,ctype='text/plain')[0]==415
        assert not any(c['name']=='非法请求' for c in req('state')[1]['categories']); print('PASS missing/invalid CSRF token, unauthenticated, wrong user, and non-JSON blocked')
        assert req('categories/'+row['id'],'PUT',{'name':'歌迪厂家'},token=t)[0]==200
        assert req('categories/'+row['id'],'DELETE',{},token=t)[0]==200; print('PASS gateway edit/delete with token')
    finally: stop(p)
    p=start(root)
    try:
        assert req('categories','POST',b,token=t)[0]==403; print('PASS stale CSRF token after service restart rejected')
    finally: stop(p)
