// Optional author-side preparation from an authorized frozen-release projection.
const fs = require('node:fs');
const { getDomain } = require('tldts-icann');
const [projectionFile, sourceRowsFile, manifestFile, outputFile] = process.argv.slice(2);
if (!outputFile) throw Error('Expected projection.json source_rows.json manifest.json output.jsonl');
const read = file => JSON.parse(fs.readFileSync(file, 'utf8'));
const rows = read(projectionFile);
const manifest = read(manifestFile);
const contexts = new Map(read(sourceRowsFile).map(r => [r.prediction_request_task_id, r.input_context_snapshot_id]));
const tasks = new Set(rows.map(r => r.task));
if (rows.length !== 5236 || tasks.size !== rows.length ||
    manifest.scope.predictionRequestTaskIds.some(id => !tasks.has(id)) ||
    manifest.scope.predictionRequestTaskIds.length !== tasks.size) throw Error('Task cohort mismatch');
function hostKey(host) {
  return host.trim().toLowerCase().replace(/^www\./, '').replace(/\.$/, '');
}
function urlKey(raw, normalizeSec = true) {
  const u = new URL(raw);
  u.hash = '';
  for (const k of [...u.searchParams.keys()]) {
    if (/^utm_|^(gclid|fbclid|msclkid|mc_cid|mc_eid)$/i.test(k)) u.searchParams.delete(k);
  }
  if (normalizeSec && /^(www\.)?sec\.gov$/.test(u.hostname)) {
    u.pathname = u.pathname.replace(/(\/edgar\/data\/)0+(\d+\/)/i, '$1$2');
  }
  return u.href;
}
function filingKey(raw) {
  const normalized = urlKey(raw);
  const url = new URL(normalized);
  const match = /\/Archives\/edgar\/data\/\d+\/(\d{18})\//i.exec(url.pathname);
  return /^(www\.)?sec\.gov$/.test(url.hostname) && match ? 'sec-accession-' + match[1] : normalized;
}
const dictionaries = new Map();
function encode(namespace, keys) {
  if (!dictionaries.has(namespace)) dictionaries.set(namespace, new Map());
  const map = dictionaries.get(namespace);
  return [...new Set(keys)].sort().map(key => {
    if (!map.has(key)) map.set(key, map.size+1);
    return map.get(key);
  }).sort((a,b) => a-b);
}
const panels = new Map();
for (const r of rows) {
  if (!panels.has(r.asset)) panels.set(r.asset, []);
  panels.get(r.asset).push(r);
}
if (panels.size !== 480) throw Error('Asset cohort mismatch');
const out = [];
for (const [asset, panel] of [...panels].sort(([a],[b])=>a.localeCompare(b,'en'))) {
  const market = !asset.startsWith('realestate_');
  const pair = panel.filter(r => market && r.mode==='researcher' && r.persona==='Universal Investor');
  if (market && (pair.length!==2 || !contexts.get(pair[0].task) || !pair[0].persona_id ||
      contexts.get(pair[0].task)!==contexts.get(pair[1].task) || pair[0].persona_id!==pair[1].persona_id ||
      !['GPT-6.1 Sol','Claude Opus 5.5'].every(m=>pair.some(r=>r.model===m)))) throw Error('Invalid pair');
  for (const r of panel.sort((a,b)=>a.task.localeCompare(b.task,'en'))) {
    const hosts = r.cited_hosts.map(hostKey);
    const domains = hosts.map(h=>getDomain(h)||h);
    const row = {symbol:r.ticker, asset_class:asset.split('_')[0], model:r.model, mode:r.mode,
      query_count:r.queries.length, cited_domains:encode('domains',domains)};
    if (pair.includes(r)) {
      Object.assign(row,{matched:true, rating:r.rating, same_snapshot:true,
        query_ids:encode('queries',r.queries.map(q=>q.toLowerCase().trim().replace(/\s+/g,' '))),
        cited_hosts:encode('hosts',hosts),
        consulted_domains:encode('domains',r.consulted_hosts.map(hostKey).map(h=>getDomain(h)||h)),
        resolved_domains:encode('domains',hosts.map(h=>getDomain(h)).filter(Boolean)),
        exact_urls:encode('exactURL',r.cited_urls), generic_urls:encode('genericURL',r.cited_urls.map(u => urlKey(u,false))),
        canonical_urls:encode('canonicalURL',r.cited_urls.map(u => urlKey(u))),
        filing_keys:encode('filingKey',r.cited_urls.map(filingKey)),
        consulted_rows:r.source_counts[1],cited_rows:r.cited_row_count,cited_rows_with_url:r.cited_url_row_count});
    }
    out.push(JSON.stringify(row));
  }
}
fs.writeFileSync(outputFile,out.join('\n')+'\n');
