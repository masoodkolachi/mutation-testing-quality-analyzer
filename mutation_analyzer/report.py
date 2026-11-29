"""Reporting module: JSON, text summary and a self-contained HTML dashboard."""
from __future__ import annotations

import json
from pathlib import Path

from .scoring import summarize

TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mutation Testing Quality Report</title>
<style>
:root{--bg:#f6f7f9;--card:#fff;--ink:#1c2430;--mute:#667085;--line:#e3e6eb;--ok:#1a7f4b;--bad:#c23b3b;--warn:#b7791f;--err:#6b7280;--acc:#2f5bd8}
*{box-sizing:border-box}body{margin:0;font:15px/1.5 system-ui,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--ink)}
header{background:#18233b;color:#fff;padding:22px 28px}header h1{margin:0;font-size:22px}header p{margin:4px 0 0;color:#b8c2d9;font-size:13px}
main{max-width:1150px;margin:0 auto;padding:22px 16px 60px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-bottom:18px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.card .n{font-size:28px;font-weight:700}.card .l{color:var(--mute);font-size:12px;text-transform:uppercase;letter-spacing:.04em}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(340px,100%),1fr));gap:16px;margin-bottom:18px}
section.box{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px;margin-bottom:18px}
section.box h2{margin:0 0 10px;font-size:16px}
.bar{display:flex;align-items:center;gap:10px;margin:7px 0;font-size:13px}.bar .name{width:170px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.bar .track{flex:1;background:#eceff4;border-radius:5px;height:14px;position:relative;overflow:hidden}.bar .fill{height:100%;background:var(--acc)}
.bar .val{width:120px;text-align:right;color:var(--mute)}
.pill{display:inline-block;padding:1px 9px;border-radius:99px;font-size:12px;font-weight:600;color:#fff}
.killed{background:var(--ok)}.survived{background:var(--bad)}.timeout{background:var(--warn)}.error{background:var(--err)}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--mute);font-weight:600;font-size:12px;text-transform:uppercase}tr.row{cursor:pointer}tr.row:hover{background:#f3f5fa}
code{font-family:ui-monospace,Consolas,monospace;font-size:12.5px}.del{background:#fde8e8;display:block;padding:2px 6px}.add{background:#e3f6ea;display:block;padding:2px 6px}
.filters{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:10px}select,input{padding:6px 9px;border:1px solid var(--line);border-radius:6px;font:inherit}
.legend{display:flex;flex-wrap:wrap;gap:12px;font-size:13px;margin-top:8px}.legend i{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:5px}
.tw{overflow-x:auto}.grid>*,main{min-width:0}code{overflow-wrap:anywhere}.bar .name{width:120px;flex:none}.bar .val{width:105px;flex:none}
.note{color:var(--mute);font-size:13px}.hint{color:#3b4a66;font-size:12.5px}
</style></head><body>
<header><h1>Mutation Testing Quality Report</h1><p id="sub"></p></header>
<main>
<div class="cards" id="cards"></div>
<div class="grid">
 <section class="box"><h2>Mutant outcomes</h2><div id="donut" style="display:flex;justify-content:center"></div><div class="legend" id="legend"></div></section>
 <section class="box"><h2>Mutation score by file</h2><div id="byfile"></div><p class="note" id="covnote"></p></section>
 <section class="box"><h2>Mutation score by operator</h2><div id="byop"></div></section>
</div>
<section class="box"><h2>Weakest functions</h2><p class="note">Functions whose mutants were not all killed, lowest score first.</p><div id="weakfn"></div></section>
<section class="box"><h2>Tests that killed no mutant</h2><p class="note">These tests passed on every mutant. They run code but never caught a fault in this analysis.</p><div id="weaktests"></div></section>
<section class="box"><h2>All mutants</h2>
 <div class="filters"><select id="fstatus"><option value="">All statuses</option><option>killed</option><option>survived</option><option>timeout</option><option>error</option></select>
 <select id="fop"><option value="">All operators</option></select><select id="ffile"><option value="">All files</option></select>
 <input id="fq" placeholder="Search function or code" size="26"><span class="note" id="fcount"></span></div>
 <div class="tw"><table><thead><tr><th>#</th><th>File : line</th><th>Function</th><th>Operator</th><th>Status</th></tr></thead><tbody id="rows"></tbody></table></div>
</section>
<p class="note" id="foot"></p>
</main>
<script id="data" type="application/json">__DATA__</script>
<script>
const D=JSON.parse(document.getElementById('data').textContent);
const S=D.summary,O=S.overall,M=D.mutants,meta=D.meta;
const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const COL={killed:'#1a7f4b',survived:'#c23b3b',timeout:'#b7791f',error:'#6b7280'};
$('sub').textContent='Generated '+meta.started+' | '+D.baseline.tests+' baseline tests | '+meta.elapsed_seconds+' s run time';
const cards=[['Mutation score',O.score+'%'],['Total mutants',O.total],['Killed',O.killed],['Survived',O.survived],['Timeout',O.timeout],['Errors',O.error]];
if(S.coverage_percent!==null)cards.splice(1,0,['Line+branch coverage',S.coverage_percent+'%']);
$('cards').innerHTML=cards.map(c=>`<div class="card"><div class="n">${c[1]}</div><div class="l">${c[0]}</div></div>`).join('');
// donut
(function(){const keys=['killed','survived','timeout','error'];const tot=O.total||1;let a=-Math.PI/2;const R=70,r=44,cx=90,cy=90;let p='';
keys.forEach(k=>{const v=O[k];if(!v)return;const ang=v/tot*2*Math.PI;if(v===tot){p+=`<circle cx="${cx}" cy="${cy}" r="${(R+r)/2}" fill="none" stroke="${COL[k]}" stroke-width="${R-r}"/>`;return}
const x1=cx+R*Math.cos(a),y1=cy+R*Math.sin(a),x2=cx+R*Math.cos(a+ang),y2=cy+R*Math.sin(a+ang),x3=cx+r*Math.cos(a+ang),y3=cy+r*Math.sin(a+ang),x4=cx+r*Math.cos(a),y4=cy+r*Math.sin(a),l=ang>Math.PI?1:0;
p+=`<path d="M${x1},${y1}A${R},${R} 0 ${l} 1 ${x2},${y2}L${x3},${y3}A${r},${r} 0 ${l} 0 ${x4},${y4}Z" fill="${COL[k]}"><title>${k}: ${v}</title></path>`;a+=ang});
$('donut').innerHTML=`<svg width="180" height="180" role="img" aria-label="Mutant outcome chart">${p}<text x="90" y="96" text-anchor="middle" font-size="22" font-weight="700" fill="#1c2430">${O.score}%</text></svg>`;
$('legend').innerHTML=keys.map(k=>`<span><i style="background:${COL[k]}"></i>${k} ${O[k]}</span>`).join('')})();
function bars(el,entries,fmt){$(el).innerHTML=entries.map(([n,c,extra])=>`<div class="bar"><div class="name" title="${esc(n)}">${esc(n)}</div><div class="track"><div class="fill" style="width:${c.score}%;background:${c.score>=80?'#1a7f4b':c.score>=60?'#b7791f':'#c23b3b'}"></div></div><div class="val">${c.score}% (${c.killed}/${c.valid})</div></div>`).join('')||'<p class="note">No data.</p>'}
bars('byfile',Object.entries(S.by_file).map(([k,v])=>[k,v]));
bars('byop',Object.entries(S.by_operator).map(([k,v])=>[k+' '+v.name,v]));
const covs=Object.entries(S.by_file).filter(([k,v])=>v.coverage!==undefined);
$('covnote').innerHTML=covs.length?'Coverage per file: '+covs.map(([k,v])=>esc(k)+' '+v.coverage+'%').join(', ')+'. High coverage with a lower mutation score means the tests run the code but do not check it well.':'';
$('weakfn').innerHTML=S.weak_functions.length?`<div class="tw"><table><tr><th>Function</th><th>Score</th><th>Survived</th><th>Timeout</th></tr>${S.weak_functions.map(f=>`<tr><td><code>${esc(f.function)}</code></td><td>${f.score}%</td><td>${f.survived}</td><td>${f.timeout}</td></tr>`).join('')}</table></div>`:'<p class="note">Every function has a 100% score.</p>';
$('weaktests').innerHTML=S.tests_that_killed_nothing.length?'<ul>'+S.tests_that_killed_nothing.map(t=>`<li><code>${esc(t)}</code></li>`).join('')+'</ul>':'<p class="note">Every test killed at least one mutant.</p>';
// table
const ops=[...new Set(M.map(m=>m.operator))].sort(),files=[...new Set(M.map(m=>m.file))].sort();
ops.forEach(o=>$('fop').insertAdjacentHTML('beforeend',`<option>${o}</option>`));files.forEach(f=>$('ffile').insertAdjacentHTML('beforeend',`<option>${esc(f)}</option>`));
const hints=D.hints;
function render(){const st=$('fstatus').value,op=$('fop').value,fl=$('ffile').value,q=$('fq').value.toLowerCase();
const rows=M.filter(m=>(!st||m.status===st)&&(!op||m.operator===op)&&(!fl||m.file===fl)&&(!q||(m.function+' '+m.original_line+' '+m.mutated_line).toLowerCase().includes(q)));
$('fcount').textContent=' '+rows.length+' of '+M.length+' shown';
$('rows').innerHTML=rows.map(m=>`<tr class="row" data-id="${m.id}"><td>${m.id}</td><td>${esc(m.file)}:${m.line}</td><td><code>${esc(m.function)}</code></td><td>${m.operator}</td><td><span class="pill ${m.status}">${m.status}</span></td></tr>
<tr class="det" id="d${m.id}" style="display:none"><td></td><td colspan="4"><b>${esc(m.description)}</b><code><span class="del">- ${esc(m.original_line)}</span><span class="add">+ ${esc(m.mutated_line)}</span></code>
${m.killed_by.length?'<div class="note">Killed by: '+m.killed_by.slice(0,5).map(esc).join(', ')+(m.killed_by.length>5?' and '+(m.killed_by.length-5)+' more':'')+'</div>':''}
${m.status==='survived'||m.status==='timeout'?'<div class="hint">Suggestion: '+esc(hints[m.operator]||'')+'</div>':''}${m.detail?'<div class="note">'+esc(m.detail)+'</div>':''}</td></tr>`).join('')}
['fstatus','fop','ffile'].forEach(i=>$(i).onchange=render);$('fq').oninput=render;
$('rows').onclick=e=>{const tr=e.target.closest('tr.row');if(!tr)return;const d=$('d'+tr.dataset.id);d.style.display=d.style.display==='none'?'':'none'};
render();
$('foot').textContent='Mutation score = killed / (killed + survived + timeout) x 100. Errors are not counted as valid mutants. Timeouts are counted as not killed.'+(meta.sampled?' A random sample of the mutants was run ('+M.length+' of '+meta.generated_mutants+').':'');
</script></body></html>
"""


def build_json(result: dict) -> dict:
    summary = summarize(result)
    from .scoring import HINTS
    base = dict(result["baseline"])
    base.pop("test_ids", None)
    return {
        "meta": result["meta"],
        "baseline": base,
        "skipped_files": result["skipped_files"],
        "summary": summary,
        "hints": HINTS,
        "mutants": [m.to_dict() for m in result["mutants"]],
    }


def write_reports(result: dict, out_dir: Path) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    data = build_json(result)
    (out_dir / "results.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    payload = json.dumps(data).replace("</", "<\\/")
    html = TEMPLATE.replace("__DATA__", payload)
    (out_dir / "report.html").write_text(html, encoding="utf-8")
    (out_dir / "summary.txt").write_text(text_summary(data), encoding="utf-8")
    return data


def text_summary(data: dict) -> str:
    o = data["summary"]["overall"]
    lines = [
        "MUTATION TESTING SUMMARY",
        "=" * 60,
        f"Baseline tests         : {data['baseline']['tests']} (all passing)",
        f"Total mutants          : {o['total']}",
        f"  killed               : {o['killed']}",
        f"  survived             : {o['survived']}",
        f"  timeout              : {o['timeout']}",
        f"  error                : {o['error']}",
        f"Valid mutants          : {o['valid']}",
        f"MUTATION SCORE         : {o['score']}%",
    ]
    if data["summary"]["coverage_percent"] is not None:
        lines.append(f"Line+branch coverage   : {data['summary']['coverage_percent']}%")
    lines.append("")
    lines.append("By file:")
    for f, c in data["summary"]["by_file"].items():
        cov = f"  coverage {c['coverage']}%" if "coverage" in c else ""
        lines.append(f"  {f:<32} {c['score']:>6}%  ({c['killed']}/{c['valid']}){cov}")
    lines.append("")
    lines.append("By operator:")
    for k, c in data["summary"]["by_operator"].items():
        lines.append(f"  {k} {c['name']:<24} {c['score']:>6}%  ({c['killed']}/{c['valid']})")
    sv = data["summary"]["survivors"]
    if sv:
        lines.append("")
        lines.append(f"Surviving mutants ({len(sv)}):")
        for s in sv[:40]:
            lines.append(f"  #{s['id']:<4} {s['file']}:{s['line']} [{s['operator']}] {s['function']}: "
                         f"{s['original']}  ->  {s['mutated']}")
        if len(sv) > 40:
            lines.append(f"  ... and {len(sv) - 40} more (see report.html)")
    wt = data["summary"]["tests_that_killed_nothing"]
    if wt:
        lines.append("")
        lines.append("Tests that killed no mutant:")
        lines.extend(f"  {t}" for t in wt)
    return "\n".join(lines) + "\n"
