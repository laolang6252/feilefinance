'use strict';
// Stable, unprivileged launcher. Native package upgrades still use fnOS lifecycle.
const fs=require('node:fs'),path=require('node:path'),{fork}=require('node:child_process');
const {VERSION,compare,atomic}=require('./updater');
const base=path.join(process.env.TRIM_PKGVAR,'runtime-updates');fs.mkdirSync(base,{recursive:true,mode:0o700});
const activePath=path.join(base,'active.json'),pendingPath=path.join(base,'pending.json'),statusPath=path.join(base,'status.json');
function read(f){try{return JSON.parse(fs.readFileSync(f,'utf8'))}catch{return null}}
function rm(f){try{fs.unlinkSync(f)}catch{}}
function resolve(r){if(!r||!/^release-\d{1,5}\.\d{1,5}\.\d{1,5}-[a-f0-9-]{36}$/.test(r.folder||''))return null;try{if(compare(r.version,VERSION)<=0)return null;const loc=path.join(base,r.folder,'server'),mark=JSON.parse(fs.readFileSync(path.join(loc,'runtime.json')));if(mark.protocol!==1||mark.version!==r.version)return null;return {r,loc};}catch{return null}}
let active=resolve(read(activePath)),child=null,closing=false,restarting=false,trial=null,timer=null,force=null;
// Pending after power loss is not automatically activated: user can retry from the healthy runtime.
rm(pendingPath);
function stopChild(){if(!child)return;child.kill('SIGTERM');const c=child;force=setTimeout(()=>{if(c.exitCode===null)c.kill('SIGKILL')},3500);force.unref()}
function spawn(candidate=null){trial=candidate;const use=candidate||active;let ready=false;child=fork(path.join(use?.loc||__dirname,'server.js'),[],{stdio:['ignore','inherit','inherit','ipc']});const c=child;
 if(candidate){timer=setTimeout(()=>{if(child===c&&trial){atomic(statusPath,{state:'rollback',message:'新版本启动超时，回退旧版本',attemptVersion:candidate.r.version,version:active?.r.version||VERSION});stopChild()}},18000);}
 c.on('message',m=>{if(child!==c||closing)return;if(m?.type==='ready'&&m.version===(use?.r.version||VERSION)){ready=true;if(trial){clearTimeout(timer);atomic(activePath,trial.r);active=trial;trial=null;rm(pendingPath);atomic(statusPath,{state:'success',version:active.r.version,message:'新版运行程序已启动'});}return;}
 if(m?.type==='activate'&&ready&&!trial&&!restarting){const candidate=resolve(read(pendingPath));if(!candidate||compare(candidate.r.version,active?.r.version||VERSION)<=0)return;restarting=true;trial=candidate;atomic(statusPath,{state:'restarting',attemptVersion:candidate.r.version,version:candidate.r.version,message:'正在切换新版'});stopChild();}});
 c.on('exit',()=>{clearTimeout(timer);clearTimeout(force);child=null;if(closing)return process.exit(0);if(restarting){restarting=false;const cand=trial;trial=null;return spawn(cand)}if(trial){const attempted=trial.r.version;trial=null;rm(pendingPath);atomic(statusPath,{state:'rollback',attemptVersion:attempted,version:active?.r.version||VERSION,message:'新版启动失败，已恢复旧版运行程序；备份保留'});return spawn()}if(!ready&&active){active=null;rm(activePath);atomic(statusPath,{state:'rollback',version:VERSION,message:'运行程序启动失败，已恢复 FPK 内置版本'});return spawn()}process.exit(1);});
}
process.on('SIGTERM',()=>{closing=true;if(child)stopChild();else process.exit(0)});process.on('SIGINT',()=>{closing=true;if(child)stopChild();else process.exit(0)});spawn();
