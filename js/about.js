// Publication facts live in releases.json; reader-facing text lives in i18n.js.
let releaseRecords;
let releaseLoadFailed = false;

function renderReleases() {
  const root = document.getElementById("release-records");
  root.replaceChildren();
  if (!releaseRecords) {
    const message = document.createElement("p");
    message.textContent = t(releaseLoadFailed ? "releaseError" : "releaseLoading");
    root.append(message);
    return;
  }
  for (const release of releaseRecords.releases) {
    const article = document.createElement("article");
    const heading = document.createElement("h4");
    heading.textContent = `${release.published_on} · ${release.commit.slice(0, 7)}`;
    article.append(heading);
    const dates = document.createElement("p");
    dates.textContent = `${t("releasePublished")}: ${release.published_on} (${releaseRecords.publication_timezone}) · ${t("releaseDataAsOf")}: ${release.data_as_of} (${releaseRecords.publication_timezone})`;
    article.append(dates);
    const commitLine = document.createElement("p");
    commitLine.append(`${t("releaseCommit")}: `);
    const commitLink = document.createElement("a");
    commitLink.href = `https://github.com/daylight-desk/daylight-desk/commit/${release.commit}`;
    const code = document.createElement("code");
    code.textContent = release.commit;
    code.style.overflowWrap = "anywhere";
    commitLink.append(code);
    commitLine.append(commitLink);
    article.append(commitLine);
    const changes = document.createElement("ul");
    for (const key of release.changes) {
      const item = document.createElement("li");
      item.textContent = t(key);
      changes.append(item);
    }
    article.append(changes);
    const download = document.createElement("p");
    const link = document.createElement("a");
    link.href = `https://github.com/daylight-desk/daylight-desk/archive/${release.commit}.zip`;
    link.textContent = t("releaseDownload");
    download.append(link);
    article.append(download);
    root.append(article);
  }
}

document.addEventListener("pm-lang", renderReleases);
loadJSON("releases.json").then((records) => {
  releaseRecords = records;
  renderReleases();
}).catch(() => {
  releaseLoadFailed = true;
  renderReleases();
});
