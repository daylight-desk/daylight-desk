async function boot() {
  mountChrome("notices");
  const data = await loadJSON("data/alerts.json");
  const root = document.getElementById("notices");
  const draw = () => {
    const items = data.items || [];
    if (!items.length) {
      root.innerHTML = `<p class="empty">${t("noticesEmpty")}</p>`;
      return;
    }
    root.innerHTML = items
      .map((item) => {
        const href = item.href || "index.html";
        return `<section class="notice">
          <h3><a href="${href}">${locText(item.title)}</a></h3>
          <p>${locText(item.summary)}</p>
        </section>`;
      })
      .join("");
  };
  draw();
  document.addEventListener("pm-lang", draw);
}
boot();
