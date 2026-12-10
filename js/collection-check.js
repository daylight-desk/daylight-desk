// Collection metadata is separate from official event dates and publication.
const CollectionCheck = (() => {
  function view(data,run) {
    const at=UpdateTimes.instant(data?.updated_at);
    if(data?.schema_version!==1 || data.timezone!=="Europe/Zurich" || at===null ||
       !Array.isArray(data.sources) || !data.sources.length || data.sources.length>100 || UpdateTimes.instant(run?.fetched_at)!==at ||
       !Array.isArray(run?.reports) || run.reports.length>100) return null;
    const reports=new Map();
    for(const report of run.reports) {
      if(typeof report?.source!=="string" || reports.has(report.source))return null;
      reports.set(report.source,report);
    }
    const ids=new Set(); let noNew=0,changed=0,queued=0,incomplete=0;
    for(const row of data.sources) {
      if(typeof row?.id!=="string" || !row.id || ids.has(row.id)) return null;
      ids.add(row.id);
      const http=row.http, report=reports.get(row.collector);
      const fields=["url","status","error","bytes","sha256","fetched_at_utc","skipped"];
      const bound=report && report.source_id===row.id && report.status===row.status &&
        report.queued===row.events_queued && report.parsed===row.parsed &&
        Boolean(report.blocked)===row.blocked && Array.isArray(http) && Array.isArray(report.http) &&
        http.length===report.http.length && http.every((h,i)=>h && report.http[i] &&
          fields.every(k=>(h[k]??null)===(report.http[i][k]??null)));
      const complete=bound && row.status==="opened" && row.blocked===false &&
        Number.isSafeInteger(row.events_queued) && row.events_queued>=0 &&
        Number.isSafeInteger(row.parsed) && row.parsed>=0 &&
        Array.isArray(http) && http.length>0 && http.every(r=>{
          const fetched=UpdateTimes.instant(r?.fetched_at_utc);
          return r && Number.isInteger(r.status) && r.status>=200 && r.status<300 &&
            !r.error && !r.skipped && fetched!==null && fetched<=at;
        }) && (!row.civil_batch?.raw_result ||
          (["new_originals","unchanged_originals","restored_originals","failed_requests","unclassified_originals"].every(k=>
            Number.isSafeInteger(row.civil_batch.raw_result[k]) && row.civil_batch.raw_result[k]>=0) &&
            row.civil_batch.raw_result.failed_requests===0 && row.civil_batch.raw_result.unclassified_originals===0));
      if(!complete) {incomplete++;continue;}
      queued+=row.events_queued;
      if(row.events_queued>0 || row.civil_batch?.raw_result?.new_originals>0 ||
         row.civil_batch?.raw_result?.restored_originals>0) changed++;
      else noNew++;
    }
    return {at,noNew,changed,queued,incomplete,total:data.sources.length};
  }
  function render(root,data,state="ready",run=null) {
    root.replaceChildren();
    const add=(tag,text)=>{const e=document.createElement(tag);e.textContent=text;root.append(e);return e;};
    const info=state==="ready"?view(data,run):null;
    if(!info) {add("p",t(state==="loading"?"collectionLoading":"collectionUnavailable"));return;}
    const p=add("p",t("collectionAt")+": "),time=document.createElement("time");
    time.dateTime=new Date(info.at).toISOString();time.textContent=UpdateTimes.format(info.at);p.append(time);
    const sentence=(key,n)=>{
      const source=t(n===1?"collectionSourceOne":"collectionSourceMany").replace("{n}",String(n));
      const label=key==="collectionIncomplete" && LANG==="en" && n===1 ? "collectionIncompleteOne" : key;
      return t(label).replace("{sources}",source).replace("{n}",String(n));
    };
    if(info.noNew)add("p",sentence("collectionNoNew",info.noNew));
    if(info.changed)add("p",sentence("collectionChanged",info.changed)+" "+sentence("collectionQueued",info.queued));
    if(info.incomplete)add("p",sentence("collectionIncomplete",info.incomplete));
    add("p",t("collectionScope"));
    const a=add("a",t("collectionDetails"));a.href="sources.html";
  }
  async function boot() {
    const root=document.getElementById("collection-check");if(!root)return;
    let data=null,run=null,state="loading",generation=0;
    const redraw=()=>render(root,data,state,run);
    async function refresh() {
      const accepted=++generation;
      data=null;run=null;state="loading";redraw();
      try {
        const [nextData,nextRun]=await Promise.all([
          loadJSON("data/sources_status.json"),loadJSON("data/queue/last_fetch.json")
        ]);
        if(accepted!==generation)return;
        data=nextData;run=nextRun;state=view(data,run)?"ready":"unavailable";
      } catch(_) {
        if(accepted!==generation)return;
        data=null;run=null;state="unavailable";
      }
      redraw();
    }
    document.addEventListener("pm-lang",redraw);
    document.getElementById("reload-data")?.addEventListener("click",refresh);
    await refresh();
  }
  return {view,render,boot};
})();
CollectionCheck.boot();
