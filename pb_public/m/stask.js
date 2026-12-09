/* VELESSTROY — часть программы «Задачи (доска)» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
const STK={status:"open",q:"",pre:null,draft:null,cur:null};
const stUrl=t=>location.origin+"/t.html?t="+encodeURIComponent(t);
const stPh=(t,n)=>"/api/vs/pub/stask/"+encodeURIComponent(t)+"/photo/"+encodeURIComponent(n);
function stNew(sh){const pre={steps:[]};
  if(sh&&sh.id){const o=shipObj(sh),rs=jarr(sh.resource_ids);pre.title="Погрузка: "+(sh.vehicle||"")+(o.nums.length?" · заявка № "+o.nums.join(", "):"");pre.place=o.objects.join(", ");pre.shipment=sh.id;pre.requests=o.nums.join(", ");
    pre.crane=rs.map(id=>(S.data.resources||[]).find(r=>r.id===id)).filter(r=>r&&r.category==="crane").map(r=>r.name).join(", ");
    pre.crew=rs.map(id=>(S.data.resources||[]).find(r=>r.id===id)).filter(r=>r&&r.category==="worker").map(r=>r.name).join(", ");
    pre.steps=jarr(sh.lines).map(l=>({what:l.material,qty:String(l.qty==null?"":l.qty),unit:l.unit||"",from:l.place||"",to:sh.vehicle||"",ph:[],nf:[]}))}
  STK.pre=pre;location.hash="#/stask/new"}
async function vStask(id){if(!dshOk()){location.hash="#/home";return}
  if(id==="new"||(id&&id.startsWith("edit-")))return stForm(id==="new"?null:id.slice(5));
  if(id)return stView(id);
  $("#main").innerHTML=`<div class="row" style="justify-content:space-between;align-items:center"><h1 style="margin:0">📋 Задачи стропальщикам</h1>${can.write()?`<button class="btn p" id="stnew">＋ Новая задача</button>`:""}</div>
   <div class="muted" style="margin:4px 0 10px">По шагам: что грузить и сколько, откуда → куда, фото к каждому шагу. Отправка в MAX — фото со штампом, печать A4, ссылка для бригады с «✔ сделано».</div>
   <div class="tabs" style="margin-bottom:10px">${[["open","Открытые"],["done","Сделанные"],["cancelled","Отменённые"],["all","Все"]].map(t=>`<button class="${STK.status===t[0]?"on":""}" data-sts="${t[0]}">${t[1]}</button>`).join("")}</div>
   <div class="row"><input id="stq" class="grow" placeholder="🔎 № задачи, груз, бригада, место" value="${esc(STK.q)}" style="flex:1"><button class="btn" id="stgo">Найти</button></div>
   <div id="stl" style="margin-top:10px"><div class="muted">Загрузка…</div></div>`;
  {const b=$("#stnew");if(b)b.onclick=()=>stNew(null)}
  document.querySelectorAll("[data-sts]").forEach(b=>b.onclick=()=>{STK.status=b.dataset.sts;vStask()});
  const go=()=>{STK.q=$("#stq").value.trim();stList()};$("#stgo").onclick=go;$("#stq").onkeydown=e=>{if(e.key==="Enter")go()};
  await stList()}
async function stList(){const box=$("#stl");if(!box)return;let L=[];
  try{L=(await api("GET","/api/vs/stask?status="+STK.status+"&q="+encodeURIComponent(STK.q))).items||[]}catch(e){box.innerHTML=`<div class="banner red">${esc(e.message)}</div>`;return}
  // 1.9.74: таблица — главное крупно, второе мелко; статус только «отменена»; «нужно сделать» — кнопки; прочее — «⋯»
  const todo=t=>{const L=[];if(t.status==="cancelled")return L;if(t.status!=="done"){if((t.nophoto||[]).length)L.push(["ph","📷 Без фото: шаг "+t.nophoto.join(", "),"y"]);if(!t.done)L.push(["send","📤 Отправить бригаде","b"]);else L.push(["open","✔ Осталось шагов: "+(t.n-t.done),"g"])}return L};
  const need=L.filter(t=>todo(t).length).length;
  box.innerHTML=L.length?`<div class="card list"><div class="rq2bar"><span class="muted">${L.length} задач</span><span class="seg"><button type="button" class="${STK.need?"":"on"}" data-stw="all">Все ${L.length}</button><button type="button" class="${STK.need?"on":""}" data-stw="me">Ждут тебя ${need}</button></span></div>
   <div class="rq2 st2 rq2h"><div>Задача</div><div>Бригада</div><div>Ход работы</div><div>Нужно сделать</div><div></div></div><div id="st2b" class="${STK.need?"needonly":""}">${L.map(t=>{const T=todo(t);return `<a class="it rq2 st2 stc" href="#/stask/${t.id}" data-need="${T.length?1:0}" style="color:inherit;text-decoration:none">
     <div class="rq2a">${t.first?`<img class="sthb" src="${stPh(t.token,t.first)}" alt="" loading="lazy">`:`<span class="av" style="background:${avCol(t.title||String(t.no))}">📋</span>`}<div style="min-width:0"><div class="rq2t">№ ${t.no}</div><div class="rq2s">${esc(t.title||"—")}</div></div></div>
     <div style="min-width:0"><div class="rq2m">${esc(t.crew||"—")}</div><div class="rq2s">${esc([t.crane,t.place].filter(Boolean).join(" · "))}</div></div>
     <div style="min-width:0"><div class="stpr" style="margin:2px 0 4px"><i style="width:${t.n?Math.round(t.done/t.n*100):0}%"></i></div><div class="rq2s">шагов ${t.done} из ${t.n} · фото ${t.photos} · ${dt(t.created).slice(0,10)}${t.status==="cancelled"?` <span class="pill ${STS.cancelled[1]}">${STS.cancelled[0]}</span>`:t.status==="done"?" · ✔ сделано":""}</div></div>
     <div class="rq2c">${T.map(x=>`<button type="button" class="chip ${x[2]}" data-stdo="${x[0]}:${t.id}">${esc(x[1])}</button>`).join("")}</div>
     <button type="button" class="rq2x" data-stm="${t.id}" aria-label="Действия с задачей № ${t.no}">⋯</button></a>`}).join("")}</div></div>`:`<div class="empty">Задач нет${STK.status==="open"?" — нажмите «＋ Новая задача»":""}</div>`;
  box.querySelectorAll("[data-stw]").forEach(x=>x.onclick=()=>{STK.need=x.dataset.stw==="me";box.querySelectorAll("[data-stw]").forEach(y=>y.classList.toggle("on",y===x));$("#st2b").classList.toggle("needonly",STK.need)});
  box.querySelectorAll("[data-stdo]").forEach(b=>b.onclick=async e=>{e.preventDefault();e.stopPropagation();const [k,id]=b.dataset.stdo.split(":");location.hash="#/stask/"+id;
    if(k==="send")for(let i=0;i<30;i++){await new Promise(r=>setTimeout(r,150));const x=$("#stsh");if(x&&location.hash==="#/stask/"+id){x.click();break}}});
  box.querySelectorAll("[data-stm]").forEach(b=>b.onclick=e=>{e.preventDefault();e.stopPropagation();const t=L.find(x=>x.id===b.dataset.stm);if(!t)return;
    popMenu(b,[["open","📄 Открыть"],can.write()&&t.status!=="cancelled"?["edit","✏ Изменить"]:null,["link","🔗 Ссылка для бригады — скопировать"],["print","🖨 Печать A4"]].filter(Boolean),k=>{
      if(k==="open")location.hash="#/stask/"+t.id;else if(k==="edit")location.hash="#/stask/edit-"+t.id;else if(k==="print")window.open(stUrl(t.token)+"&print=1","_blank");
      else if(k==="link"){const u=stUrl(t.token);(navigator.clipboard?navigator.clipboard.writeText(u):Promise.reject()).then(()=>toast("Ссылка скопирована","ok")).catch(()=>prompt("Ссылка для бригады:",u))}})})}
async function stForm(id){let T=null;
  if(id){try{T=await api("GET","/api/vs/stask/one/"+encodeURIComponent(id))}catch(e){$("#main").innerHTML=`<div class="banner red">${esc(e.message)}</div>`;return}}
  let last={};try{last=JSON.parse(localStorage.getItem("vs_stask_last")||"{}")}catch(_){}
  const d=T?{...T,steps:T.steps.map(s=>({...s,nf:[]}))}:Object.assign({title:"",crew:last.crew||"",crane:last.crane||"",place:last.place||"",resp:last.resp||S.user.name||S.user.username||"",when:"",note:"",requests:"",steps:[]},STK.pre||{});
  STK.pre=null;if(!d.steps.length)d.steps.push({what:"",qty:"",unit:"",from:"",to:"",ph:[],nf:[]});
  STK.draft=d;const res=S.data.resources||[];const cr=res.filter(r=>r.category==="crane"),wk=res.filter(r=>r.category==="worker");
  $("#main").innerHTML=`<div class="row" style="justify-content:space-between"><a class="btn sm" href="#/stask${T?"/"+T.id:""}">← ${T?"К задаче":"К задачам"}</a></div>
   <h1>${T?"✏ Задача № "+T.no:"📋 Новая задача стропальщикам"}</h1>
   <div class="card"><h3 style="margin-top:0">Шапка</h3>
    <label class="f" for="sttl">Что делаем (коротко)</label><input id="sttl" value="${esc(d.title)}" placeholder="например: Погрузка КАМАЗ на Корпус 2" data-sug="strop_job">
    <div class="g2x"><div><label class="f" for="stcr">Бригада (кто)</label>${wk.length?`<div class="row" style="gap:6px;flex-wrap:wrap;margin-bottom:4px">${wk.map(w=>`<label class="btn sm"><input type="checkbox" data-stw value="${esc(w.name)}" ${d.crew.split(/,\s*/).includes(w.name)?"checked":""}> ${esc(w.name)}</label>`).join("")}</div>`:""}
      <input id="stcr" value="${esc(d.crew.split(/,\s*/).filter(n=>!wk.some(w=>w.name===n)).join(", "))}" placeholder="фамилии через запятую" data-sug="strop_who"></div>
     <div><label class="f" for="stcn">Техника / кран</label>${cr.length?`<select id="stcs"><option value="">— из списка —</option>${cr.map(c=>`<option ${d.crane===c.name?"selected":""}>${esc(c.name)}</option>`).join("")}</select>`:""}
      <input id="stcn" value="${esc(cr.some(c=>c.name===d.crane)?"":d.crane)}" placeholder="или вписать" style="margin-top:4px"></div></div>
    <div class="g2x"><div><label class="f" for="stpl">Место (где работаем)</label><div class="row"><input id="stpl" class="grow" style="flex:1" value="${esc(d.place)}" data-sug="strop_place"><button class="btn sm" id="stgeo" type="button">📍</button></div><div class="muted" id="stgeoo">${d.geo?`📍 <a href="${esc(d.geo)}" target="_blank" rel="noopener">на карте</a>`:""}</div></div>
     <div><label class="f" for="strs">Ответственный</label><input id="strs" value="${esc(d.resp)}" data-sug="strop_resp"></div></div>
    <div class="g2x"><div><label class="f" for="stwh">Когда</label><input id="stwh" value="${esc(d.when)}" placeholder="например: сегодня 14:00"></div><div><label class="f" for="strq">Заявки №</label><input id="strq" value="${esc(d.requests)}" placeholder="если по заявкам"></div></div>
    <label class="f" for="stnt">Примечание</label><textarea id="stnt" rows="2">${esc(d.note)}</textarea></div>
   <h3>Шаги</h3><div id="stst"></div>
   <div class="row" style="margin-top:8px"><button class="btn" id="stadd" type="button">＋ Шаг</button></div>
   <div class="row" style="margin-top:16px;position:sticky;bottom:70px;z-index:5"><button class="btn p grow" id="stsave">💾 СОХРАНИТЬ ЗАДАЧУ</button></div>`;
  sugAttach($("#main"));let geo=d.geo||"";
  $("#stgeo").onclick=()=>{if(!navigator.geolocation||!window.isSecureContext){$("#stgeoo").textContent="Место по GPS — только на https. Впишите словами.";return}
    $("#stgeoo").textContent="Определяю…";navigator.geolocation.getCurrentPosition(p=>{const la=p.coords.latitude.toFixed(6),lo=p.coords.longitude.toFixed(6);geo=`https://yandex.ru/maps/?pt=${lo},${la}&z=17&l=map`;
      $("#stgeoo").innerHTML=`📍 ${la}, ${lo} · <a href="${geo}" target="_blank" rel="noopener">на карте</a>`},()=>{$("#stgeoo").textContent="Не удалось определить место"},{enableHighAccuracy:true,timeout:15000})};
  const tok=T?T.token:"";
  const paint=()=>{$("#stst").innerHTML=d.steps.map((s,i)=>`<div class="card sts" data-sti="${i}"><div class="row" style="justify-content:space-between"><b>Шаг ${i+1}</b><span class="row" style="gap:4px">
      ${i?`<button class="btn sm" data-stu="${i}" type="button" aria-label="Выше">↑</button>`:""}${i<d.steps.length-1?`<button class="btn sm" data-std="${i}" type="button" aria-label="Ниже">↓</button>`:""}${d.steps.length>1?`<button class="btn sm r" data-stx="${i}" type="button">Убрать</button>`:""}</span></div>
     ${s.done_at?`<div class="pill g" style="margin:4px 0">✔ сделано ${dt(s.done_at)}${s.done_by?" · "+esc(s.done_by):""}</div>`:""}
     <label class="f">Что грузить</label><input data-k="what" value="${esc(s.what)}" placeholder="например: Труба 57х3,5" data-sug="strop_load">
     <div class="g3x"><div><label class="f">Сколько</label><input data-k="qty" value="${esc(s.qty)}" inputmode="decimal"></div><div><label class="f">Ед.</label><input data-k="unit" value="${esc(s.unit)}" placeholder="шт, т, м, пачка" data-sug="unit"></div><div></div></div>
     <div class="g2x"><div><label class="f">Откуда</label><input data-k="from" value="${esc(s.from)}" placeholder="ряд, участок, флажок" data-sug="strop_from"></div><div><label class="f">Куда</label><input data-k="to" value="${esc(s.to)}" placeholder="машина, объект, площадка" data-sug="strop_to"></div></div>
     <label class="f">Примечание</label><input data-k="note" value="${esc(s.note||"")}" placeholder="как цеплять, сколько за раз…">
     <label class="f">Фото (до 10) — что грузить</label><div class="stph">${s.ph.map((n,j)=>`<span><img src="${stPh(tok,n)}" alt="Фото ${j+1}"><button type="button" data-phx="${i}" data-j="${j}" aria-label="Убрать фото">✕</button></span>`).join("")}${s.nf.map((f,j)=>`<span><img src="${f.u}" alt="Новое фото ${j+1}"><button type="button" data-nfx="${i}" data-j="${j}" aria-label="Убрать фото">✕</button></span>`).join("")}</div>
     ${s.ph.length+s.nf.length<10?`<div class="row" style="margin-top:6px"><label class="btn sm acc">📷 Снять фото<input type="file" accept="image/*" capture="environment" data-stf="${i}" hidden></label><label class="btn sm">🖼 Из галереи (можно несколько)<input type="file" accept="image/*" multiple data-stf="${i}" hidden></label><span class="muted">${s.ph.length+s.nf.length} из 10</span></div>`:`<div class="muted">10 фото — больше нельзя</div>`}</div>`).join("");
    const box=$("#stst");sugAttach(box);
    box.querySelectorAll("[data-sti]").forEach(c=>{const i=+c.dataset.sti;c.querySelectorAll("[data-k]").forEach(inp=>inp.oninput=()=>{d.steps[i][inp.dataset.k]=inp.value})});
    box.querySelectorAll("[data-stu]").forEach(b=>b.onclick=()=>{const i=+b.dataset.stu;[d.steps[i-1],d.steps[i]]=[d.steps[i],d.steps[i-1]];paint()});
    box.querySelectorAll("[data-std]").forEach(b=>b.onclick=()=>{const i=+b.dataset.std;[d.steps[i+1],d.steps[i]]=[d.steps[i],d.steps[i+1]];paint()});
    box.querySelectorAll("[data-stx]").forEach(b=>b.onclick=()=>{d.steps.splice(+b.dataset.stx,1);paint()});
    box.querySelectorAll("[data-phx]").forEach(b=>b.onclick=()=>{d.steps[+b.dataset.phx].ph.splice(+b.dataset.j,1);paint()});
    box.querySelectorAll("[data-nfx]").forEach(b=>b.onclick=()=>{d.steps[+b.dataset.nfx].nf.splice(+b.dataset.j,1);paint()});
    box.querySelectorAll("[data-stf]").forEach(inp=>inp.onchange=async()=>{const s=d.steps[+inp.dataset.stf];for(const f0 of [...inp.files]){if(s.ph.length+s.nf.length>=10){toast("В шаге не больше 10 фото","err");break}
      const f=await shrink(f0);s.nf.push({f,u:URL.createObjectURL(f)})}paint()})};
  paint();
  $("#stadd").onclick=()=>{const p=d.steps[d.steps.length-1]||{};d.steps.push({what:"",qty:"",unit:"",from:p.from||"",to:p.to||"",ph:[],nf:[]});paint();const l=[...document.querySelectorAll("[data-sti]")].pop();if(l){l.scrollIntoView({behavior:"smooth"});const w=l.querySelector('[data-k="what"]');if(w)w.focus()}};
  $("#stsave").onclick=e=>act(e.target,async()=>{
    const crew=[...document.querySelectorAll("[data-stw]:checked")].map(x=>x.value).concat($("#stcr").value.split(/,\s*/).map(x=>x.trim()).filter(Boolean)).join(", ");
    const crane=[($("#stcs")||{value:""}).value,$("#stcn").value.trim()].filter(Boolean).join(", ");
    const steps=d.steps.filter(s=>(s.what||"").trim()||s.ph.length||s.nf.length);
    if(!steps.length)throw new Error("Добавьте хотя бы один шаг: что грузить и сколько.");
    {const np=steps.map((s,i)=>s.ph.length+s.nf.length?0:i+1).filter(Boolean);if(np.length&&!confirm(`Без фото: шаг ${np.join(", ")}. Бригада не увидит, что грузить.\nСохранить так? (фото можно добавить потом в карточке задачи)`))return}
    const data={id:T?T.id:"",title:$("#sttl").value,crew,crane,place:$("#stpl").value,resp:$("#strs").value,when:$("#stwh").value,requests:$("#strq").value,note:$("#stnt").value,geo,shipment:d.shipment||"",
      steps:steps.map(s=>({sid:s.sid||"",what:s.what,qty:s.qty,unit:s.unit,from:s.from,to:s.to,note:s.note||"",ph:s.ph}))};
    const fd=new FormData();fd.append("data",JSON.stringify(data));steps.forEach((s,i)=>s.nf.forEach(x=>fd.append("f"+i,x.f,x.f.name||"foto.jpg")));
    toast("Сохраняю"+(steps.some(s=>s.nf.length)?" и загружаю фото…":"…"));
    const r=await api("POST","/api/vs/stask/save",fd,true);
    try{localStorage.setItem("vs_stask_last",JSON.stringify({crew,crane,place:data.place,resp:data.resp}))}catch(_){}
    STK.draft=null;location.hash="#/stask/"+r.id},"Задача сохранена")}
async function stView(id){let T;try{T=await api("GET","/api/vs/stask/one/"+encodeURIComponent(id))}catch(e){$("#main").innerHTML=`<div class="banner red">${esc(e.message)}</div>`;return}
  STK.cur=T;const W=can.write(),live=T.status!=="cancelled";
  $("#main").innerHTML=`<div class="row" style="justify-content:space-between;flex-wrap:wrap;gap:6px"><a class="btn sm" href="#/stask">← К задачам</a>
    <span class="row" style="gap:6px;flex-wrap:wrap">${live?`<button class="btn p" id="stsh">📤 Отправить (MAX и др.)</button><button class="btn" id="stmax">MAX — текст и ссылка</button>`:""}<button class="btn" id="stlnk">🔗 Ссылка для бригады</button><button class="btn" id="stpr">🖨 Печать A4</button>
    ${W&&live?`<a class="btn" href="#/stask/edit-${T.id}">✏ Изменить</a><button class="btn r" id="stcan">Отменить</button>`:""}${W&&!live?`<button class="btn" id="stret">↩ Вернуть</button>`:""}</span></div>
   <h1>📋 Задача № ${T.no} <span class="pill ${STS[T.status][1]}">${STS[T.status][0]}</span></h1>${T.title?`<div style="font-size:18px;font-weight:700;margin:-6px 0 8px">${esc(T.title)}</div>`:""}
   <div class="card"><div class="kv">${[["Бригада",T.crew],["Техника / кран",T.crane],["Место",T.place],["Ответственный",T.resp],["Когда",T.when],["Заявки №",T.requests],["Примечание",T.note],["Создал",T.by_name+", "+dt(T.created)]].filter(x=>x[1]).map(x=>`<div class="muted">${x[0]}</div><div>${esc(x[1])}</div>`).join("")}
     ${T.geo?`<div class="muted">На карте</div><div><a href="${esc(T.geo)}" target="_blank" rel="noopener">📍 открыть</a></div>`:""}</div>
    <div class="stpr" style="margin-top:10px"><i style="width:${T.n?Math.round(T.done/T.n*100):0}%"></i></div><div class="muted">сделано шагов: ${T.done} из ${T.n}</div></div>
   ${T.steps.map((s,i)=>`<div class="card sts ${s.done_at?"ok":""}"><div class="row" style="justify-content:space-between;gap:8px;align-items:flex-start"><div><div class="muted">Шаг ${i+1} из ${T.n}</div>
      <div style="font-size:18px;font-weight:800">${esc(s.what||"—")}${s.qty?` — ${esc(s.qty)} ${esc(s.unit)}`:""}</div>${s.from||s.to?`<div>📍 ${esc(s.from||"…")} → ${esc(s.to||"…")}</div>`:""}${s.note?`<div class="muted">${esc(s.note)}</div>`:""}</div>
      ${W&&live?`<label class="btn ${s.done_at?"g":""}" style="white-space:nowrap"><input type="checkbox" data-sdn="${i}" ${s.done_at?"checked":""}> ✔ сделано</label>`:s.done_at?`<span class="pill g">✔ сделано</span>`:""}</div>
     ${s.done_at?`<div class="muted">✔ ${dt(s.done_at)}${s.done_by?" · "+esc(s.done_by):""}</div>`:""}
     ${s.ph.length?`<div class="stph view">${s.ph.map((n,j)=>`<a href="${stPh(T.token,n)}?st=1" target="_blank" rel="noopener"><img src="${stPh(T.token,n)}?st=1" alt="Шаг ${i+1}, фото ${j+1}" loading="lazy"></a>`).join("")}</div>`:`<div class="banner yellow" style="margin-top:6px">📷 У шага нет фото — бригада не увидит, что грузить.</div>`}
     ${W&&live&&s.ph.length<10?`<div class="row" style="margin-top:6px;gap:6px"><label class="btn sm acc">📷 Снять фото<input type="file" accept="image/*" capture="environment" data-sap="${esc(s.sid)}" hidden></label><label class="btn sm">🖼 Из галереи (можно несколько)<input type="file" accept="image/*" multiple data-sap="${esc(s.sid)}" hidden></label><span class="muted">${s.ph.length} из 10</span></div>`:""}</div>`).join("")}`;
  document.querySelectorAll("[data-sdn]").forEach(c=>c.onchange=()=>act(null,async()=>{await api("POST","/api/vs/stask/step",{id:T.id,i:+c.dataset.sdn,done:c.checked});await stView(T.id)},c.checked?"Шаг отмечен":"Отметка снята"));
  document.querySelectorAll("[data-sap]").forEach(inp=>inp.onchange=()=>act(null,async()=>{const fs=[...inp.files];if(!fs.length)return;const fd=new FormData();fd.append("id",T.id);fd.append("sid",inp.dataset.sap);
    for(const f0 of fs.slice(0,10)){const f=await shrink(f0);fd.append("f",f,f.name||"foto.jpg")}toast("Загружаю фото…");await api("POST","/api/vs/stask/photo",fd,true);await stView(T.id)},"Фото добавлено"));
  {const b=$("#stsh");if(b)b.onclick=e=>act(e.target,()=>stShare(T))}
  {const b=$("#stmax");if(b)b.onclick=()=>{open("https://max.ru/:share?text="+encodeURIComponent(stText(T)),"_blank");toast("Фото со штампом — кнопкой «📤 Отправить»","ok")}}
  $("#stlnk").onclick=()=>{copyText(stUrl(T.token));toast("Ссылка скопирована — бригада отмечает «✔ сделано» без входа","ok")};
  $("#stpr").onclick=()=>open(stUrl(T.token)+"&print=1","_blank");
  {const b=$("#stcan");if(b)b.onclick=()=>modal(`<h3>Отменить задачу № ${T.no}?</h3><label class="f" for="stcr2">Причина</label><input id="stcr2"><div class="row" style="margin-top:14px"><button class="btn r grow" id="mok">ОТМЕНИТЬ</button><button class="btn" data-close>Назад</button></div>`,
    mb=>{$("#mok",mb).onclick=e=>act(e.target,async()=>{await api("POST","/api/vs/stask/status",{id:T.id,status:"cancelled",reason:$("#stcr2",mb).value});closeModal();await stView(T.id)},"Задача отменена")})}
  {const b=$("#stret");if(b)b.onclick=e=>act(e.target,async()=>{await api("POST","/api/vs/stask/status",{id:T.id,status:"new"});await stView(T.id)},"Задача снова в работе")}}
function stText(T){return [`📋 ЗАДАЧА № ${T.no}${T.title?" — "+T.title:""}`,T.crew&&"👷 Бригада: "+T.crew,T.crane&&"🏗 Техника: "+T.crane,T.place&&"📍 Место: "+T.place,T.resp&&"Ответственный: "+T.resp,T.when&&"Когда: "+T.when,T.note&&"Примечание: "+T.note,"",
  ...T.steps.map((s,i)=>`${i+1}) ${s.what||"—"}${s.qty?" — "+s.qty+" "+(s.unit||""):""}${s.from||s.to?" ("+(s.from||"…")+" → "+(s.to||"…")+")":""}${s.ph.length?" · фото "+s.ph.length:""}${s.done_at?" ✔":""}`),"",
  "Отметить «сделано»: "+stUrl(T.token)].filter(x=>x!==""&&x!=null&&x!==false).join("\n").replace(/\n(\d+\))/,"\n\n$1")}
function stWrap(ctx,t,w){const out=[];let line="";String(t).split(/\s+/).forEach(x=>{const tt=line?line+" "+x:x;if(ctx.measureText(tt).width>w&&line){out.push(line);line=x}else line=tt});if(line)out.push(line);return out}
async function stStamp(url,lines){const r=await fetch(url);if(!r.ok)throw new Error("Фото не загрузилось");const bmp=await createImageBitmap(await r.blob());
  const k=Math.min(1,1600/Math.max(bmp.width,bmp.height));const W=Math.round(bmp.width*k),H0=Math.round(bmp.height*k);
  const c=document.createElement("canvas"),x=c.getContext("2d");const fs=Math.max(18,Math.round(W/34)),lh=Math.round(fs*1.3),pad=Math.round(fs*.7);
  x.font=`700 ${fs}px system-ui,Arial,sans-serif`;const L=lines.flatMap((l,i)=>{x.font=`${i===0?800:600} ${i===0?Math.round(fs*1.1):fs}px system-ui,Arial,sans-serif`;return stWrap(x,l,W-pad*2).map(t=>[t,i])});
  const band=L.length*lh+pad*2;c.width=W;c.height=H0+band;x.drawImage(bmp,0,0,W,H0);
  x.fillStyle="#111827";x.fillRect(0,H0,W,band);x.fillStyle="#f59e0b";x.fillRect(0,H0,W,Math.max(4,fs/5));
  L.forEach((l,i)=>{x.font=`${l[1]===0?800:600} ${l[1]===0?Math.round(fs*1.1):fs}px system-ui,Arial,sans-serif`;x.fillStyle=l[1]===0?"#fbbf24":"#fff";x.fillText(l[0],pad,H0+pad+lh*(i+.8))});
  return await new Promise(ok=>c.toBlob(ok,"image/jpeg",.88))}
async function stCover(T){const W=1080,fs=34,lh=46,pad=48;const c=document.createElement("canvas"),x=c.getContext("2d");
  const head=[["ЗАДАЧА № "+T.no,"t"],[T.title||"","s"],T.crew&&["👷 "+T.crew,""],T.crane&&["🏗 "+T.crane,""],T.place&&["📍 "+T.place,""],T.resp&&["Ответственный: "+T.resp,""],T.when&&["Когда: "+T.when,""]].filter(z=>z&&z[0]);
  const st=T.steps.map((s,i)=>`${i+1}. ${s.what||"—"}${s.qty?" — "+s.qty+" "+(s.unit||""):""}${s.from||s.to?"  ("+(s.from||"…")+" → "+(s.to||"…")+")":""}${s.ph.length?"  📷"+s.ph.length:""}`);
  x.font=`600 ${fs}px system-ui,Arial,sans-serif`;const HL=head.flatMap(h=>{x.font=h[1]==="t"?`800 ${fs*1.6}px system-ui,Arial`:`600 ${fs}px system-ui,Arial`;return stWrap(x,h[0],W-pad*2).map(t=>[t,h[1]])});
  x.font=`600 ${fs}px system-ui,Arial`;const SL=st.flatMap(t=>stWrap(x,t,W-pad*2-10));
  const H=pad*2+HL.length*lh+lh*1.6+SL.length*lh+lh*1.5;c.width=W;c.height=Math.round(H);
  const g=x.createLinearGradient(0,0,W,H);g.addColorStop(0,"#1e1b4b");g.addColorStop(1,"#0f172a");x.fillStyle=g;x.fillRect(0,0,W,H);x.fillStyle="#f59e0b";x.fillRect(0,0,W,10);
  let y=pad+lh*.6;HL.forEach(l=>{x.font=l[1]==="t"?`800 ${fs*1.6}px system-ui,Arial`:l[1]==="s"?`700 ${fs*1.1}px system-ui,Arial`:`500 ${fs}px system-ui,Arial`;x.fillStyle=l[1]==="t"?"#fbbf24":"#fff";x.fillText(l[0],pad,y);y+=l[1]==="t"?lh*1.4:lh});
  y+=lh*.4;x.font=`800 ${fs}px system-ui,Arial`;x.fillStyle="#a5b4fc";x.fillText("ШАГИ",pad,y);y+=lh;x.font=`600 ${fs}px system-ui,Arial`;x.fillStyle="#fff";SL.forEach(t=>{x.fillText(t,pad,y);y+=lh});
  x.font=`500 ${Math.round(fs*.7)}px system-ui,Arial`;x.fillStyle="#94a3b8";x.fillText("ВЕЛЕССТРОЙ склад · "+new Date().toLocaleString("ru-RU",{day:"2-digit",month:"2-digit",year:"numeric",hour:"2-digit",minute:"2-digit"}),pad,H-pad/2);
  return await new Promise(ok=>c.toBlob(ok,"image/jpeg",.9))}
async function stFiles(T){const day=new Date().toLocaleDateString("ru-RU");const files=[new File([await stCover(T)],`zadacha_${T.no}_0.jpg`,{type:"image/jpeg"})];let k=0;
  for(let i=0;i<T.steps.length;i++){const s=T.steps[i];for(let j=0;j<s.ph.length;j++){k++;toast(`Готовлю фото со штампом ${k}…`);
    const r0=await fetch(stPh(T.token,s.ph[j])+"?st=1");const b=r0.ok&&/jpeg/.test(r0.headers.get("content-type")||"")?await r0.blob():await stStamp(stPh(T.token,s.ph[j]),[`ЗАДАЧА № ${T.no} · шаг ${i+1} из ${T.n}${s.ph.length>1?" · фото "+(j+1)+"/"+s.ph.length:""}`,`${s.what||"—"}${s.qty?" — "+s.qty+" "+(s.unit||""):""}`,
      s.from||s.to?`${s.from||"…"} → ${s.to||"…"}`:"",[T.place&&"📍 "+T.place,T.crane&&"🏗 "+T.crane].filter(Boolean).join(" · "),[T.crew&&"👷 "+T.crew,day].filter(Boolean).join(" · ")].filter(Boolean));
    files.push(new File([b],`zadacha_${T.no}_${i+1}_${j+1}.jpg`,{type:"image/jpeg"}))}}
  return files}
async function stShare(T){const files=await stFiles(T),text=stText(T);
  if(navigator.canShare&&navigator.canShare({files})){try{await navigator.share({text,files});return}catch(e){if(e.name==="AbortError")return}}
  copyText(text);files.forEach(f=>saveBlob(f,f.name));toast("Текст скопирован, фото со штампом сохранены — отправьте их в MAX","ok")}
