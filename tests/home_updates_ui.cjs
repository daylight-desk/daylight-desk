// Deterministic rendering regression. No browser or network dependencies.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
class Element {
 constructor(tag){this.tagName=tag;this.children=[];this.textContent='';this.open=false;}
 append(e){this.children.push(e);}
 replaceChildren(){this.children=[];}
}
const root=path.resolve(__dirname,'..'),context=vm.createContext({URL,Intl,Date,document:{createElement:t=>new Element(t),getElementById:()=>null}});
vm.runInContext('let LANG="en"; function t(k){return k}; function safeUrl(v){try{return new URL(v).protocol==="https:"?v:null}catch{return null}}',context);
vm.runInContext(fs.readFileSync(path.join(root,'js/update-times.js'),'utf8')+'\n'+fs.readFileSync(path.join(root,'js/latest-information.js'),'utf8')+'\nthis.api=LatestInformation;',context);
const data=JSON.parse(fs.readFileSync(path.join(root,'data/home_updates.json')));
function all(e,p){return [...(p(e)?[e]:[]),...e.children.flatMap(c=>all(c,p))];}
for(const lang of ['ja','zh-Hant','en']){
 vm.runInContext('LANG='+JSON.stringify(lang),context);
 const box=new Element('section');context.api.render(box,data);
 assert.equal(box.children.filter(x=>x.tagName==='article').length,1);
 const more=box.children.find(x=>x.className==='home-more');assert(more);assert.equal(more.open,false);
 assert.equal(all(more,x=>x.tagName==='article').length,2);
 assert.equal(all(box,x=>x.className==='home-time')[0].textContent,'homeFirstRetrieved: 2026-12-08 02:07:10 (UTC+1, Europe/Zurich)');
 assert.equal(all(box,x=>x.className==='home-kind').map(x=>x.textContent).join(','),'homeNotice,homeSnapshot,homeSnapshot');
 const neutral=structuredClone(data);neutral.records=[{...neutral.records[1],first_retrieved_at:null,date_basis:'record_date'}];
 context.api.render(box,neutral);assert.equal(all(box,x=>x.className==='home-time')[0].textContent,'homeRecordDate: 2026-12-05');
 context.api.render(box,data,true);assert.equal(box.children[0].className,'home-error');assert.equal(all(box,x=>x.tagName==='article').length,3);
 const doubled={...data,records:[...data.records,...data.records]};assert.equal(context.api.view(doubled).length,3);
 const other=structuredClone(data);other.records[0].source_url='https://www.mof.gov.tw/already-published';assert.equal(context.api.view(other).length,3);
 const invalid=structuredClone(data);invalid.records[0].source_url='javascript:alert(1)';assert.equal(context.api.view(invalid).length,2);
}
console.log('PASS three languages: compact first row, closed more/evidence, snapshot labels, neutral date, failure retains content, duplicate and URL handling');
