// Plain-JS searchable/sortable table over data.json. No dependencies.
const SHOW = ["paper_id","title","authors","year","journal","study_id","country","sample_type","source_water",
  "plastic_type","analysis_method","abundance_avg","quality_tier","comparability_cluster"];
let rows = [], sortKey = null, sortAsc = true;
const t = document.getElementById("t"), q = document.getElementById("q"),
      tier = document.getElementById("tier"), count = document.getElementById("count");
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));

function render() {
  const needle = q.value.toLowerCase();
  let out = rows.filter(r => (!tier.value || String(r.quality_tier) === tier.value) &&
    (!needle || Object.values(r).some(v => String(v ?? "").toLowerCase().includes(needle))));
  if (sortKey) out.sort((a, b) => String(a[sortKey] ?? "").localeCompare(String(b[sortKey] ?? ""), undefined, {numeric: true}) * (sortAsc ? 1 : -1));
  count.textContent = `${out.length} of ${rows.length} studies`;
  t.innerHTML = "<thead><tr>" + SHOW.map(k => `<th data-k="${k}">${k==="study_id"?"DOI":k.replace(/_/g," ")}</th>`).join("") + "</tr></thead><tbody>" +
    out.map(r => "<tr>" + SHOW.map(k => k==="study_id" && /^10\./.test(r[k]||"") ? `<td><a href="https://doi.org/${encodeURI(r[k])}" target="_blank" rel="noopener">${esc(r[k])}</a></td>` : `<td>${esc(Array.isArray(r[k]) ? r[k].join("; ") : r[k])}</td>`).join("") + "</tr>").join("") + "</tbody>";
  t.querySelectorAll("th").forEach(th => th.onclick = () => {
    sortAsc = sortKey === th.dataset.k ? !sortAsc : true; sortKey = th.dataset.k; render(); });
}
fetch("data.json").then(r => r.json()).then(d => {
  rows = d;
  [...new Set(rows.map(r => r.quality_tier).filter(v => v != null))].sort().forEach(v => tier.add(new Option(v, v)));
  render();
});
q.oninput = tier.onchange = render;
