/* VELESSTROY — часть программы «Дневник мыслей» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
const DIA={cat:"",q:"",days:30};
const DIA_C={idea:"💡 идея",problem:"🕳 проблема",todo:"📌 сделать",thought:"💭 мысль"};
const diaOk=()=>!!S.user&&!S.user.scope;
const diaToday=s=>{const d=pd(s);return d&&d.toDateString()===new Date().toDateString()};
function diaLinks(t){return esc(t).replace(/(З-|Z-|заявк[а-яё]*\s*№?\s*)(\d{3,6}[\w\-\/]*)/gi,(m,a,n)=>`<a href="#" data-dl="req" data-dv="${n}">${m}</a>`)
  .replace(/(УПД|UPD)\s*№?\s*([\w\-\/]{2,30})/g,(m,a,n)=>`<a href="#/find/${encodeURIComponent(n)}">${m}</a>`).replace(/\b(E-\d{4,8})\b/g,(m)=>`<a href="#/find/${m}">${m}</a>`)}
function diaBindLinks(box){box.querySelectorAll("[data-dl=req]").forEach(a=>a.onclick=e=>{e.preventDefault();closeModal();act(null,()=>cmdRun({kind:"req",no:a.dataset.dv}))})}
function diaForm(pre){pre=pre||{};const sr=window.SpeechRecognition||window.webkitSpeechRecognition;
  return `<textarea id="dit" rows="3" style="width:100%" placeholder="Мысль, идея, проблема, что сделать… (на телефоне — микрофон на клавиатуре)">${esc(pre.text||"")}</textarea>
   <div class="row" style="gap:6px;flex-wrap:wrap;margin-top:6px">${Object.keys(DIA_C).map(k=>`<button type="button" class="btn sm ${pre.cat===k?"p":""}" data-dc="${k}">${DIA_C[k]}</button>`).join("")}
    ${sr?`<button type="button" class="btn sm" id="dimic" title="Диктовать (в браузере; может не работать без доступа к серверам Google)">🎤</button>`:""}<label class="btn sm">📷<input type="file" id="diph" accept="image/*" hidden></label><span id="diphi" class="muted"></span></div>`}
function diaFormBind(box,st){box.querySelectorAll("[data-dc]").forEach(b=>b.onclick=()=>{st.cat=st.cat===b.dataset.dc?"":b.dataset.dc;box.querySelectorAll("[data-dc]").forEach(x=>x.classList.toggle("p",x.dataset.dc===st.cat))});
  const ph=$("#diph",box);ph.onchange=async()=>{const f=ph.files[0];ph.value="";if(!f)return;st.photo=await shrink(f);$("#diphi",box).textContent="📷 "+(st.photo.name||"фото")};
  const mic=$("#dimic",box);if(mic)mic.onclick=()=>{try{const R=new (window.SpeechRecognition||window.webkitSpeechRecognition)();R.lang="ru-RU";R.interimResults=false;mic.textContent="⏺";
    R.onresult=e=>{const t=[...e.results].map(r=>r[0].transcript).join(" ");const ta=$("#dit",box);ta.value=(ta.value?ta.value+" ":"")+t};R.onend=()=>{mic.textContent="🎤"};R.onerror=e=>{mic.textContent="🎤";toast("Диктовка не работает здесь — используйте микрофон на клавиатуре","err")};R.start()}catch(_){toast("Диктовка не работает здесь — используйте микрофон на клавиатуре","err")}}}
async function diaSave(st,box){const t=$("#dit",box).value.trim();if(!t&&!st.photo&&!st.id)throw new Error("Пусто — напишите мысль или добавьте фото.");
  const fd=new FormData();if(st.id)fd.append("id",st.id);fd.append("text",t);fd.append("cat",st.cat||"");if(st.photo)fd.append("f",st.photo);return api("POST","/api/vs/diary/save",fd,true)}
function diaQuick(){const st={cat:""};modal(`<h3>🧠 Дневник мыслей</h3>${diaForm()}<div class="row" style="margin-top:10px;gap:6px"><button class="btn p grow" id="mok">💾 Сохранить</button><a class="btn" href="#/diary" id="dio">Открыть дневник</a><button class="btn" data-close>Закрыть</button></div>`,
  mb=>{diaFormBind(mb,st);$("#dio",mb).onclick=()=>closeModal();$("#mok",mb).onclick=e=>act(e.target,async()=>{await diaSave(st,mb);closeModal();if($("#dil"))diaList()},"Записано")})}
async function vDiary(id,changed){if(!diaOk()){location.hash="#/home";return}if(changed&&$("#dil"))return;const st={cat:""};
  $("#main").innerHTML=`<h1>🧠 Дневник мыслей</h1><div class="muted" style="margin:-6px 0 10px">Видите только вы. Номера «З-7137», «УПД 6232» становятся ссылками. «📌 сделать» висит в «🕳 Незакрытое», пока не отметите. Изменить и удалить можно в тот же день.</div>
   <div class="card">${diaForm()}<div class="row" style="margin-top:8px"><button class="btn p" id="disv">💾 Записать</button></div></div>
   <div class="row noprint" style="gap:6px;flex-wrap:wrap;margin:10px 0"><button class="btn" id="dicl1">📤 Для Claude — за сегодня</button><button class="btn" id="dicl7">за неделю</button><button class="btn" id="dix">📊 Excel</button></div>
   <div class="row noprint" style="gap:6px;flex-wrap:wrap;align-items:center"><input id="diq" placeholder="Поиск в дневнике" value="${esc(DIA.q)}" style="max-width:260px"><button class="btn sm ${DIA.cat?"":"p"}" data-df="">Все</button>${Object.keys(DIA_C).map(k=>`<button class="btn sm ${DIA.cat===k?"p":""}" data-df="${k}">${DIA_C[k]}</button>`).join("")}</div>
   <div id="dil" style="margin-top:8px">⏳ …</div>`;
  const box=$("#main");diaFormBind(box,st);$("#disv").onclick=e=>act(e.target,async()=>{await diaSave(st,box);$("#dit").value="";st.photo=null;st.cat="";$("#diphi").textContent="";box.querySelectorAll("[data-dc]").forEach(x=>x.classList.remove("p"));await diaList()},"Записано");
  $("#dicl1").onclick=e=>act(e.target,()=>diaClaude(1));$("#dicl7").onclick=e=>act(e.target,()=>diaClaude(7));$("#dix").onclick=e=>act(e.target,()=>diaXlsx());
  let t=0;$("#diq").oninput=e=>{clearTimeout(t);t=setTimeout(()=>{DIA.q=e.target.value.trim();diaList()},400)};
  box.querySelectorAll("[data-df]").forEach(b=>b.onclick=()=>{DIA.cat=b.dataset.df;box.querySelectorAll("[data-df]").forEach(x=>x.classList.toggle("p",x.dataset.df===DIA.cat));diaList()});
  await diaList()}
async function diaItems(days){const since=new Date(Date.now()-(days||DIA.days)*864e5).toISOString().replace("T"," ");const f=[`created >= "${since}"`];if(DIA.cat)f.push(`cat = "${DIA.cat}"`);
  if(DIA.q)f.push(`text ~ "${DIA.q.replace(/["\\]/g," ")}"`);return all("diary",f.join(" && "),"-created")}
async function diaList(){const w=$("#dil");if(!w)return;const L=await diaItems();let ft="";try{if(L.some(x=>x.photo))ft=await fileToken()}catch(_){}
  const G={};L.forEach(x=>{const d=pd(x.created);const k=d?d.toLocaleDateString("ru-RU",{weekday:"long",day:"2-digit",month:"2-digit"}):"";(G[k]=G[k]||[]).push(x)});
  w.innerHTML=L.length?Object.keys(G).map(k=>`<div class="card"><h3 style="margin-top:0">${esc(k)}</h3>${G[k].map(x=>{const d=pd(x.created),today=diaToday(x.created);
    return `<div style="border-top:1px solid var(--line);padding:8px 0" data-di="${x.id}"><div class="row" style="gap:6px;align-items:flex-start">${x.cat==="todo"?`<input type="checkbox" data-dd ${x.done?"checked":""} style="width:22px;height:22px;margin-top:2px">`:""}
     <div class="grow"><span class="muted">${d?d.toLocaleTimeString("ru-RU",{hour:"2-digit",minute:"2-digit"}):""}</span> ${x.cat?`<b>${esc(DIA_C[x.cat]||"")}</b> `:""}<span style="white-space:pre-wrap;${x.done?"text-decoration:line-through;opacity:.7":""}">${diaLinks(x.text)}</span>
     ${x.photo?`<div><img src="/api/files/diary/${x.id}/${encodeURIComponent(x.photo)}?thumb=0x200&token=${ft}" style="max-height:140px;border-radius:8px;margin-top:4px" loading="lazy"></div>`:""}</div>
     ${today?`<button class="btn sm" data-de>✏</button><button class="btn sm" data-dx>🗑</button>`:""}</div></div>`}).join("")}</div>`).join(""):`<div class="muted">Записей нет.</div>`;
  diaBindLinks(w);
  w.querySelectorAll("[data-dd]").forEach(c=>c.onchange=()=>act(null,async()=>{await api("POST","/api/vs/diary/done",{id:c.closest("[data-di]").dataset.di,done:c.checked});await diaList()}));
  w.querySelectorAll("[data-dx]").forEach(b=>b.onclick=()=>{if(confirm("Удалить запись?"))act(b,async()=>{await api("POST","/api/vs/diary/del",{id:b.closest("[data-di]").dataset.di});await diaList()},"Удалено")});
  w.querySelectorAll("[data-de]").forEach(b=>b.onclick=()=>{const x=L.find(y=>y.id===b.closest("[data-di]").dataset.di);const st={id:x.id,cat:x.cat};
    modal(`<h3>✏ Изменить запись</h3>${diaForm(x)}<div class="row" style="margin-top:10px;gap:6px"><button class="btn p grow" id="mok">💾 Сохранить</button><button class="btn" data-close>Отмена</button></div>`,mb=>{diaFormBind(mb,st);$("#mok",mb).onclick=e=>act(e.target,async()=>{await diaSave(st,mb);closeModal();await diaList()},"Сохранено")})})}
async function diaClaude(days){const j=await api("GET","/api/vs/diary/claude?days="+days);
  modal(`<h3>📤 Для Claude — ${days===1?"за сегодня":"за неделю"}</h3><div class="muted">Записей: ${j.n_diary} · действий: ${j.n_act} · открыто: ${j.n_holes}. Никуда не отправляется — скопируйте и вставьте в разговор.</div>
   <textarea id="dct" rows="14" style="width:100%;margin-top:8px;font-family:ui-monospace,Consolas,monospace;font-size:13px">${esc(j.text)}</textarea>
   <div class="row" style="margin-top:10px;gap:6px"><button class="btn p grow" id="mok">📋 Копировать</button><button class="btn" data-close>Закрыть</button></div>`,
   mb=>{$("#mok",mb).onclick=async()=>{const ta=$("#dct",mb);try{await navigator.clipboard.writeText(ta.value);toast("Скопировано — вставьте в разговор с Claude","ok")}catch(_){ta.select();toast("Выделено — нажмите Ctrl+C","ok")}}})}
async function diaXlsx(){const L=await diaItems(3650);if(!L.length)throw new Error("Записей нет.");const t=XS.txt,cs={idea:XS.sB,problem:XS.sR,todo:XS.sY,thought:XS.sGr};
  const r=[[{v:"ДНЕВНИК — "+(S.user.name||S.user.username),s:XS.title}],[{v:"Выгружено "+new Date().toLocaleString("ru-RU")+" · записей: "+L.length,s:XS.sub}],[],["Дата","Время","Категория","Текст","Сделано","Ссылки"].map(v=>({v,s:XS.head}))];
  L.slice().reverse().forEach(x=>{const d=pd(x.created);const links=[...(x.text.match(/(?:З-|Z-)\d{3,6}|заявк[а-яё]*\s*№?\s*\d{3,6}|(?:УПД|UPD)\s*№?\s*[\w\-\/]{2,30}|E-\d{4,8}/gi)||[])].join(", ");
    r.push([{v:d?d.toLocaleDateString("ru-RU"):"",s:t},{v:d?d.toLocaleTimeString("ru-RU",{hour:"2-digit",minute:"2-digit"}):"",s:t},{v:DIA_C[x.cat]||"",s:cs[x.cat]||t},{v:x.text,s:t},{v:x.cat==="todo"?(x.done?"✔":"☐"):"",s:x.cat==="todo"?(x.done?XS.sG:XS.sY):t},{v:links,s:t}])});
  saveBlob(xlsxBlob([{name:"Дневник",cols:[12,8,14,80,9,30],rows:r,merges:["A1:F1","A2:F2"],freeze:4,filter:"A4:F"+(4+L.length)}]),"Dnevnik_"+tday()+".xlsx")}
