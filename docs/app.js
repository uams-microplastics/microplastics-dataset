// Plain-JS searchable table with facet filters over data.json. No dependencies.
const SHOW = ["title","authors","year","journal","study_id","country","sample_type","source_water_group",
  "plastic_type","shape","analysis_method","quality_tier","comparability_cluster"];
const LABEL = {study_id:"DOI", source_water_group:"water source"};
// filters: key, label, multi-valued ("a | b | c") or single-valued
const FACETS = [
  {k:"source_water_group", l:"Water source", multi:true}, {k:"country", l:"Country", multi:true},
  {k:"study_design_type", l:"Study design"}, {k:"plastic_type", l:"Plastic type", multi:true},
  {k:"shape", l:"Shape", multi:true}, {k:"analysis_method", l:"Analysis method", multi:true},
  {k:"chemical_id_performed", l:"Chemical ID performed"}, {k:"blank_controls_reported", l:"Blank controls reported"},
  {k:"quality_tier", l:"Quality tier"}, {k:"comparability_cluster", l:"Comparability cluster"},
];
let rows = [], sortKey = null, sortAsc = true, open = new Set();
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const toks = (r, f) => { const v = r[f.k]; if (v == null || v === "") return []; return f.multi ? String(v).split(" | ") : [String(v)]; };
const state = new URLSearchParams(location.hash.slice(1));

function buildFacets() {
  const box = $("facets");
  FACETS.forEach(f => {
    const counts = {}; rows.forEach(r => toks(r, f).forEach(t => counts[t] = (counts[t] || 0) + 1));
    const opts = Object.entries(counts).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
    if (opts.length < 2) return;
    const d = document.createElement("details"); d.className = "fx"; d.dataset.k = f.k; d.dataset.l = f.l;
    const sum = document.createElement("summary"); d.append(sum);
    const panel = document.createElement("div"); panel.className = "opts";
    const picked = new Set(state.getAll(f.k));
    opts.forEach(([v, n]) => {
      const lab = document.createElement("label"), cb = document.createElement("input");
      cb.type = "checkbox"; cb.value = v; cb.checked = picked.has(v); cb.onchange = render;
      lab.append(cb, ` ${v} `); const c = document.createElement("span"); c.textContent = `(${n})`; lab.append(c); panel.append(lab);
    });
    d.append(panel); box.append(d);
  });
  const yl = document.createElement("label"); yl.className = "yr"; yl.textContent = "Year ";
  yl.innerHTML += `<input id="y0" type="number" placeholder="from"> <input id="y1" type="number" placeholder="to">`;
  box.append(yl); $("y0").value = state.get("y0") || ""; $("y1").value = state.get("y1") || "";
  const ys = rows.map(r => r.year).filter(y => y != null), lo = Math.min(...ys), hi = Math.max(...ys);
  [$("y0"), $("y1")].forEach((el, i) => { el.min = lo; el.max = hi; el.step = 1; el.placeholder = i ? `to (${hi})` : `from (${lo})`;
    el.oninput = render;
    el.onchange = () => { if (el.value !== "") el.value = Math.min(hi, Math.max(lo, Math.round(+el.value) || lo)); render(); }; });
  document.addEventListener("click", e => document.querySelectorAll("details.fx[open]").forEach(d => { if (!d.contains(e.target)) d.open = false; }));
}

const selected = () => [...document.querySelectorAll("details.fx")].map(d => ({
  f: FACETS.find(f => f.k === d.dataset.k), d, vals: [...d.querySelectorAll("input:checked")].map(i => i.value)}));

function render() {
  const needle = $("q").value.toLowerCase(), sels = selected();
  const yv = id => { const v = parseInt($(id).value, 10); return v > 0 ? v : NaN; };  // ignore negatives/zero/blank while typing
  const y0 = yv("y0") || -Infinity, y1 = yv("y1") || Infinity;
  let out = rows.filter(r =>
    sels.every(s => !s.vals.length || toks(r, s.f).some(t => s.vals.includes(t))) &&
    ((y0 === -Infinity && y1 === Infinity) || (r.year != null && r.year >= y0 && r.year <= y1)) &&
    (!needle || Object.values(r).some(v => String(v ?? "").toLowerCase().includes(needle))));
  if (sortKey) out.sort((a, b) => String(a[sortKey] ?? "").localeCompare(String(b[sortKey] ?? ""), undefined, {numeric: true}) * (sortAsc ? 1 : -1));
  $("count").textContent = `${out.length} of ${rows.length} studies`;
  const p = new URLSearchParams(); if ($("q").value) p.set("q", $("q").value);
  sels.forEach(s => { s.vals.forEach(v => p.append(s.f.k, v));
    s.d.querySelector("summary").textContent = s.f.l + (s.vals.length ? ` (${s.vals.length})` : ""); s.d.classList.toggle("on", s.vals.length > 0); }); if ($("y0").value) p.set("y0", $("y0").value); if ($("y1").value) p.set("y1", $("y1").value);
  history.replaceState(null, "", "#" + p.toString());
  $("t").innerHTML = "<thead><tr>" + SHOW.map(k => `<th data-k="${k}">${LABEL[k] || k.replace(/_/g, " ")}</th>`).join("") + "</tr></thead><tbody>" +
    out.map(r => `<tr class="row" data-id="${esc(r.study_id)}">` + SHOW.map(k => k === "study_id" && /^10\./.test(r[k] || "")
      ? `<td><a href="https://doi.org/${encodeURI(r[k])}" target="_blank" rel="noopener">${esc(r[k])}</a></td>` : `<td>${esc(r[k])}</td>`).join("") + "</tr>" +
      (open.has(r.study_id) ? `<tr><td class="detail" colspan="${SHOW.length}"><dl class="d">` +
        Object.entries(r).filter(([, v]) => v != null && v !== "").map(([k, v]) => `<dt>${esc(LABEL[k] || k.replace(/_/g, " "))}</dt><dd>${esc(v)}</dd>`).join("") + "</dl></td></tr>" : "")).join("") + "</tbody>";
  $("t").querySelectorAll("th").forEach(th => th.onclick = () => { sortAsc = sortKey === th.dataset.k ? !sortAsc : true; sortKey = th.dataset.k; render(); });
  $("t").querySelectorAll("tr.row").forEach(tr => tr.onclick = e => { if (e.target.tagName === "A") return;
    const id = tr.dataset.id; open.has(id) ? open.delete(id) : open.add(id); render(); });
}
$("clear").onclick = () => { $("q").value = ""; $("y0").value = $("y1").value = ""; document.querySelectorAll("details.fx input:checked").forEach(i => i.checked = false); render(); };
$("q").value = state.get("q") || ""; $("q").oninput = render;
fetch("data.json").then(r => r.json()).then(d => { rows = d; buildFacets(); render(); });
