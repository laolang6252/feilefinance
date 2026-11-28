import json, urllib.request, urllib.error, time, sys
base='http://127.0.0.1:18097/api/'
csrf=None
def req(p,b=None,m=None,base=base,headers=None,err=None):
    if b is not None and base==globals()['base'] and csrf: b={**b,'_csrf':csrf}
    r=urllib.request.Request(base+p,data=None if b is None else json.dumps(b).encode(),method=m,headers={'Content-Type':'application/json',**(headers or {})})
    try:
        with urllib.request.urlopen(r,timeout=4) as f: raw=f.read(); assert err is None; return json.loads(raw) if 'json' in f.headers.get('Content-Type','') else raw
    except urllib.error.HTTPError as e:
        if err==e.code:return json.loads(e.read())
        raise AssertionError(f'{e.code}: {e.read()}') from e
s=req('state');csrf=s['csrfToken'];a=s['accounts'][0]['id'];p=next(c['id'] for c in s['categories'] if c['name']=='辅料采购');c=next(c['id'] for c in s['categories'] if c['name']=='静电膜');pay=next(c['id'] for c in s['categories'] if c['name']=='科淇欧');date=s['date']
assert not any(c['name']=='餐饮' for c in s['categories']);print('PASS default categories')
new=req('categories',{'type':'expense','name':'试验分类','businessMode':'purchase'});kids=[req('categories',{'type':'expense','name':f'辅料{i}','parentId':new['id']}) for i in range(25)];assert len([c for c in req('state')['categories'] if c['parent_id']==new['id']])==25;print('PASS 25 child categories')
req('categories',{'type':'expense','name':'辅料0','parentId':new['id']},err=409);req('categories/'+kids[0]['id'],{'name':'自定义辅料','sort':1},'PUT');print('PASS duplicate rejection and rename')
b={'flowType':'expense','amount':6480,'categoryId':c,'accountId':a,'date':date,'quantity':'5000','quantityUnit':'个'};r=req('entries',b);assert r['unitPrice']=='0.012960';print('PASS purchase precision')
r=req('entries/'+r['id'],{**b,'amount':6500},'PUT');assert r['unitPrice']=='0.013000';print('PASS edit and unit price recalculation')
req('categories/'+c,{},'DELETE',err=409);print('PASS history protection')
payment=req('entries',{'flowType':'expense','amount':2000000,'categoryId':pay,'accountId':a,'date':date,'paymentKind':'尾款'});assert payment['payment_kind']=='尾款';print('PASS supplier payment')
req('entries/'+r['id'],{},'DELETE');assert len(req('trash'))==1;req('restore',{'id':r['id']});assert len(req('trash'))==0;print('PASS soft delete and restore')
assert req('summary?from='+date+'&to='+date)['expense']==2006500;assert len(req('entries?category='+p))==1;print('PASS date and category statistics')
assert req('backup').startswith(b'SQLite format 3');assert '静电膜' in req('export').decode('utf-8-sig');print('PASS backup and CSV export')
# actual MCP HTTP JSON-RPC endpoint with authentication and request replay
m=req('mcp',{'host':'127.0.0.1','port':38907,'enabled':True},'PUT');time.sleep(.2)
assert req('mcp')['status']=='运行中';mcp='http://127.0.0.1:38907/';h={'Authorization':'Bearer '+m['token']}
def rpc(method,params=None,headers=h,err=None):return req('mcp',{'jsonrpc':'2.0','id':1,'method':method,'params':params or {}},base=mcp,headers=headers,err=err)
rpc('tools/list',headers={},err=401);assert rpc('initialize')['result']['serverInfo']['name']=='feilefinance';assert len(rpc('tools/list')['result']['tools'])==9;print('PASS MCP authentication and discovery')
args={'amount':1000,'category':'辅料采购 > 擦表布','quantity':'5000','quantity_unit':'个','request_id':'test-once','confirm':True};x=rpc('tools/call',{'name':'add_expense','arguments':args});assert not x['result'].get('isError'),x; y=rpc('tools/call',{'name':'add_expense','arguments':args});assert json.loads(y['result']['content'][0]['text'])['duplicate'];z=rpc('tools/call',{'name':'add_expense','arguments':{**args,'amount':2000}});assert z['result']['isError'];print('PASS MCP add, idempotency and conflict rejection')
z=rpc('tools/call',{'name':'business_summary','arguments':{'start_date':date,'end_date':date,'category':'辅料采购'}});assert not z['result'].get('isError');assert json.loads(z['result']['content'][0]['text'])['expense']==106500;print('PASS MCP query summary')
req('mcp',{'host':'127.0.0.1','port':38907,'enabled':False},'PUT');print('ALL 13 checks passed')
