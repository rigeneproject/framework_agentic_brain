"use strict";
(()=>{
const titles=["Genoma ed epigenoma","Obiettivi evolutivi","Aree cerebrali","Grafo delle skill","Rete dei plugin","Attività pianificate","Algoritmi","Memoria associativa"];
const dialog=$("modules"),body=$("mbody"), nav=$("mnav");
let data, index=0, working=false, timer=null, next=0, duration=0, creative=false;
const scope=()=>current&&thread?profile():{provider:"Studio",model:"offline",thread:"sandbox"};
const title=t=>row(body,"h3",t);
const explain=t=>row(body,"p",t);
const code=x=>row(body,"pre",typeof x==="string"?x:JSON.stringify(x,null,2));
const date=t=>new Date(t*1000).toLocaleString("it-IT");
function button(parent,label,fn,main=false){
  const btn=row(parent,"button",label);
  btn.onclick=fn;
  if(main)btn.className="primary";
  return btn;
}
function line(name,desc){
  const r=row(body,"div","");r.className="mrow";
  if(name){
    const l=row(r,"div","");row(l,"strong",name);
    if(desc)row(l,"p",desc);
  }
  return r;
}
function select(parent,items,label){
  const el=row(parent,"select","");
  el.setAttribute("aria-label",label);
  for(const entry of items)el.add(new Option(entry,entry));
  return el;
}
function stats(...values){
  const r=row(body,"div","");r.className="stats";
  for(const v of values)row(r,"span",v);
}
function graph(nodes,edges,labels=new Map()){
  const ns="http://www.w3.org/2000/svg";
  function make(tag,attrs,parent){
    const node=document.createElementNS(ns,tag);
    for(const [k,v] of Object.entries(attrs))node.setAttribute(k,v);
    parent.append(node);return node;
  }
  const small=nodes.length<=2;
  const svg=make("svg",{viewBox:small?"0 0 720 88":"0 0 720 284",class:"network",role:"img","aria-label":titles[index]},body);
  const pts=new Map();
  nodes.forEach((v,i)=>{
    const a=2*Math.PI*i/nodes.length-Math.PI/2;
    pts.set(v,small?[nodes.length===1?360:155+i*410,44]:[360+246*Math.cos(a),142+112*Math.sin(a)]);
  });
  const marker=make("marker",{id:"arr",markerWidth:7,markerHeight:7,refX:6,refY:3,orient:"auto"},make("defs",{},svg));
  make("path",{d:"M0 0L6 3L0 6Z",fill:"#528b80"},marker);
  for(const [a,b,caption] of edges){
    if(!pts.has(a)||!pts.has(b)||a===b)continue;
    const [x,y]=pts.get(a),[u,v]=pts.get(b);
    const t=Math.min(0.7,1/Math.max(Math.abs(x-u)/63,Math.abs(y-v)/17));
    make("line",{x1:x,y1:y,x2:u+(x-u)*t,y2:v+(y-v)*t,stroke:"#85b9ae","stroke-width":1.5,"marker-end":"url(#arr)"},svg);
    if(small&&caption)make("text",{x:360,y:33,class:"netlabel"},svg).textContent=caption.slice(0,34);
  }
  for(const [v,[x,y]] of pts){
    make("rect",{x:x-62,y:y-15,width:124,height:30,rx:9,fill:"white",stroke:"#7eb6aa"},svg);
    const label=make("text",{x,y:y+4.5,class:"netlabel"},svg);
    const display=labels.get(v)||String(v);
    label.textContent=display.length>17?display.slice(0,15)+"…":display;
    make("title",{},label).textContent=display;
  }
}
function stop(){
  clearInterval(timer);timer=null;
  $("openModules").firstChild.textContent="Moduli ";
}
window.stopCycles=stop;
async function execute(op="view",args={},auto=false){
  if(working||busy||loading)return;
  working=true;
  const target=scope(),key=JSON.stringify(target);
  note("mstatus",op==="cycle"?"Elaborazione del ciclo…":"");
  try{
    const version=auto?(await request("/modules",target)).config.version:data?.config.version;
    if(auto&&(!timer||key!==JSON.stringify(scope())))return;
    const updated=await request("/modules",{...target,op,version,...args});
    if(key!==JSON.stringify(scope()))return;
    data=updated;
    if(dialog.open){
      render();
      if(op==="try"||op==="compute"||op==="pipeline"){
        title("Risultato");code(data.result);body.lastElementChild.scrollIntoView({block:"nearest"});
      }else if(op!=="view")note("mstatus",op==="cycle"?"Ciclo completato.":"Modifica registrata.");
    }
  }catch{
    if(auto)stop();
    note("mstatus","Operazione interrotta. Verifica dati, STOP e disponibilità. Riapri i moduli per aggiornare lo stato.",true);
    if(auto)note("status","Ciclo GOEF interrotto per errore.",true);
  }finally{working=false;}
}
window.notifyModules=()=>{if(dialog.open)setTimeout(()=>execute(),100);};
$("openModules").onclick=()=>{
  if(loading||busy||working)return note("status","Attendi il completamento del turno.");
  dialog.showModal();body.replaceChildren();execute();
};
$("closeModules").onclick=()=>dialog.close();
titles.forEach((t,i)=>{
  const btn=button(nav,t,()=>{if(data&&!working){index=i;note("mstatus","");render();$("mcontent").scrollTop=0;}});
  const n=document.createElement("span");n.textContent="0"+(i+1);btn.prepend(n);
});
function render(){
  const c=data.config,events=data.events;
  body.replaceChildren();
  note("mprofile",scope().provider+" · "+scope().model+" · "+(current&&thread?"Chat corrente":"Laboratorio separato"));
  [...nav.children].forEach((el,i)=>el.classList.toggle("selected",i===index));
  row(body,"h2",titles[index]);
  if(index===0){
    explain("Il genoma è in sola lettura. Le proposte provengono dai turni completati e dalle valutazioni. Le strategie approvate orientano i prossimi turni di questa chat.");
    stats("Genoma v"+data.genome.version+" verificato","Epigenoma · "+c.history.length+" revisioni",Object.keys(c.proposals).length+" proposte");
    title("Adattamenti");
    if(!c.active.length&&!Object.keys(c.proposals).length)explain("Completa un turno o valuta un episodio per generare una proposta.");
    for(const n of c.active)button(line(data.advice[n],"Attiva"),"Annulla",()=>execute("rollback",{name:n}));
    for(const [name,v] of Object.entries(c.proposals)){
      const r=line(data.advice[name],"Origine "+v.source+" · "+date(v.at));
      button(r,"Approva",()=>execute("approve",{name}),true);
      button(r,"Scarta",()=>execute("reject",{name}));
    }
    title("Istruzioni fisse");
    line("Identità",data.genome.identity);
    line("Missione",data.genome.mission);
    line("Principi",data.genome.principles.join(" · "));
    line("Vincoli dell’agente",data.genome.constraints.join(" · "));
    line("Capacità di base",data.genome.capabilities.join(" · "));
    explain("Solo l’operatore può programmare cicli locali o autorizzare accessi aggiuntivi.");
    line("Strategie di base",data.epigenome.strategies.join(" · "));
    if(c.history.length){title("Revisioni");for(const h of c.history.slice(-12).reverse())line("v"+h.revision+" · "+(h.enabled?"Attivazione":"Ripristino"),data.advice[h.name]+" · "+date(h.at));}
  }else if(index===1){
    explain("Scegli una priorità per vincolare il piano dei prossimi turni. Le valutazioni manuali riguardano gli ultimi 100 episodi e non sostituiscono gli esperimenti di validazione.");
    button(line("Priorità",c.focus||"Scelta del modello"),"Automatica",()=>execute("focus",{name:""}));
    graph(data.goals.map(x=>x.id),data.goals.flatMap(x=>x.depends.map(d=>[d,x.id])));
    for(const goal of data.goals){
      const samples=events.filter(e=>e.goal===goal.id);
      const scores=samples.map(e=>c.feedback[e.id]).filter(x=>typeof x==="boolean");
      const r=line(goal.id+" · "+goal.parent,goal.metric+" · obiettivo "+goal.target+"% · "+goal.experiment+
        " · "+samples.length+" turni · utili "+scores.filter(Boolean).length+"/"+scores.length);
      button(r,c.focus===goal.id?"Prioritario":"Scegli",()=>execute("focus",{name:goal.id}),c.focus===goal.id);
    }
  }else if(index===2){
    explain("Dieci aree funzionali. I ruoli modificabili guidano lo stesso modello. Le procedure del runtime restano obbligatorie.");
    graph(data.areas.map(x=>x.id),data.areas.flatMap(x=>x.to.map(y=>[x.id,y])));
    if(c.last){
      title("Ultimo turno");
      stats("Obiettivo · "+c.last.goal,c.last.recalled+" episodi richiamati",c.last.roles.length+" ruoli richiesti");
      line("Strumenti",c.last.tools.join(", ")||"Nessuna azione richiesta");
      line("Strategie epigenetiche",c.last.strategies.join(" · ")||"Profilo di base");
    }
    for(const a of data.areas){
      const role=data.roles[a.id],on=c.roles.includes(a.id);
      const r=line(a.id,role||a.responsibility+" · "+a.mechanism);
      if(role)button(r,on?"Disattiva":"Attiva",()=>execute("role",{name:a.id}),!on);
    }
  }else if(index===3){
    explain("Combina trasformazioni testuali in ordine. Ogni candidata supera quattro verifiche di composizione prima della revisione umana. Puoi riutilizzare le fusioni attive.");
    const entries=Object.entries(c.skills), all=data.base.concat(Object.keys(c.skills));
    if(all.length>10)explain("Il grafico mostra i primi 10 nodi. Tutte le fusioni sono elencate sotto.");
    graph(all.slice(0,10),entries.flatMap(([n,v])=>v.parents.map(p=>[p,n])));
    if(data.enabled.length){
      const r=line(), a=select(r,data.enabled,"Prima skill"), b=select(r,data.enabled,"Seconda skill");
      b.selectedIndex=1;
      button(r,"Fondi",()=>execute("fuse",{name:a.value,other:b.value}),true);
    }
    for(const [name,v] of entries){
      const r=line(name,"v"+v.version+" · "+v.tests+"/4 prove · "+(v.enabled?"Attiva":"In quarantena"));
      button(r,v.enabled?"Disattiva":"Abilita",()=>execute("skill",{name}));
    }
    title("Prova in laboratorio");
    const s=select(body,all,"Skill da provare");
    s.selectedIndex=all.length-1;
    const input=row(body,"textarea","GOEF   sviluppa GOEF");input.setAttribute("aria-label","Testo di prova");
    button(body,"Prova skill",()=>execute("try",{name:s.value,text:input.value}),true);
  }else if(index===4){
    explain("I plugin consentiti passano dal controllo GOEF. Abilitare uno strumento file richiede anche il permesso sulla cartella. I connettori esterni non configurati restano esclusi.");
    const names=Object.keys(data.tools);
    const enabled=names.filter(n=>!c.disabled.includes(n)&&(!n.includes("file")||(grant&&(n!=="write_file"||grant.mode==="write"))));
    graph(["GOEF",...names],enabled.map(n=>["GOEF",n]).concat(enabled.includes("skill")&&enabled.includes("count")?[["skill","count"]]:[]));
    for(const [name,label] of Object.entries(data.tools)){
      const off=c.disabled.includes(name);
      const r=line(label+" · "+name,off?"Disattivato":enabled.includes(name)?"Disponibile":"Permesso cartella necessario");
      button(r,off?"Abilita":"Disattiva",()=>execute("plugin",{name}),off);
    }
    if(enabled.includes("count")&&data.enabled.length){
      title("Processo · skill → conteggio");
      const sel=select(body,data.enabled,"Skill di ingresso");
      const input=row(body,"textarea","uno due uno");input.setAttribute("aria-label","Testo del processo");
      button(body,"Esegui processo",()=>execute("pipeline",{name:sel.value,text:input.value}),true);
    }
  }else if(index===5){
    explain("Il ciclo locale controlla l’integrità, analizza gli episodi, cerca connessioni e valuta la copertura degli obiettivi. Genera al massimo una fusione per ciclo. Nessuna promozione automatica.");
    graph(Object.keys(data.jobs),Object.entries(data.jobs).flatMap(([n,deps])=>deps.map(d=>[d,n])));
    stats(timer?"Attivo · "+new Date(next).toLocaleTimeString():"In pausa","Ultimi "+c.cycles.length+" cicli registrati");
    if(!timer){
      const s=select(body,["5 minuti","15 minuti","30 minuti","60 minuti"],"Frequenza");
      s.selectedIndex=2;
      const check=document.createElement("input");check.type="checkbox";check.id="localCreative";
      if(scope().provider==="Ollama"){
        const lab=row(body,"label","Usa anche Ollama locale per le ipotesi (almeno 2 episodi)");
        lab.prepend(check);
      }
      const r=line();
      button(r,"Esegui una volta",()=>execute("cycle",{creative:check.checked}));
      button(r,"Attiva ciclo",()=>{
        if(!confirm("Avviare il ciclo ogni "+s.value+" per questa chat mentre la scheda è aperta?"))return;
        duration=parseInt(s.value)*60000;creative=check.checked;next=Date.now()+duration;
        timer=setInterval(()=>{
          if(Date.now()>=next&&!busy&&!loading&&!working){
            next=Date.now()+duration;execute("cycle",{creative},true);
          }
        },5000);
        $("openModules").firstChild.textContent="Moduli ● ";render();
      },true);
    }else button(body,"Ferma ciclo",()=>{stop();render();},true);
    explain("La pianificazione termina cambiando profilo, conversazione o chiudendo la scheda. Una scheda sospesa può ritardare il ciclo. Il lavoro già iniziato può concludersi.");
    for(const item of c.cycles.slice(0,4)){
      const v=item.results;
      title(date(item.at));
      stats("Integrità "+v.integrità,v.osservazione+" episodi",v.associazioni+" legami",v.consolidamento+" ipotesi");
      line("Fusione",v.fusione);
      line("Obiettivo · "+v.obiettivo,v["episodi pertinenti"]+" episodi pertinenti");
    }
  }else if(index===6){
    explain("Esegui direttamente le stesse funzioni Python del runtime. Nessuna chiamata a un modello.");
    const ops=["sum","count","metrics","goal"].filter(n=>!c.disabled.includes(n));
    if(!ops.length)return explain("Riabilita un plugin deterministico.");
    const op=select(body,ops,"Operazione");
    const input=row(body,"textarea","");input.setAttribute("aria-label","Valore da elaborare");
    op.onchange=()=>{input.value={sum:"17, 25",count:"Uno due tre",metrics:"E001",goal:"learning"}[op.value];};
    op.onchange();
    button(body,"Calcola",()=>{
      let value=input.value;
      if(op.value==="sum"){
        if(!/^\s*-?\d+(?:\s*,\s*-?\d+)*\s*$/.test(value))return note("mstatus","Inserisci interi separati da virgole.",true);
        value=value.split(",").map(Number);
      }
      execute("compute",{name:op.value,value});
    },true);
  }else{
    explain("Parole condivise tra le richieste creano legami tra episodi. Le ipotesi sono da verificare. Solo i tag pertinenti possono essere richiamati dal ruolo associativo.");
    stats(events.length+" episodi",data.edges.length+" legami",c.ideas.length+" ipotesi");
    if(events.length)graph(events.slice(0,10).map(e=>e.id),data.edges,new Map(events.map(e=>[e.id,"#"+e.id+" "+(e.tags[0]||e.goal)])));
    if(events.length>10)explain("Grafo degli ultimi dieci episodi. Massimo 150 legami recenti.");
    const r=line();
    button(r,"Rielabora",()=>execute("cycle"),true);
    if(scope().provider==="Ollama"&&events.length>=2)button(r,"Genera ipotesi con Ollama",()=>execute("cycle",{creative:true}));
    explain("Rielabora esegue il ciclo completo, inclusa la fusione di una skill candidata.");
    for(const idea of c.ideas.slice(0,6))line(idea.status+" · "+idea.sources.join(" + "),idea.text);
    title("Episodi recenti");
    for(const e of events){
      const r=line("#"+e.id+" · "+e.goal+" · "+e.kind,e.tags.join(", ")+" · "+e.tools.join(", "));
      for(const ok of [true,false])button(r,ok?"Utile":"Da correggere",()=>execute("feedback",{name:e.id,ok}),c.feedback[e.id]===ok);
    }
    if(data.edges.length){title("Connessioni");for(const [a,b,t] of data.edges.slice(0,15))line(a+" ↔ "+b,t);}
  }
}
})();
