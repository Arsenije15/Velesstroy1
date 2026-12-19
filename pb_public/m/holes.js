/* VELESSTROY — часть программы «Незакрытое» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
const hlAgo=s=>{const d=pd(s);if(!d)return "";const m=Math.round((Date.now()-d)/60000);return m<60?m+" мин":m<1440?Math.floor(m/60)+" ч"+(m%60?" "+m%60+" мин":""):Math.floor(m/1440)+" дн."};
async function vHoles(id,changed){if(!holesOk()){location.hash="#/home";return}if(changed&&$("#hlw"))return;if(id==="missed")return hlMissed();
  $("#main").innerHTML=`<h1>🕳 Незакрытое</h1><div class="muted" style="margin:-6px 0 10px">Что начато и не закрыто. Программа сама ничего не закрывает — откройте и закройте как обычно, или отложите. Проверка на сервере по расписанию; здесь — на сейчас.</div>
   <div class="row noprint" style="gap:6px;margin-bottom:10px;flex-wrap:wrap"><button class="btn" id="hlre">↻ Проверить сейчас</button><button class="btn" id="hlx">📊 Excel за день</button><a class="btn" href="#/holes/missed">🕳 Пропущено (30 дней)</a>${can.manage()?`<button class="btn" id="hlcf">⚙ Настройки</button>`:""}</div><div id="hlw">⏳ …</div>`;
  $("#hlre").onclick=e=>act(e.target,()=>hlPaint());$("#hlx").onclick=e=>act(e.target,()=>holesXlsx());const cf=$("#hlcf");if(cf)cf.onclick=()=>holesCfg();
  await hlPaint()}
async function hlPaint(){const w=$("#hlw");if(!w)return;const j=await api("GET","/api/vs/holes");HL.last=j;const L=j.items||[],T={};(j.rules||[]).forEach(r=>T[r.k]=r.t);
  const G={};L.forEach(x=>(G[x.r]=G[x.r]||[]).push(x));
  w.innerHTML=(L.length?Object.keys(G).map(k=>`<div class="card"><h3 style="margin-top:0">${esc(T[k]||k)} <span class="muted">(${G[k].length})</span></h3>${G[k].map(x=>`<div style="border-top:1px solid var(--line);padding:8px 0" data-hk="${esc(x.key)}">
     <div>${esc(x.text)}</div><div class="muted" style="font-size:13px">${x.at?"с "+esc(dt(x.at))+" · "+hlAgo(x.at):""}${x.who?" · "+esc(x.who):""}</div>
     <div class="row noprint" style="gap:6px;margin-top:6px;flex-wrap:wrap">${x.act&&x.act.type==="qclose"?`<button class="btn sm acc" data-hq="${esc(x.act.no)}">⚡ Закрыть</button>`:""}${x.act&&x.act.type==="closeinfo"?`<button class="btn sm acc" data-hci="${esc(x.act.id)}">📦 Ном. № и приход</button>`:""}${x.act&&x.act.type==="todo"?`<button class="btn sm acc" data-htd="${esc(x.act.id)}">✔ Сделано</button>`:""}
      ${x.href?`<a class="btn sm" href="${esc(x.href)}">Открыть</a>`:""}<button class="btn sm" data-hs>Отложить 2 ч</button><button class="btn sm" data-hm>Не напоминать</button></div></div>`).join("")}</div>`).join("")
    :`<div class="card" style="color:#047857;font-weight:700">✔ Всё закрыто — дыр нет.</div>`)+
    ((j.day&&j.day.done||[]).length?`<div class="card"><h3 style="margin-top:0">✅ Закрыто сегодня (${j.day.done.length})</h3>${j.day.done.map(t=>`<div style="border-top:1px solid var(--line);padding:6px 0">${esc(t)}</div>`).join("")}</div>`:"");
  const item=el=>L.find(x=>x.key===el.closest("[data-hk]").dataset.hk);
  w.querySelectorAll("[data-hq]").forEach(b=>b.onclick=()=>act(b,async()=>{await quickClose([b.dataset.hq])}));
  w.querySelectorAll("[data-hci]").forEach(b=>b.onclick=()=>act(b,async()=>{await closeInfo(b.dataset.hci,null,false,()=>hlPaint())}));
  w.querySelectorAll("[data-htd]").forEach(b=>b.onclick=()=>act(b,async()=>{await api("POST","/api/vs/diary/done",{id:b.dataset.htd,done:true});await hlPaint()},"Сделано"));
  w.querySelectorAll("[data-hs]").forEach(b=>b.onclick=()=>act(b,async()=>{const x=item(b);await api("POST","/api/vs/holes/mark",{key:x.key,kind:"snooze",hours:2,text:x.text});await hlPaint()},"Отложено на 2 ч"));
  w.querySelectorAll("[data-hm]").forEach(b=>b.onclick=()=>{const x=item(b);const why=prompt("Почему не напоминать? (запишется в журнал)\n«"+x.text+"»","");if(why===null)return;
    act(b,async()=>{await api("POST","/api/vs/holes/mark",{key:x.key,kind:"mute",reason:why,text:x.text});await hlPaint()},"Больше не напоминаю")})}
async function holesXlsx(){const j=HL.last||await api("GET","/api/vs/holes");const T={};(j.rules||[]).forEach(r=>T[r.k]=r.t);const L=j.items||[],D=(j.day&&j.day.done)||[];const t=XS.txt;
  const r=[[{v:"НЕЗАКРЫТОЕ ЗА ДЕНЬ — "+new Date().toLocaleDateString("ru-RU"),s:XS.title}],[{v:"Выгружено "+new Date().toLocaleString("ru-RU")+" · открыто: "+L.length+" · закрыто сегодня: "+D.length+" · "+(S.user.name||S.user.username),s:XS.sub}],[],
    ["Состояние","Что","Описание","С какого времени","Сколько висит","Чьё"].map(v=>({v,s:XS.head}))];
  L.forEach(x=>r.push([{v:"открыто",s:XS.sR},{v:T[x.r]||x.r,s:t},{v:x.text,s:t},{v:x.at?dt(x.at):"",s:t},{v:x.at?hlAgo(x.at):"",s:XS.sY},{v:x.who||"",s:t}]));
  D.forEach(x=>r.push([{v:"закрыто сегодня",s:XS.sG},{v:"",s:t},{v:x,s:t},{v:"",s:t},{v:"",s:t},{v:"",s:t}]));
  saveBlob(xlsxBlob([{name:"Незакрытое",cols:[16,40,70,18,14,22],rows:r,merges:["A1:F1","A2:F2"],freeze:4,filter:"A4:F"+(4+L.length+D.length)}]),"Nezakrytoe_"+tday()+".xlsx")}
async function holesCfg(){const c=await api("GET","/api/vs/holes/cfg");const K=Object.keys(c.rules);
  modal(`<h3>🕳 Незакрытое — настройки</h3><div class="muted">Проверка на сервере, у каждого свои дыры (админ и руководитель — все). Без нейросети и без SMS — бесплатно. Уведомление: 🔔 и окно, пока программа открыта.</div>
   <label class="row" style="gap:8px;margin-top:8px;font-weight:700"><input type="checkbox" id="hcon" ${c.on?"checked":""} style="width:22px;height:22px"> Проверять</label>
   <div class="row" style="gap:6px;flex-wrap:wrap;align-items:end"><div><label class="f">С (час)</label><input id="hcf" type="number" min="0" max="23" value="${c.from}" style="width:80px"></div><div><label class="f">До (час, вечерний итог)</label><input id="hct" type="number" min="0" max="23" value="${c.to}" style="width:80px"></div>
    <div><label class="f">Каждые (ч)</label><input id="hce" type="number" min="1" max="12" value="${c.every}" style="width:80px"></div><div><label class="f">Диск, тревога с (%)</label><input id="hcd" type="number" min="50" max="99" value="${c.disk}" style="width:80px"></div></div>
   <div style="max-height:46vh;overflow:auto;margin-top:8px">${K.map(k=>{const x=c.rules[k];return `<div class="row" style="gap:6px;align-items:center;border-top:1px solid var(--line);padding:6px 0" data-hr="${k}"><input type="checkbox" data-ho ${x.on?"checked":""} style="width:20px;height:20px"><input data-ht value="${esc(x.t)}" class="grow"><span class="muted">порог, ч</span><input data-hh type="number" min="0" value="${x.h}" style="width:70px"></div>`}).join("")}</div>
   <div class="row" style="margin-top:12px;gap:6px"><button class="btn p grow" id="mok">💾 Сохранить</button>${can.admin()?`<button class="btn" id="hcrun">↻ Проверить для всех сейчас</button>`:""}<button class="btn" data-close>Отмена</button></div>`,
   mb=>{$("#mok",mb).onclick=e=>act(e.target,async()=>{const rules={};mb.querySelectorAll("[data-hr]").forEach(d=>rules[d.dataset.hr]={on:d.querySelector("[data-ho]").checked,t:d.querySelector("[data-ht]").value,h:d.querySelector("[data-hh]").value});
     await api("POST","/api/vs/holes/cfg",{on:$("#hcon",mb).checked,from:$("#hcf",mb).value,to:$("#hct",mb).value,every:$("#hce",mb).value,disk:$("#hcd",mb).value,rules});closeModal();if($("#hlw"))hlPaint()},"Сохранено");
    const rn=$("#hcrun",mb);if(rn)rn.onclick=e=>act(e.target,async()=>{const j=await api("POST","/api/vs/holes/run",{});toast("Проверено: пользователей "+j.users+", дыр всего "+j.total,"ok")})})}

/* ----- 1.9.121: «🕳 Пропущено» за N дней — сделано, но не задокументировано ----- */
const HM={days:30,last:null};
async function hlMissed(){
  $("#main").innerHTML=`<div class="row noprint"><a class="btn sm" href="#/holes">← Незакрытое</a></div><h1>🕳 Пропущено</h1>
   <div class="muted" style="margin:-6px 0 10px">Что сделано, но не задокументировано: УПД без фото груза; заявки, по которым выдавали, — без пропуска, без фото того, что ушло, и сколько осталось по каждой позиции. Чужие заявки не входят.</div>
   <div class="row noprint" style="gap:6px;margin-bottom:10px;flex-wrap:wrap;align-items:center"><label class="muted" for="hmd">За</label><select id="hmd">${[7,14,30,60,90].map(d=>`<option value="${d}" ${d===HM.days?"selected":""}>${d} дней</option>`).join("")}</select>
    <button class="btn" id="hmx">📊 Excel</button></div><div id="hmw">⏳ …</div>`;
  $("#hmd").onchange=e=>{HM.days=+e.target.value;hmPaint()};$("#hmx").onclick=e=>act(e.target,()=>hmXlsx());
  await hmPaint()}
const hmD=s=>s?dt(s).slice(0,10):"";
async function hmPaint(){const w=$("#hmw");if(!w)return;w.innerHTML="⏳ …";let j;try{j=await api("GET","/api/vs/holes/missed?days="+HM.days)}catch(e){w.innerHTML=`<div class="banner red">${esc(e.message)}</div>`;return}HM.last=j;const s=j.sum;
  const pill=(ok,t)=>ok?"":`<span class="pill r">${t}</span> `;
  w.innerHTML=`<div class="row" style="gap:8px;flex-wrap:wrap;margin-bottom:10px">
    <div class="card" style="flex:1;min-width:140px;margin:0"><div class="muted">УПД без фото груза</div><div style="font-size:24px;font-weight:700">${s.upd}</div></div>
    <div class="card" style="flex:1;min-width:140px;margin:0"><div class="muted">Заявки без пропуска</div><div style="font-size:24px;font-weight:700">${s.nopass}</div></div>
    <div class="card" style="flex:1;min-width:140px;margin:0"><div class="muted">Заявки без фото</div><div style="font-size:24px;font-weight:700">${s.nophoto}</div></div>
    <div class="card" style="flex:1;min-width:140px;margin:0"><div class="muted">Заявки с остатком</div><div style="font-size:24px;font-weight:700">${s.left}</div></div></div>
   <div class="card"><h3 style="margin-top:0">📷 УПД без фото груза <span class="muted">(${j.upd.length})</span></h3>${j.upd.map(u=>`<div style="border-top:1px solid var(--line);padding:6px 0" data-hmu="${esc(u.id)}"><b>УПД № ${esc(u.number)}</b>${u.date?" от "+esc(dmy(u.date)):""} · ${esc(u.supplier||"")}<div class="muted" style="font-size:13px">загружен ${esc(dt(u.at))}${u.who?" · "+esc(u.who):""}${u.place?" · "+esc(u.place):""}</div>
      <a class="btn sm noprint" href="#/find/${encodeURIComponent(u.number)}">Открыть</a></div>`).join("")||'<div class="muted">Нет — у всех УПД есть фото груза.</div>'}</div>
   <div class="card"><h3 style="margin-top:0">📋 Заявки <span class="muted">(${j.reqs.length})</span></h3>${j.reqs.map(r=>`<div style="border-top:1px solid var(--line);padding:8px 0">
      <div><b>№ ${esc(r.number)}</b> · ${esc(r.object||"")}${r.recipient?" · "+esc(r.recipient):""} <span class="pill ${r.status==="closed"?"gr":"b"}">${r.status==="closed"?"ЗАКРЫТА":"ОТКРЫТА"}</span></div>
      <div style="margin-top:4px">${pill(r.pass,"🛡 нет пропуска")}${pill(r.photo,"📷 нет фото того, что ушло")}${r.left.length?`<span class="pill y">осталось по ${r.left.length} поз. из ${r.items}</span>`:""}</div>
      ${r.left.length?`<div style="margin-top:4px;font-size:14px">${r.left.map(x=>`<div>• ${esc(x.material)} — заказано ${fmtQ(x.ordered)}, выдано ${fmtQ(x.issued)}, <b>осталось ${fmtQ(x.left)}</b> ${esc(x.unit||"")}</div>`).join("")}</div>`:""}
      <div class="muted" style="font-size:13px">с ${esc(dt(r.at))}${r.closed_at?" · закрыта "+esc(dt(r.closed_at)):""}${r.who?" · "+esc(r.who):""}</div><a class="btn sm noprint" href="#/request/${esc(r.id)}">Открыть</a></div>`).join("")||'<div class="muted">Нет — по всем выданным заявкам есть пропуск, фото и всё выдано.</div>'}</div>`}
async function hmXlsx(){const j=HM.last||await api("GET","/api/vs/holes/missed?days="+HM.days);const t=XS.txt,H=v=>({v,s:XS.head});
  const r1=[[{v:"ПРОПУЩЕНО ЗА "+j.days+" ДНЕЙ — УПД БЕЗ ФОТО ГРУЗА",s:XS.title}],[{v:"Выгружено "+new Date().toLocaleString("ru-RU")+" · с "+hmD(j.since)+" · "+(S.user.name||S.user.username),s:XS.sub}],[],["№ УПД","Дата УПД","Поставщик","Место выгрузки","Загружен","Кто загрузил"].map(H)];
  j.upd.forEach(u=>r1.push([{v:u.number,s:XS.sR},{v:u.date?dmy(u.date):"",s:t},{v:u.supplier||"",s:t},{v:u.place||"",s:t},{v:dt(u.at),s:t},{v:u.who||"",s:t}]));
  const r2=[[{v:"ПРОПУЩЕНО ЗА "+j.days+" ДНЕЙ — ЗАЯВКИ",s:XS.title}],[{v:"Без пропуска: "+j.sum.nopass+" · без фото: "+j.sum.nophoto+" · с остатком: "+j.sum.left,s:XS.sub}],[],["№ заявки","Объект","Кому","Статус","Пропуск","Фото того, что ушло","Позиция с остатком","Заказано","Выдано","Осталось","Ед.","Заведена","Кто"].map(H)];
  j.reqs.forEach(r=>{const base=[{v:r.number,s:t},{v:r.object||"",s:t},{v:r.recipient||"",s:t},{v:r.status==="closed"?"закрыта":"открыта",s:t},{v:r.pass?"есть":"НЕТ",s:r.pass?XS.sG:XS.sR},{v:r.photo?"есть":"НЕТ",s:r.photo?XS.sG:XS.sR}],tail=[{v:dt(r.at),s:t},{v:r.who||"",s:t}];
    if(!r.left.length)r2.push(base.concat([{v:"— всё выдано",s:XS.sG},{v:"",s:t},{v:"",s:t},{v:"",s:t},{v:"",s:t}],tail));
    else r.left.forEach(x=>r2.push(base.concat([{v:x.material,s:t},{v:x.ordered,s:t},{v:x.issued,s:t},{v:x.left,s:XS.sY},{v:x.unit||"",s:t}],tail)))});
  saveBlob(xlsxBlob([{name:"УПД без фото",cols:[16,12,34,18,18,22],rows:r1,merges:["A1:F1","A2:F2"],freeze:4,filter:"A4:F"+(4+j.upd.length)},
    {name:"Заявки",cols:[12,26,20,11,10,12,44,10,10,10,7,18,20],rows:r2,merges:["A1:M1","A2:M2"],freeze:4,filter:"A4:M"+(r2.length)}]),"Propushcheno_"+j.days+"dn_"+tday()+".xlsx")}
