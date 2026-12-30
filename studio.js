"use strict";
const $ = id => document.getElementById(id);
const configs = new Map(), chats = new Map();
const defaults = {OpenAI:"gpt-4.1-mini","Ollama Cloud":"gemma4:31b", Gemini:"gemini-2.5-flash",Groq:"llama-3.3-70b-versatile"};
let current, busy=false, loading=false;
let thread="", grant=null, total=0, actionCount=0, more=false, revision=0;
function showUsage(s,last=false){
  const percent=s.budget?Math.min(100,Math.round(100*s.used/s.budget)):0;
  $("meter").value=percent;
  $("windowSize").value=String(s.tokens);
  note("contextStats",(last?"Ultima richiesta":"Stima per il prossimo turno")+" · "+percent+
    "% del budget storico · "+s.recent+" turni integrali · "+s.older+" in archivio · "+s.extracts+" estratti");
  $("extractBox").hidden=!s.extracts;
  note("extracts",s.preview.map(x=>"#"+x.seq+" · Tu: "+x.user+"\nAgente: "+x.answer).join("\n\n"));
}
async function loadWindow(tokens){
  const rev=revision,local=current.provider==="Ollama";
  const choices=local?[4096,8192,16384,32768]:[4096,8192,16384,32768,65536,131072];
  $("windowSize").replaceChildren(...choices.map(n=>new Option(n.toLocaleString("it-IT")+" token",n)));
  const s=await request("/context",{...profile(),tokens});
  if(rev!==revision)return;
  showUsage(s);
  note("windowHint",local?"Automatica · Più contesto richiede più RAM o VRAM. Il limite effettivo dipende dal modello.":"Automatica · Budget stimato. Verifica il limite del modello e i costi del provider.");
}
$("windowSize").onchange=async()=>{
  loading=true;controls();
  try{await loadWindow(Number($("windowSize").value));}
  catch{note("contextStats","Configurazione non salvata. Riapri la chat.",true);}
  finally{loading=false;controls();}
};
function profile(){
  return {provider:current.provider,model:current.model,thread};
}
function revoke(){
  const old=grant;
  grant=null;
  if(old)request("/revoke",{token:old.token}).catch(()=>{});
  $("mode").value="";
  $("revoke").hidden=true;
  $("pick").disabled=true;
  note("scope","Nessun accesso ai file.");
  note("warning","");
  document.querySelectorAll(".save").forEach(el=>el.remove());
}
function reset(){
  window.stopCycles?.();
  revision++;
  $("windowSize").disabled=true;
  $("windowSize").replaceChildren();
  $("meter").value=0;
  $("extractBox").hidden=true;
  note("extracts","");note("contextStats","Seleziona un modello.");note("windowHint","");
  revoke();
  thread="";
  total=actionCount=0;
  more=false;
  $("threads").replaceChildren();
  $("task").value="";
  if(current)chats.delete(channel(current));
}
async function restore(selected){
  const rev=revision;
  loading=true;controls();
  try{
    const list=await request("/threads",profile());
    if(rev!==revision)return;
    const match=selected?list.find(x=>x.id===selected):list[0];
    const draftKey="goef-draft:"+channel(current);
    thread=match?.id||(!selected&&sessionStorage.getItem(draftKey))||crypto.randomUUID();
    sessionStorage.setItem(draftKey,thread);
    $("threads").replaceChildren();
    if(!match)$("threads").add(new Option("Nuova conversazione",thread));
    list.forEach(t=>$("threads").add(new Option(t.title+" · "+t.turns,t.id)));
    $("threads").value=thread;
    total=match?.turns||0;actionCount=match?.actions||0;
    const items=match?await request("/history",profile()):[];
    if(rev!==revision)return;
    await loadWindow();
    if(rev!==revision)return;
    chats.set(channel(current),items);
    more=items.length<total;
    draw();
  }catch{note("status","Impossibile aprire la cronologia.",true);thread="";}
  finally{loading=false;controls();}
}
$("threads").onchange=()=>{
  const selected=$("threads").value;
  reset();draw();restore(selected);
};
$("older").onclick=async()=>{
  const items=chats.get(channel(current));
  loading=true;controls();
  try{
    const page=await request("/history",{...profile(),before:items[0].seq});
    const old=$("stream").scrollHeight;
    items.unshift(...page);
    more=page.length>0&&items.length<total;
    draw();$("stream").scrollTop=$("stream").scrollHeight-old;
  }catch{note("status","Lettura cronologia fallita.",true);}
  finally{loading=false;controls();}
};
$("revoke").onclick=revoke;
$("mode").onchange=()=>{
  const mode=$("mode").value;
  revoke();$("mode").value=mode;
  $("pick").disabled=!mode;
  if(mode)note("warning",current.provider==="Ollama"?
    "Scegli una cartella dedicata. Le letture sono registrate sul PC.":
    "Attenzione: nomi e contenuti letti possono essere inviati a "+current.provider+".");
};
$("pick").onclick=async()=>{
  const mode=$("mode").value;
  if(!mode||!current)return;
  if(current.provider!=="Ollama"&&!confirm("Consentire l’invio dei file letti a "+current.provider+"?"))return;
  revoke();loading=true;controls();
  try{
    const result=await request("/grant",{...profile(),mode});
    if(!result.token)return;
    grant=result;
    $("mode").value=mode;
    $("revoke").hidden=false;
    note("scope",result.path);
    note("warning","Accesso per un’ora · "+nameOf(current.provider)+
      (mode==="write"?" · Conferma ogni scrittura":" · Sola lettura"));
  }catch(err){note("warning",err.message);}
  finally{loading=false;controls();draw();}
};
function preview(parent,r){
  const access=grant;
  const btn=row(parent,"button",r.result.overwrite?"Verifica sostituzione":"Verifica nuovo file");
  btn.className="save";
  btn.onclick=async()=>{
    if(!access||access!==grant||busy||loading)return;
    if(!confirm((r.result.overwrite?"Sostituire tutto il contenuto di ":"Creare ")+access.path+
      "/"+r.value.path+"?\n\nControlla il testo completo nella ricevuta prima di confermare."))return;
    btn.disabled=true;
    try{
      const saved=await request("/save",{...profile(),token:access.token,ticket:r.result.ticket});
      note("status","File salvato: "+saved.path);
      r.result.status="SAVED";
      r.result.digest=saved.digest;
      draw();
    }catch{note("status","Scrittura bloccata. Verifica permessi, scadenza e modifiche al file.",true);}
  };
}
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
  for(const id of ["new","provider","model","models","key","apply","forget","refresh","older","threads"])
    $(id).disabled=busy||loading;
  $("send").disabled=busy||loading||!current||!thread;
  $("windowSize").disabled=busy||loading||!current||!thread;
  $("mode").disabled=busy||loading||!current||!thread;
  $("pick").disabled=$("mode").disabled||!$("mode").value;
  $("older").hidden=!more;
  $("new").disabled=busy||loading||!current;
  $("task").disabled=busy;
  $("dot").classList.toggle("ok",!!current);
}
function row(parent,tag,text){
  const el=document.createElement(tag);
  el.textContent=text;
  parent.append(el);
  return el;
}
function message(user,answer,access){
  const wrap=row($("stream"),"article","");
  if(user){
    wrap.className="user";
    row(wrap,"div",user);
  }else{
    row(wrap,"strong","GOEF  ·  "+current.model);
    row(wrap,"div",answer.answer);
    for(const r of answer.receipts){
      if(r.tool==="sum"||r.tool==="count"||r.tool==="skill"){
        const value=typeof r.result==="object"?JSON.stringify(r.result):String(r.result);
        row(wrap,"p",r.tool+" · "+value.slice(0,200)+(value.length>200?"…":""));
      }
    }
    const d=row(wrap,"details","");
    row(d,"summary","Piano, limiti e ricevute ("+answer.receipts.length+")");
    if(grant&&access===grant.token){
      for(const r of answer.receipts)if(r.tool==="write_file"&&r.result.status==="PENDING"){
        d.open=true;
        row(d,"pre",r.value.path+"\n"+r.value.content);
        preview(d,r);
      }
    }
    row(d,"pre",answer.goal+" · "+answer.plan+"\nLimiti: "+answer.limits+
      "\nID: "+answer.id+"\n"+JSON.stringify(answer.receipts,(key,val)=>key==="ticket"?undefined:val,2));
  }
}
function draw(){
  $("stream").querySelectorAll("article").forEach(el=>el.remove());
  const history=current?chats.get(channel(current))||[]:[];
  $("intro").hidden=!!history.length;
  for(const t of history){message(t.user);message(null,t.reply,t.access);}
  note("limit",current?(current.provider==="Ollama"&&!grant?"1 azione":"4 azioni"):"—");
  note("turns",total);
  note("actions",actionCount);
  note("active",current?nameOf(current.provider):"Configura un modello");
  note("modelName",current?.model||"");
  $("stream").scrollTop=$("stream").scrollHeight;
  controls();
}
function edit(){
  reset();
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
  reset();
  current={provider,model,key};
  configs.set(provider,current);
  note("status","");
  note("info",local?"Configurazione locale attiva.":"Profilo in memoria. La chiave sarà verificata al primo invio.");
  $("panel").classList.remove("open");
  draw();return restore();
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
    if(first)await apply();
    else if(current?.provider==="Ollama"&&!list.includes(current.model)){reset();current=null;draw();}
  }catch{
    note("connection","Nessun modello disponibile. Avvia Ollama, verifica i modelli installati e premi Aggiorna.",true);
    if(current?.provider==="Ollama"){reset();current=null;}
    draw();
    $("panel").classList.add("open");
  }finally{loading=false;controls();}
}
$("settings").onclick=()=>$("panel").classList.toggle("open");
$("provider").onchange=edit;
$("refresh").onclick=()=>scan();
$("apply").onclick=apply;
for(const id of ["model","models","key"])$(id).oninput=()=>{reset();current=null;draw();note("info","Applica le modifiche per continuare.");};
$("forget").onclick=()=>{
  configs.delete($("provider").value);
  $("key").value="";
  reset();current=null;draw();note("info","Chiave dimenticata.");
};
$("new").onclick=()=>{
  reset();note("status","");draw();restore("new");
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
  if(!current||busy||loading||!task||!thread)return;
  busy=true;controls();
  const id=channel(current), history=chats.get(id)||[];
  $("intro").hidden=true;
  message(task);$("task").value="";
  $("stream").scrollTop=$("stream").scrollHeight;
  const start=Date.now();
  function tick(){note("status","GOEF in elaborazione · "+Math.floor((Date.now()-start)/1000)+" s");}
  tick();const timer=setInterval(tick,1000);
  try{
    const token=grant?.token;
    const reply=await request("/chat",{...current,task,thread,token,share:!!token});
    if(reply.phase!=="done")throw Error("Turno incompleto");
    if(reply.context_usage){showUsage(reply.context_usage,true);delete reply.context_usage;}
    history.push({user:task,reply,access:token});
    total++;actionCount+=reply.receipts.length;
    window.notifyModules?.();
    const option=$("threads").selectedOptions[0];
    option.textContent=(total===1?task.slice(0,60):option.textContent.replace(/ · [0-9]+$/,""))+" · "+total;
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
