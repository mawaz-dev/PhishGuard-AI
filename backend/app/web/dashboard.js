"use strict";
const $=id=>document.getElementById(id);
let token="",role="",selected=null,epoch=0;
function text(id,value){$(id).textContent=value;}
function node(tag,value,cls){const n=document.createElement(tag);n.textContent=value;if(cls)n.className=cls;return n;}
function status(value){text("status",value);}
function controls(){
  for(const name of ["inspect","refresh","refresh-alerts","export"]) $(name).disabled=!role;
  $("create").disabled=role!=="analyst";
  for(const name of ["reviewed","dismissed"]) $(name).disabled=role!=="analyst"||!selected||selected.status!=="open";
}
async function api(path,options={}){
  const localEpoch=epoch;
  const r=await fetch("/api/v1"+path,{...options,cache:"no-store",headers:{"Authorization":"Bearer "+token,"Content-Type":"application/json"},credentials:"omit"});
  if(localEpoch!==epoch)throw Error("Session changed");
  if(!r.ok)throw Error("Request failed ("+r.status+"). Check credentials, input or storage.");
  const data=await r.json();
  if(localEpoch!==epoch)throw Error("Session changed");
  return data;
}
function clear(){
  epoch++;token="";role="";selected=null;$("token").value="";$("value").value="";
  $("cases").replaceChildren();$("alerts").replaceChildren();$("details").hidden=true;$("result").replaceChildren();
  for(const id of ["open-count","high-count","done-count"])text(id,"—");
  text("session","Not connected");text("aggregate","Connect to load full totals.");controls();
}
function showResult(result,element){
  element.replaceChildren(node("strong",result.priority.toUpperCase()+" · "+result.score+"/100"));
  const list=document.createElement("ul");
  for(const s of result.signals) list.append(node("li",s.reason+" (+"+s.points+")"));
  if(result.signals.length===0)list.append(node("li","No configured signals triggered"));
  element.append(list);
}
async function refresh(){
  const result=await api("/cases?limit=50");
  const cases=result.cases;
  text("open-count",cases.filter(c=>c.status==="open").length);
  text("high-count",cases.filter(c=>c.priority==="high").length);
  text("done-count",cases.filter(c=>c.status!=="open").length);
  $("cases").replaceChildren();
  for(const c of cases){
    const item=document.createElement("div");item.className="case";
    const desc=document.createElement("div");
    desc.append(node("strong",c.priority.toUpperCase()+" · "+c.score+"/100",c.priority),
                node("span",c.kind+" · "+c.status+" · "+new Date(c.created_at).toLocaleString()));
    const button=node("button","Open","secondary");button.addEventListener("click",()=>guard(()=>detail(c.id)));
    item.append(desc,button);$("cases").append(item);
  }
  if(!cases.length)$("cases").append(node("p","No saved cases."));
  await refreshAlerts();
  const summary=await api("/report");
  text("aggregate",summary.total_cases+" total cases · "+summary.total_alerts+" alerts · "+summary.unacknowledged_alerts+" unacknowledged");
}
async function detail(id){
  selected=await api("/cases/"+id);
  $("details").hidden=false;showResult(selected,$("detail-body"));
  $("detail-body").append(node("p","Case "+id+" · "+selected.status+" · version "+selected.version));
  const history=await api("/cases/"+id+"/history");
  $("history").replaceChildren(...history.events.map(e=>node("p",e.action+" · "+e.reason+" · "+new Date(e.occurred_at).toLocaleString())));
  if(!history.events.length)$("history").append(node("p","No decisions recorded."));
  controls();
}
async function guard(fn){try{await fn()}catch(err){status(err.message)}}
$("connect").addEventListener("click",()=>guard(async()=>{
  const supplied=$("token").value;clear();token=supplied;
  try{role=(await api("/session")).role;}catch(err){clear();throw err}
  text("session",role.toUpperCase()+" session");status("Connected. Token retained only in memory.");controls();await refresh();
}));
$("disconnect").addEventListener("click",()=>{clear();status("Disconnected.");});
$("refresh").addEventListener("click",()=>guard(refresh));
$("inspect").addEventListener("click",()=>guard(async()=>{
  const kind=$("kind").value;
  const result=await api("/review/"+kind,{method:"POST",body:JSON.stringify({[kind]:$("value").value})});
  showResult(result,$("result"));$("value").value="";
}));
$("create").addEventListener("click",()=>guard(async()=>{
  const c=await api("/cases",{method:"POST",body:JSON.stringify({kind:$("kind").value,value:$("value").value})});
  $("value").value="";showResult(c,$("result"));await refresh();await detail(c.id);status("Case saved (features only).");
}));
for(const action of ["reviewed","dismissed"])$(action).addEventListener("click",()=>guard(async()=>{
  if(!selected)return;
  const id=selected.id;await api("/cases/"+id+"/decision",{method:"POST",body:JSON.stringify({version:selected.version,action,reason:$("reason").value})});
  await refresh();await detail(id);status("Decision recorded.");
}));

async function refreshAlerts(){
  const data=await api("/alerts");
  $("alerts").replaceChildren();
  for(const alert of data.alerts){
    const item=document.createElement("div");item.className="case";
    item.append(node("strong","HIGH · "+alert.score+"/100 · "+(alert.acknowledged_at?"Acknowledged":"New"),"high"));
    const btn=node("button","Acknowledge","secondary");btn.disabled=role!=="analyst"||!!alert.acknowledged_at;
    btn.addEventListener("click",()=>guard(async()=>{await api("/alerts/"+alert.case_id+"/acknowledge",{method:"POST"});await refreshAlerts();}));
    item.append(btn);$("alerts").append(item);
  }
  if(!data.alerts.length)$("alerts").append(node("p","No alerts."));
}
$("refresh-alerts").addEventListener("click",()=>guard(refreshAlerts));

$("export").addEventListener("click",()=>guard(async()=>{
  const current=epoch;
  const response=await fetch("/api/v1/report.csv",{headers:{"Authorization":"Bearer "+token},credentials:"omit",cache:"no-store"});
  if(!response.ok||current!==epoch)throw Error("Export failed");
  const url=URL.createObjectURL(await response.blob());
  const link=document.createElement("a");link.href=url;link.download="phishguard-summary.csv";link.click();URL.revokeObjectURL(url);
}));
