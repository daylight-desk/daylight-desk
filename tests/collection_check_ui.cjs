const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
class E{constructor(tag){this.tagName=tag;this.children=[];this.textContent='';}append(e){this.children.push(e)}replaceChildren(){this.children=[]}}
const root=path.resolve(__dirname,'..'),ctx=vm.createContext({URL,Intl,Date,localStorage:{getItem:()=>null},document:{createElement:t=>new E(t),getElementById:()=>null}});
vm.runInContext(fs.readFileSync(path.join(root,'js/i18n.js'),'utf8'),ctx);
vm.runInContext(fs.readFileSync(path.join(root,'js/update-times.js'),'utf8')+fs.readFileSync(path.join(root,'js/collection-check.js'),'utf8')+';this.api=CollectionCheck;this.clock=UpdateTimes;',ctx);
const runFor=d=>({fetched_at:d.updated_at,reports:d.sources.map(r=>({source:r.collector,source_id:r.id,status:r.status,queued:r.events_queued,parsed:r.parsed,blocked:r.blocked,http:r.http}))});
const data={schema_version:1,timezone:"Europe/Zurich",updated_at:"2026-12-10T08:04:57+01:00",sources:Array.from({length:11},(_,i)=>({
 id:"source-"+i,collector:i===1?"japan_jcg":"collector-"+i,status:i<8?"opened":"blocked",blocked:i>=8,events_queued:0,parsed:1,
 http:[{url:"https://www.customs.go.jp/test-"+i,status:i<8?200:null,error:i<8?null:"robots",bytes:100,sha256:"a".repeat(64),fetched_at_utc:"2026-12-10T07:04:00Z",skipped:i<8?null:"robots"}]
}))};
const run=runFor(data);
const published=JSON.parse(fs.readFileSync(path.join(root,'data/sources_status.json')));
const publishedRun=JSON.parse(fs.readFileSync(path.join(root,'data/queue/last_fetch.json')));
const formal=ctx.api.view(published,publishedRun);assert(formal);
if(process.argv.includes('--formal-20261210'))assert.deepEqual(JSON.parse(JSON.stringify(formal)),{at:Date.parse('2026-12-10T08:04:57+01:00'),noNew:8,changed:0,queued:0,incomplete:3,total:11});
const view=d=>ctx.api.view(d,Array.isArray(d.sources)?runFor(d):null);
assert(ctx.api.view(data,run));
assert.equal(ctx.api.view(data,{...run,fetched_at:'2026-12-09T08:04:57+01:00'}),null);
const partialRun=structuredClone(run);partialRun.reports=partialRun.reports.filter(r=>r.source!=='japan_jcg');
assert.equal(ctx.api.view(data,partialRun).incomplete,4);
const limited=structuredClone(run);limited.reports=limited.reports.slice(7);
assert.equal(ctx.api.view(data,limited).noNew,1);assert.equal(ctx.api.view(data,limited).incomplete,10);
const mismatch=structuredClone(run);mismatch.reports.find(r=>r.source==='japan_jcg').http[0].sha256='different';
assert.equal(ctx.api.view(data,mismatch).incomplete,4);
assert.equal(ctx.api.view(data,null),null);
const stale=structuredClone(data);
stale.updated_at='2026-12-11T08:04:57+01:00';
assert.equal(ctx.api.view(stale,run),null);
const plain=v=>JSON.parse(JSON.stringify(v)),copy=()=>structuredClone(data);
assert.deepEqual(plain(view(data)),{at:Date.parse(data.updated_at),noNew:8,changed:0,queued:0,incomplete:3,total:11});
for(const change of [d=>delete d.updated_at,d=>d.updated_at='2026-02-30T00:00:00Z',d=>delete d.sources,d=>d.sources=[],d=>d.sources.push(d.sources[0]),d=>d.timezone='UTC']){
 const d=copy();change(d);assert.equal(view(d),null);
}
const future=copy();future.updated_at='2026-12-11T08:04:57+01:00';
future.sources.forEach(s=>s.http.forEach(h=>h.fetched_at_utc=h.fetched_at_utc.replace('2026-12-10','2026-12-11')));
future.sources[1].events_queued=2;
assert.deepEqual(plain(view(future)),{at:Date.parse(future.updated_at),noNew:7,changed:1,queued:2,incomplete:3,total:11});
for(const change of [s=>delete s.events_queued,s=>delete s.parsed,s=>s.http=[null],s=>s.events_queued=-1,s=>s.http[0].error='failed',s=>s.http[0].status=500,s=>s.http[0].fetched_at_utc='2026-12-11T00:00:00Z']){
 const d=copy();change(d.sources[1]);assert.equal(view(d).incomplete,4);assert.equal(view(d).noNew,7);
}
const raw=copy();raw.sources[1].civil_batch={raw_result:{failed_requests:0,unclassified_originals:0,new_originals:1,unchanged_originals:0,restored_originals:0}};
assert.equal(view(raw).changed,1);
for(const lang of ['en','zh-Hant','ja']){
 vm.runInContext('LANG='+JSON.stringify(lang),ctx);const box=new E('div');
 ctx.api.render(box,data,"ready",run);assert(box.children[0].children[0].textContent.includes('2026-12-10 08:04:57'));
 for(const state of ['loading','unavailable']){ctx.api.render(box,data,state);assert.equal(box.children.length,1);assert.equal(box.children[0].children.length,0);}
}
const schedule={update_schedule_enabled:true,next_planned_update_at:'2026-12-11T08:00:00+01:00'};
assert.equal(ctx.clock.nextPlanned(schedule,Date.parse('2026-12-10T00:00:00Z')),Date.parse(schedule.next_planned_update_at));
assert.equal(ctx.clock.nextPlanned(schedule,Date.parse('2026-12-12T00:00:00Z')),null);
assert.equal(ctx.clock.nextPlanned({...schedule,update_schedule_enabled:false},0),null);
const text=e=>e.textContent+e.children.map(text).join(" ");
const expected={en:["Latest automatic collection","Retrieved material from 8 sources; no new candidates found.","Retrieval not completed in this run: 3 sources.","daily check results require their own execution evidence"],"zh-Hant":["最近一次自動採集","成功取得 8 個來源的資料，未發現新候選。","本次未完成取得的來源：3 個。","每日核對結果另依其執行證據確認"],ja:["直近の自動収集","8 件の情報源の資料を取得し、新しい候補は見つかりませんでした。","今回の取得が完了していない情報源：3 件。","日ごとの照合結果はその実行証拠に基づき"]};
for(const lang of ['en','zh-Hant','ja']){
 vm.runInContext('LANG='+JSON.stringify(lang),ctx);const box=new E('div');ctx.api.render(box,data,"ready",run);
 for(const phrase of expected[lang])assert(text(box).includes(phrase),phrase);
 const one=copy();one.sources=one.sources.slice(0,1);ctx.api.render(box,one,"ready",runFor(one));
 if(lang==='en')assert(text(box).includes('1 source;'));
 const none=copy();none.sources.forEach(r=>{r.status='blocked';r.blocked=true;});ctx.api.render(box,none,"ready",runFor(none));
 assert(!text(box).includes(lang==='en'?'no new candidates':lang==='ja'?'新しい候補は':'未發現新候選'));
 if(lang==='en')assert(!text(box).includes('Another'));
 ctx.api.render(box,{...one,sources:[{...one.sources[0],status:'blocked',blocked:true}]},"ready",runFor({...one,sources:[{...one.sources[0],status:'blocked',blocked:true}]}));
 if(lang==='en')assert(text(box).includes('1 source.')&&!text(box).includes('1 sources'));
}
// Independent counterexample: matched report/status timestamps can both be old.
// No published run-start instant exists, so this cannot establish a lower bound.
const oldHttp=copy();oldHttp.sources.forEach(r=>r.http.forEach(h=>h.fetched_at_utc='2026-12-01T07:04:00Z'));
assert.equal(view(oldHttp).noNew,8);
async function race(){
 const box=new E('div'),listeners={},pending=[];
 const c=vm.createContext({URL,Intl,Date,localStorage:{getItem:()=>null},document:{createElement:t=>new E(t),getElementById:id=>id==='collection-check'?box:id==='reload-data'?{addEventListener:(n,f)=>listeners[n]=f}:null,addEventListener:(n,f)=>listeners[n]=f},loadJSON:p=>new Promise((resolve,reject)=>pending.push({p,resolve,reject}))});
 vm.runInContext(fs.readFileSync(path.join(root,'js/i18n.js'),'utf8')+fs.readFileSync(path.join(root,'js/update-times.js'),'utf8')+fs.readFileSync(path.join(root,'js/collection-check.js'),'utf8'),c);
 const flush=()=>new Promise(r=>setImmediate(r));
 const resolve=(i,d)=>{pending[i].resolve(d);pending[i+1].resolve(runFor(d));};
 resolve(0,data);await flush();
 listeners.click();listeners.click();const newer=copy();newer.updated_at='2026-12-11T08:04:57+01:00';
 resolve(4,newer);await flush();assert(text(box).includes('2026-12-11'));
 resolve(2,data);await flush();assert(text(box).includes('2026-12-11')&&!text(box).includes('2026-12-10'));
 listeners.click();listeners.click();pending[8].reject(Error('newest failed'));pending[9].resolve(run);await flush();
 resolve(6,data);await flush();assert(!text(box).includes('2026-12-'));
 listeners.click();listeners.click();resolve(12,newer);await flush();pending[10].reject(Error('old request failed'));pending[11].resolve(run);await flush();assert(text(box).includes('2026-12-11'));
}
race().then(()=>console.log('PASS real three-language copy, exact formal batch (when requested), singular/zero/partial, old-HTTP limitation, last accepted refresh wins, and next-plan boundaries')).catch(e=>{console.error(e);process.exitCode=1;});
