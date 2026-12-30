"use strict";
const $ = id => document.getElementById(id);
const configs = new Map(), chats = new Map();
const defaults = {OpenAI:"gpt-4.1-mini","Ollama Cloud":"gemma4:31b", Gemini:"gemini-2.5-flash",Groq:"llama-3.3-70b-versatile"};
let current, busy=false, loading=false;
const channel = c => JSON.stringify([c.provider,c.model]);
const nameOf = p => p==="Ollama"?"Ollama locale":p;
function note(id,text,error=false){
  $(id).textContent=text;
  $(id).classList.toggle("error",error);
}
async function request(path,data){
  const res=await fetch(path,{method:"POST",headers:{"X-GOEF":"studio","Content-Type":"application/json"},body:JSON.stringify(data)});
  const result=await res.json();
  if(!res.ok) throw Error(result.error||"Richiesta rifiutata");
  return result;
}
function controls(){
  for(const id of ["new","provider","model","models","key","apply","forget","refresh"])
    $(id).disabled=busy||loading;
  $("send").disabled=busy||!current;
  $("task").disabled=busy;
  $("dot").classList.toggle("ok",!!current);
}
function row(parent,tag,text){
  const el=document.createElement(tag);
  el.textContent=text;
  parent.append(el);
  return el;
}
function message(user,answer){
  const wrap=row($("stream"),"article","");
  if(user){
    wrap.className="user";
    row(wrap,"div",user);
  }else{
    row(wrap,"strong","GOEF  ·  "+current.model);
    row(wrap,"div",answer.answer);
    const d=row(wrap,"details","");
    row(d,"summary","Piano, limiti e ricevute ("+answer.receipts.length+")");
    row(d,"pre",answer.goal+" · "+answer.plan+"\nLimiti: "+answer.limits+
      "\nID: "+answer.id+"\n"+JSON.stringify(answer.receipts,null,2));
  }
}
function draw(){
  $("stream").querySelectorAll("article").forEach(el=>el.remove());
  const history=current?chats.get(channel(current))||[]:[];
  $("intro").hidden=!!history.length;
  for(const t of history){message(t.user);message(null,t.reply);}
  note("limit",current?(current.provider==="Ollama"?"1 azione":"4 azioni"):"—");
  note("turns",history.length);
  note("actions",history.reduce((a,t)=>a+t.reply.receipts.length,0));
  note("active",current?nameOf(current.provider):"Configura un modello");
  note("modelName",current?.model||"");
  $("stream").scrollTop=$("stream").scrollHeight;
  controls();
}
function edit(){
  const p=$("provider").value;
  $("remote").hidden=p==="Ollama";
  $("local").hidden=p!=="Ollama";
  $("key").value=configs.get(p)?.key||"";
  $("model").value=configs.get(p)?.model||defaults[p]||"";
  note("info","Applica per usare questo profilo. Ogni modello ha una chat separata.");
  current=null;
  draw();
}
function apply(){
  const provider=$("provider").value, local=provider==="Ollama";
  const model=local?$("models").value:$("model").value.trim();
  const key=local?"":$("key").value.trim();
  if(!model||(!local&&!key))return note("info","Completa la configurazione.",true);
  current={provider,model,key};
  configs.set(provider,current);
  note("status","");
  note("info",local?"Configurazione locale attiva.":"Profilo in memoria. La chiave sarà verificata al primo invio.");
  $("panel").classList.remove("open");
  draw();
}
async function scan(first=false){
  loading=true;
  controls();
  note("connection","Ricerca dei modelli…");
  const old=$("models").value;
  $("models").replaceChildren();
  try{
    const list=await request("/models",{});
    if(!list.length)throw Error();
    list.forEach(m=>$("models").add(new Option(m,m)));
    $("models").value=list.includes(old)?old:list.includes("qwen3:4b")?"qwen3:4b":list[0];
    note("connection",list.length+" modelli rilevati · Nessuna chiave richiesta");
    if(first)apply();
    else if(current?.provider==="Ollama"&&!list.includes(current.model)){current=null;draw();}
  }catch{
    note("connection","Nessun modello disponibile. Avvia Ollama, verifica i modelli installati e premi Aggiorna.",true);
    if(current?.provider==="Ollama")current=null;
    draw();
    $("panel").classList.add("open");
  }finally{loading=false;controls();}
}
$("settings").onclick=()=>$("panel").classList.toggle("open");
$("provider").onchange=edit;
$("refresh").onclick=()=>scan();
$("apply").onclick=apply;
for(const id of ["model","models","key"])$(id).oninput=()=>{current=null;draw();note("info","Applica le modifiche per continuare.");};
$("forget").onclick=()=>{
  configs.delete($("provider").value);
  $("key").value="";
  current=null;draw();note("info","Chiave dimenticata.");
};
$("new").onclick=()=>{
  if(current)chats.delete(channel(current));
  $("task").value="";note("status","");draw();
};
document.querySelectorAll("[data-task]").forEach(el=>el.onclick=()=>{
  $("task").value=el.dataset.task;
  $("task").focus();
});
$("task").onkeydown=e=>{
  if(e.key==="Enter"&&!e.shiftKey&&!e.isComposing){e.preventDefault();$("prompt").requestSubmit();}
};
$("prompt").onsubmit=async e=>{
  e.preventDefault();
  const task=$("task").value.trim();
  if(!current||busy||!task)return;
  busy=true;controls();
  const id=channel(current), history=chats.get(id)||[];
  $("intro").hidden=true;
  message(task);$("task").value="";
  $("stream").scrollTop=$("stream").scrollHeight;
  const start=Date.now();
  function tick(){note("status","GOEF in elaborazione · "+Math.floor((Date.now()-start)/1000)+" s");}
  tick();const timer=setInterval(tick,1000);
  try{
    const reply=await request("/chat",{...current,task,history:history.slice(-6).map(t=>({user:t.user,answer:t.reply.answer}))});
    if(reply.phase!=="done")throw Error("Turno incompleto");
    history.push({user:task,reply});
    chats.set(id,history);
    note("status","");
  }catch(err){
    $("task").value=task;
    note("status",err.message,true);
  }finally{
    clearInterval(timer);busy=false;draw();$("task").focus();
  }
};
draw();scan(true);
