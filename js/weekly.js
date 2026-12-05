async function boot() {
  mountChrome("weekly");
  const data = await loadJSON("data/weekly.json");
  const root = document.getElementById("weeks");
  const draw = () => {
    root.innerHTML = (data.weeks || [])
      .map((week) => {
        const id = week.id || week.week;
        return `<section class="week-block" id="${id}">
          <h3>${locText(week.title)}</h3>
          <p>${locText(week.summary)}</p>
          <p class="meta">${LANG === "en" ? `${week.event_count || 0} ${t("events")}` : `${week.event_count || 0}${t("events")}`}</p>
        </section>`;
      })
      .join("");
  };
  draw();
  document.addEventListener("pm-lang", draw);
}
boot();
