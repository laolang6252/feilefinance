'use strict';
// FEILE V1.0.0 development module. SQLite amounts remain integer fen.
const MODES = new Set(['normal','purchase','payment']);
const PAYMENTS = new Set(['普通货款','定金','尾款','补款']);
function fail(message, status=400) { const e=new Error(message); e.status=status; e.statusCode=status; throw e; }
function mode(v) { if (!MODES.has(v)) fail('无效记账类型'); return v; }
function text(v, max=64) { if(typeof v !== 'string' || !v.trim() || v.trim().length>max) fail('名称不能为空或超长'); return v.trim(); }
function migrate(db) {
  for(const [table,col,decl] of [['category','business_mode',"TEXT NOT NULL DEFAULT 'normal'"],['category','archived','INTEGER NOT NULL DEFAULT 0'],['entry','quantity','TEXT'],['entry','quantity_unit','TEXT'],['entry','payment_kind','TEXT']]) {
    if(!db.prepare(`PRAGMA table_info(${table})`).all().some(x=>x.name===col)) db.exec(`ALTER TABLE ${table} ADD COLUMN ${col} ${decl}`);
  }
  db.exec(`CREATE TABLE IF NOT EXISTS feile_mcp_requests (user_id TEXT NOT NULL, ledger_id TEXT NOT NULL, request_id TEXT NOT NULL, payload TEXT NOT NULL, entry_id TEXT NOT NULL, PRIMARY KEY(user_id,ledger_id,request_id));
  CREATE TABLE IF NOT EXISTS feile_mcp_audit (id INTEGER PRIMARY KEY, user_id TEXT NOT NULL, ledger_id TEXT NOT NULL, action TEXT NOT NULL, entry_id TEXT NOT NULL, snapshot TEXT NOT NULL, created_at TEXT NOT NULL);`);
}
function lookup(db,id) { return id ? db.prepare('SELECT * FROM category WHERE id=?').get(id) : null; }
function effective(db,id) { const c=lookup(db,id); if(!c)return null; const p=c.parent_id?lookup(db,c.parent_id):c; return p?{...c,business_mode:p.business_mode,archived:!!(c.archived||p.archived)}:null; }
function validateCategory(db, type, name, parentId, id) {
  if(!['expense','income'].includes(type)) fail('分类类型错误');
  if(parentId) {const p=lookup(db,parentId); if(!p||p.parent_id||p.type!==type||p.archived||p.id===id)fail('请选择有效的同类型一级分类');}
  if(db.prepare('SELECT id FROM category WHERE type=? AND parent_id IS ? AND name=? AND id<>?').get(type,parentId||null,name,id||''))fail('同级分类名称重复',409);
}
function addCategory(db,body,id,now){
  const name=text(body.name), type=body.type, parentId=body.parentId||null;
  validateCategory(db,type,name,parentId,null);
  const m=parentId?'normal':mode(body.businessMode||'normal');
  const sort=db.prepare('SELECT COALESCE(MAX(sort),-1)+1 AS n FROM category WHERE type=? AND parent_id IS ?').get(type,parentId).n;
  db.prepare('INSERT INTO category(id,type,parent_id,name,icon,is_default,sort,created_at,business_mode) VALUES(?,?,?,?,?,0,?,?,?)').run(id,type,parentId,name,body.icon||null,sort,now,m);
  return lookup(db,id);
}
function updateCategory(db,id,body){
  const c=lookup(db,id); if(!c)fail('分类不存在',404);
  const name=body.name===undefined?c.name:text(body.name), parentId=body.parentId===undefined?c.parent_id:(body.parentId||null);
  if(!!parentId!==!!c.parent_id)fail('一级和二级分类不能互相转换');
  validateCategory(db,c.type,name,parentId,id);
  const m=c.parent_id?'normal':mode(body.businessMode===undefined?c.business_mode:body.businessMode);
  // Prevent changing historical quantity/payment semantics. Rename/move within same type remains allowed.
  const oldMode=effective(db,id)?.business_mode, newMode=parentId?effective(db,parentId)?.business_mode:m;
  if(oldMode!==newMode&&db.prepare('SELECT 1 FROM entry WHERE category_id=? OR category_id IN (SELECT id FROM category WHERE parent_id=?) LIMIT 1').get(id,id))fail('已有流水，不能改变该分类的记账类型');
  const sort=body.sort===undefined?c.sort:Number(body.sort); if(!Number.isSafeInteger(sort))fail('排序值必须为整数');
  const archived=body.archived===undefined?c.archived:(body.archived?1:0);
  db.prepare('UPDATE category SET name=?,parent_id=?,icon=?,business_mode=?,sort=?,archived=?,is_frequent=? WHERE id=?').run(name,parentId,body.icon===undefined?c.icon:(body.icon||null),m,sort,archived,body.is_frequent===undefined?c.is_frequent:(body.is_frequent?1:0),id);
  return lookup(db,id);
}
function deleteCategory(db,id){
  const c=lookup(db,id);if(!c)fail('分类不存在',404);
  if(db.prepare('SELECT 1 FROM category WHERE parent_id=? LIMIT 1').get(id))fail('请先移动或删除子分类',409);
  for(const {name} of db.prepare("SELECT name FROM sqlite_master WHERE type='table'").all()){
    if(!/^[a-zA-Z_][a-zA-Z0-9_]*$/.test(name))continue;
    if(db.prepare(`PRAGMA table_info(${name})`).all().some(x=>x.name==='category_id')&&db.prepare(`SELECT 1 FROM ${name} WHERE category_id=? LIMIT 1`).get(id))fail('该分类已被历史数据引用，请停用而非删除',409);
  }
  db.prepare('DELETE FROM category WHERE id=?').run(id);return {ok:true};
}
function categoryId(db,name,type){
  if(!name)return null;
  const parts=String(name).split(/\s*>\s*/);if(parts.length>2)fail('只支持两级分类');
  const rows=parts.length===2?db.prepare('SELECT c.id FROM category c JOIN category p ON p.id=c.parent_id WHERE p.name=? AND c.name=? AND c.type=? AND c.archived=0 AND p.archived=0').all(parts[0].trim(),parts[1].trim(),type):db.prepare('SELECT c.id FROM category c LEFT JOIN category p ON p.id=c.parent_id WHERE c.name=? AND c.type=? AND c.archived=0 AND COALESCE(p.archived,0)=0').all(parts[0].trim(),type);
  if(rows.length!==1)fail(rows.length?'分类重名，请使用「一级 > 二级」':'分类不存在或已停用，请先查询分类');return rows[0].id;
}
function fields(db,body,flow,catId,orig){
  const c=effective(db,catId); if(catId&&(!c||c.type!==flow))fail('分类不存在或类型不符');
  if(c?.archived&&(!orig||orig.category_id!==catId))fail('该分类已停用');
  const m=flow==='expense'?c?.business_mode:'normal';
  let q=body.quantity===undefined?orig?.quantity:body.quantity, u=body.quantityUnit===undefined?orig?.quantity_unit:body.quantityUnit, p=body.paymentKind===undefined?orig?.payment_kind:body.paymentKind;
  if(m!=='purchase'){if(body.quantity!==undefined&&body.quantity!==null&&body.quantity!=='')fail('该分类不支持采购数量，请选择数量采购型分类');q=null;u=null;} else if(q===null||q===undefined||q===''){q=null;u=null;} else {q=String(q);if(!/^\d{1,10}(\.\d{1,6})?$/.test(q)||Number(q)<=0)fail('采购数量必须为正数，最多6位小数');u=text(u||'个',16);}
  if(m!=='payment'){if(body.paymentKind!==undefined&&body.paymentKind!==null&&body.paymentKind!=='')fail('该分类不支持货款性质');p=null;}else if(p===null||p===undefined||p==='')p=null;else if(!PAYMENTS.has(p))fail('货款性质无效');
  return {quantity:q,quantityUnit:u,paymentKind:p};
}
function unitPrice(cents,q){ if(!q||Number(q)<=0)return null;return (cents/100/Number(q)).toFixed(6); }
function summary(db,ledger,from,to,category){
  const args=[ledger,from,to];let filter='';if(category){filter=' AND (c.id=? OR c.parent_id=?)';args.push(category,category);}
  const rows=db.prepare(`SELECT c.id AS categoryId,p.name AS parentName,c.name AS name,e.quantity_unit AS unit,COUNT(*) AS count,SUM(e.amount) AS paidCents,SUM(CASE WHEN e.quantity IS NOT NULL THEN e.amount ELSE 0 END) AS quantityCents,SUM(CAST(e.quantity AS REAL)) AS quantity FROM entry e LEFT JOIN category c ON c.id=e.category_id LEFT JOIN category p ON p.id=c.parent_id WHERE e.ledger_id=? AND substr(e.entry_date,1,10)>=? AND substr(e.entry_date,1,10)<=? AND e.flow_type='expense'${filter} GROUP BY c.id,e.quantity_unit ORDER BY paidCents DESC`).all(...args);
  return rows.map(r=>({...r,averagePrice:unitPrice(r.quantityCents,r.quantity)}));
}
module.exports={migrate,addCategory,updateCategory,deleteCategory,categoryId,effective,fields,unitPrice,summary};
