// Each clock has its own evidence. Never substitute the page-load clock.
const PublicationTimes = (() => {
  function publication(data) {
    if (data?.schema_version !== 2 || data.timezone !== 'Europe/Zurich' ||
        !/^[a-f0-9]{64}$/.test(data.content_sha256 || '') ||
        !['known_publication','edition_issue'].includes(data.time_basis)) return null;
    if(data.time_basis==='known_publication' && (!/^[a-f0-9]{40}$/.test(data.commit || '') ||
        !/^[a-f0-9-]{36}$/.test(data.deployment_id || ''))) return null;
    return UpdateTimes.instant(data.publication_at);
  }
  function collection(data, run) {
    // Reuse the exact source/report binding used by the detailed collection row.
    // Its run stamp is captured after all fetchers return, including failures.
    if (!Array.isArray(run?.reports) || !Array.isArray(data?.sources)) return null;
    const attempted = new Set(run.reports.map(r => r?.source_id));
    const sources = data.sources.filter(row => attempted.has(row.id));
    if (sources.length !== run.reports.length) return null;
    return CollectionCheck.view({...data, sources}, run);
  }
  function recordState(data) {
    if (!data) return 'unavailable';
    if (data.schema_version===2 && data.timezone==='Europe/Zurich' &&
        /^[a-f0-9]{64}$/.test(data.content_sha256 || '') &&
        data.publication_at===null && data.time_basis===null &&
        data.commit===null && data.deployment_id===null) return 'unrecorded';
    return publication(data)===null ? 'invalid' : 'recorded';
  }
  function put(id, ms, fallback) {
    const root = document.getElementById(id);
    root.replaceChildren();
    if (ms === null) { root.textContent = fallback; return; }
    const time = document.createElement('time');
    time.dateTime = new Date(ms).toISOString();
    time.textContent = UpdateTimes.format(ms); root.append(time);
  }
  async function boot() {
    if (!document.getElementById('content-published-at')) return;
    let published = null, collected = null, generation = 0;
    const redraw = () => {
      const state=recordState(published);
      document.querySelector('[data-i18n="contentPublished"]').textContent = t(state!=='recorded'?'publicationTimeTitle':published.time_basis==='known_publication'?'publicationKnownTitle':'contentPublished');
      put('content-published-at', publication(published), t(state==='unrecorded'?'publicationUnrecorded':state==='invalid'?'publicationInvalid':'publicationUnavailable'));
      document.getElementById('content-publication-scope').textContent = publication(published) !== null ?
        t(published.time_basis==='edition_issue'?'publicationIssueScope':'publicationKnownScope') : '';
      put('collection-completed-at', collected?.at ?? null, t('collectionUnavailable'));
      document.getElementById('collection-completed-note').textContent = collected ?
        t('collectionCompletionScope').replace('{n}', String(collected.incomplete)).replace('{total}', String(collected.total)) : '';
    };
    async function refresh() {
      const current = ++generation;
      published = null; collected = null; redraw();
      const [pub, sources, run] = await Promise.all([
        loadJSON('data/publication.json').catch(() => null),
        loadJSON('data/sources_status.json').catch(() => null),
        loadJSON('data/queue/last_fetch.json').catch(() => null),
      ]);
      if (current !== generation) return;
      published = pub; collected = collection(sources, run); redraw();
    }
    document.addEventListener('pm-lang', redraw);
    document.getElementById('reload-data')?.addEventListener('click', refresh);
    await refresh();
  }
  return {publication, collection, recordState, boot};
})();
PublicationTimes.boot();
