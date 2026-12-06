async function bootHistory() {
  mountChrome("history");
  const box = document.getElementById("history-series");
  const from = document.getElementById("history-from");
  const to = document.getElementById("history-to");
  const error = document.getElementById("history-error");
  let data;
  const labels = {covered:"historyCovered",not_collected:"historyMissing",before_archive:"historyBefore",date_uncertain:"historyDateUncertain"};
  const draw = () => {
    if (!data) return;
    if (!from.value || !to.value || from.value > to.value || from.value < data.start || to.value > data.end) {
      error.textContent = t("historyInvalid"); box.replaceChildren(); return;
    }
    error.textContent = "";
    box.replaceChildren();
    for (const [source, series] of Object.entries(data.series)) {
      const days = series.days.filter(d => d.date >= from.value && d.date <= to.value);
      const card = document.createElement("section"); card.className = "history-card";
      const heading = document.createElement("h3"); heading.textContent = t("dir_" + source); card.append(heading);
      const counts = document.createElement("p");
      counts.textContent = Object.entries(labels).map(([state,key]) => `${t(key)}: ${days.filter(d=>d.state===state).length}`).join(" · "); card.append(counts);
      const strip = document.createElement("div"); strip.className="history-strip"; strip.setAttribute("aria-hidden","true");
      for (const d of days) {
        const cell=document.createElement("span"); cell.className=`history-day ${d.state}`; cell.title=`${d.date}: ${t(labels[d.state])}`; strip.append(cell);
      }
      card.append(strip);
      const ranges = [];
      for (const d of days) {
        const prev = ranges[ranges.length-1];
        if (prev && prev.state===d.state) {prev.end=d.date;prev.days++;}
        else ranges.push({start:d.date,end:d.date,state:d.state,days:1});
      }
      const list=document.createElement("ul"); list.className="history-ranges";
      for (const r of ranges) {
        const li=document.createElement("li");li.className=r.state;
        const first=document.createElement("time");first.dateTime=r.start;first.textContent=r.start;li.append(first);
        if(r.end!==r.start){li.append(" – ");const last=document.createElement("time");last.dateTime=r.end;last.textContent=r.end;li.append(last);}
        li.append(`: ${t(labels[r.state])} (${r.days})`);list.append(li);
      }
      card.append(list);box.append(card);
    }
  };
  document.addEventListener("pm-lang",draw);
  from.addEventListener("change",draw);to.addEventListener("change",draw);
  document.getElementById("history-reset").addEventListener("click",()=>{from.value=data.start;to.value=data.end;draw();});
  try {data=await loadJSON("data/history_coverage.json");draw();}
  catch (_) {error.textContent=t("historyLoadError");}
}
bootHistory();
