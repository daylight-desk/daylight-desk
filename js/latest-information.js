// Curated public messages only; acquisition, failures and the clock cannot add one.
const LatestInformation = (() => {
  function view(data) {
    if (data?.schema_version !== 1 || data.timezone !== "Europe/Zurich" || !Array.isArray(data.records) || data.records.length > 32) return [];
    const seen=new Set();
    return data.records.filter(r=>{
      const ref=r.reference||{},key=ref.kind+":"+ref.id;
      if (!r.display_only || !["event","note"].includes(ref.kind) || typeof ref.id!=="string" || seen.has(key) ||
          !["page_snapshot","official_notice"].includes(r.kind) || !safeUrl(r.source_url) ||
          !["source_content_first_success","record_date"].includes(r.date_basis) || !r.title?.[LANG]) return false;
      seen.add(key);return true;
    });
  }
  function render(root,data,failed=false) {
    root.replaceChildren();const rows=view(data);root.hidden=!rows.length&&!failed;
    const add=(parent,tag,text,cls)=>{const e=document.createElement(tag);e.textContent=text;if(cls)e.className=cls;parent.append(e);return e;};
    if(failed)add(root,"p",t("homeLoadError"),"home-error");
    if(!rows.length)return;
    add(root,"h2",t("homeHeading"));
    function article(row,parent) {
      const item=add(parent,"article","","home-message");
      add(item,"span",t(row.kind==="page_snapshot"?"homeSnapshot":"homeNotice"),"home-kind");
      const title=add(item,"h3",""),link=add(title,"a",row.title[LANG]);
      link.href=row.reference.kind==="event"?"event.html?id="+encodeURIComponent(row.reference.id):row.source_url;
      const at=row.first_retrieved_at && row.date_basis==="source_content_first_success" ? UpdateTimes.instant(row.first_retrieved_at) : null;
      add(item,"p",at!==null?t("homeFirstRetrieved")+": "+UpdateTimes.format(at):t("homeRecordDate")+": "+(row.record_date||"—"),"home-time");
      const source=add(item,"a",t("homeSource")+": "+new URL(row.source_url).hostname,"home-source");source.href=row.source_url;source.rel="noopener noreferrer";
      const evidence=add(item,"details","","home-evidence");add(evidence,"summary",t("homeEvidence"));
      if(row.note_scope==="saved_list_entry_only")add(evidence,"p",t("homeListOnly"));
      if(row.summary?.[LANG])add(evidence,"p",row.summary[LANG]);
      if(row.note_scope==="saved_statistics_row_only" && Array.isArray(row.original_cells) && row.original_cells.length===6){
        const cells=row.original_cells,table=add(evidence,"table","");
        add(table,"caption",cells[0].text);
        const head=add(table,"thead",""),heading=add(head,"tr","");
        add(heading,"th","");add(heading,"th",cells[1].text);
        const body=add(table,"tbody","");
        for(const offset of [2,4]){const line=add(body,"tr","");add(line,"th",cells[offset].text);add(line,"td",cells[offset+1].text);}
      }else if(row.quote)add(evidence,"blockquote",row.quote);
      if(row.original_sha256)add(evidence,"p","SHA-256: "+row.original_sha256,"home-hash");
    }
    article(rows[0],root);
    if(rows.length>1){const more=add(root,"details","","home-more");add(more,"summary",t("homeMore")+" ("+(rows.length-1)+")");rows.slice(1).forEach(r=>article(r,more));}
  }
  async function boot() {
    const root=document.getElementById("home-updates");if(!root)return;
    let data=null,failed=false,loading=false;
    const redraw=()=>render(root,data,failed);
    const refresh=async()=>{if(loading)return;loading=true;try{data=await loadJSON("data/home_updates.json");failed=false;}catch(_){failed=true;}finally{loading=false;redraw();}};
    document.addEventListener("pm-lang",redraw);
    document.getElementById("reload-data")?.addEventListener("click",refresh);
    await refresh();
  }
  return {view,render,boot};
})();
LatestInformation.boot();
