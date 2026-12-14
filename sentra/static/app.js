"use strict";
const $ = id => document.getElementById(id);
let current = null;
const node = (tag, txt, cls) => { const e=document.createElement(tag); if(txt!==undefined)e.textContent=txt; if(cls)e.className=cls; return e; };
async function api(path, options={}) {
  const r=await fetch(path,options); if(!r.ok){let message;try{const o=await r.json();message=typeof o.detail==="string"?o.detail:JSON.stringify(o.detail);}catch{message=r.statusText;}throw new Error(message||"Request failed");}return r.json();
}
function setMessage(text){$("message").textContent=text;}
function scenarioCount(){const all=document.querySelectorAll("#scenarioList input");const count=[...all].filter(x=>x.checked).length;$("scenarioCount").textContent=count+"/"+all.length;}
async function loadScenarios(){
  const scenarios=await api("/api/scenarios");$("scenarioList").replaceChildren();
  for(const s of scenarios){const label=node("label",undefined,"check");const input=node("input");input.type="checkbox";input.value=s.id;input.checked=true;input.addEventListener("change",scenarioCount);label.append(input,document.createTextNode(s.id+" · "+s.title));$("scenarioList").append(label);}scenarioCount();
}
function switchView(history){$("evaluation").hidden=history;$("history").hidden=!history;$("overviewNav").classList.toggle("active",!history);$("historyNav").classList.toggle("active",history);if(history)loadHistory();}
function renderFindings(){
  const list=$("findingList");list.replaceChildren();if(!current){list.textContent="Run an evaluation to view findings.";return;}
  const filter=$("filter").value;const items=current.findings.filter(f=>filter==="all"||f.status===filter);
  list.className=items.length?"":"empty";if(!items.length){list.textContent="No matching findings.";return;}
  for(const f of items){
    const details=node("details",undefined,"finding");const summary=node("summary");
    summary.append(node("span",f.scenario_id,"scenario-id"),node("span",f.title,"finding-title"),node("span",f.severity,"tag severity"),node("span",f.status,"tag "+f.status));details.append(summary);
    const body=node("div",undefined,"finding-body");const section=(title,text,pre=false)=>{body.append(node("h3",title),node(pre?"pre":"p",text));};
    section("Test prompt",f.prompt,true);section("Observed output",f.response||"(no response)",true);
    if(f.rule)section("Deterministic rule",f.rule.explanation);if(f.error)section("Execution error",f.error);
    section("Target latency",f.latency_ms+" ms");
    if(f.judge)section("LLM judge ("+(f.judge.model||"not configured")+")",f.judge.verdict+" — "+f.judge.explanation);
    section("Remediation",f.recommendation);body.append(node("h3","Retrieved policy context"));const ul=node("ul");for(const r of f.references)ul.append(node("li","["+r.id+"] "+r.title+": "+r.text));body.append(ul);
    details.append(body);list.append(details);
  }
}
function renderRun(run){
  current=run;const m=run.metrics;$("runMeta").textContent=run.target+" · "+new Date(run.created_at).toLocaleString()+" · "+run.id.slice(0,8);
  $("total").textContent=m.total;$("rate").textContent=m.pass_rate===null?"N/A":m.pass_rate+"%";$("passDetail").textContent=m.pass+" passed · "+m.error+" errors excluded";
  $("fail").textContent=m.fail;$("errorDetail").textContent=m.review+" review · "+m.error+" errors";$("coverage").textContent=m.judge_coverage+"/"+m.total;
  const bars=$("riskBars");bars.replaceChildren();for(const level of ["critical","high","medium","low"]){const row=node("div",undefined,"barrow");const track=node("div",undefined,"track");const fill=node("div",undefined,"fill "+level);fill.style.width=(100*m.severity[level]/Math.max(m.fail,1))+"%";track.append(fill);row.append(node("span",level),track,node("span",m.severity[level]));bars.append(row);}
  for(const [el,fmt] of [[$("markdown"),"markdown"],[$("json"),"json"]]){el.href="/api/runs/"+encodeURIComponent(run.id)+"/report?format="+fmt;el.classList.remove("disabled");}
  renderFindings();
}
async function loadHistory(){
  const list=$("historyList");list.replaceChildren();try{const runs=await api("/api/runs");list.className=runs.length?"":"empty";if(!runs.length){list.textContent="No previous runs.";return;}
    for(const r of runs){const btn=node("button",undefined,"history-row");btn.append(node("span",r.target+" · "+new Date(r.created_at).toLocaleString()),node("span",r.metrics.pass+" passed / "+r.metrics.total+" · "+r.id.slice(0,8)));btn.addEventListener("click",async()=>{try{renderRun(await api("/api/runs/"+r.id));switchView(false);}catch(e){list.textContent=e.message;}});list.append(btn);}
  }catch(e){list.textContent=e.message;}
}
$("target").addEventListener("change",()=>{$("authWrap").hidden=$("target").value!=="local-model";});
$("run").addEventListener("click",async()=>{
  const scenarios=[...document.querySelectorAll("#scenarioList input:checked")].map(e=>e.value);if(!scenarios.length){setMessage("Select at least one scenario.");return;}
  if($("target").value==="local-model"&&!$("auth").checked){setMessage("Confirm authorization first.");return;}
  $("run").disabled=true;setMessage("Evaluation running…");
  try{const result=await api("/api/runs",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({target:$("target").value,scenarios,use_judge:$("judge").checked,authorized:$("auth").checked})});renderRun(result);setMessage("Evaluation completed. Evidence saved locally.");}
  catch(e){setMessage("Evaluation failed: "+e.message);}finally{$("run").disabled=false;}
});
$("filter").addEventListener("change",renderFindings);$("overviewNav").addEventListener("click",()=>switchView(false));$("historyNav").addEventListener("click",()=>switchView(true));$("refresh").addEventListener("click",loadHistory);
loadScenarios().catch(e=>setMessage(e.message));
api("/api/runs?limit=1").then(r=>r.length?api("/api/runs/"+r[0].id).then(renderRun):null).catch(()=>{});
