/* VELESSTROY — часть программы «Незакрытое» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
const hlAgo=s=>{const d=pd(s);if(!d)return "";const m=Math.round((Date.now()-d)/60000);return m<60?m+" мин":m<1440?Math.floor(m/60)+" ч"+(m%60?" "+m%60+" мин":""):Math.floor(m/1440)+" дн."};
async function vHoles(id,changed){if(!holesOk()){location.hash="#/home";return}if(changed&&$("#hlw"))return;
  $("#main").innerHTML=`<h1>🕳 Незакрытое</h1><div class="muted" style="margin:-6px 0 10px">Что начато и не закрыто. Программа сама ничего не закрывает — откройте и закройте как обычно, или отложите. Проверка на сервере по расписанию; здесь — на сейчас.</div>
   <div class="row noprint" style="gap:6px;margin-bottom:10px;flex-wrap:wrap"><button class="btn" id="hlre">↻ Проверить сейчас</button><button class="btn" id="hlx">📊 Excel за день</button>${can.manage()?`<button class="btn" id="hlcf">⚙ Настройки</button>`:""}</div><div id="hlw">⏳ …</div>`;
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
