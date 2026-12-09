/* VELESSTROY — часть программы «Ресурсы» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
function dLocalInput(d){const z=new Date(d.getTime()-d.getTimezoneOffset()*60000);return z.toISOString().slice(0,16)}
function vResources(cat){
  cat=["crane","worker"].includes(cat)?cat:"crane";
  const now=new Date();const list=(S.data.resources||[]).filter(r=>r.category===cat);
  $("#main").innerHTML=`<div class="row" style="align-items:center"><h1 class="grow">Ресурсы склада</h1>${can.skkLink()?`<button class="btn sm acc noprint" id="rLink" title="Ссылка для коллеги: ресурсы склада, поиск, свои заявки с проверкой на акт">🔗 Ссылка для коллеги</button>`:""}</div>
  <div class="tabs">${Object.keys(T.cat).map(k=>`<a class="tab ${k===cat?"on":""}" href="#/resources/${k}">${T.cat[k]}</a>`).join("")}</div>
  <div class="row noprint" style="margin-bottom:10px">${can.manage()?`<button class="btn sm" id="addr">＋ Добавить ресурс</button>`:""}${can.write()?`<button class="btn sm" id="rStrop">📋 Задача</button><button class="btn sm acc" id="rSite">🔗 Общая доска склада (ссылка)</button>`:""}</div>
  ${list.length?list.map(r=>resCard(r,now)).join(""):`<div class="card empty">Ресурсов нет${can.manage()?" — добавьте первый":""}</div>`}`;
  document.querySelectorAll("[data-book]").forEach(b=>b.onclick=()=>bookForm(b.dataset.book));
  document.querySelectorAll("[data-ra]").forEach(b=>b.onclick=()=>resAction(b.dataset.ra,b.dataset.a));
  document.querySelectorAll("[data-un]").forEach(b=>b.onclick=()=>unavail(b.dataset.un));
  document.querySelectorAll("[data-ed]").forEach(b=>b.onclick=()=>resForm(b.dataset.ed));
  const ad=$("#addr");if(ad)ad.onclick=()=>resForm(null,cat);const rs_=$("#rStrop");if(rs_)rs_.onclick=()=>stNew(null);
  const sb=$("#rSite");if(sb)sb.onclick=()=>act(sb,siteLinkModal);
  const rl=$("#rLink");if(rl)rl.onclick=()=>act(rl,()=>skkLinkModal("zay"));
}
async function siteLinkModal(){
  const draw=async()=>{const j=await api("GET","/api/vs/site/link");const u=j.token?location.origin+"/s.html?t="+j.token:"";
    return `<h3>🔗 Общая доска склада</h3><div class="muted">Одна ссылка для всех: кто, какая техника и люди, с какого по какое время, место выгрузки, бронь, фото. Входить не нужно — при первом открытии человек пишет своё имя. Видно, кто когда заканчивает с краном.</div>
     ${u?`<input readonly value="${esc(u)}" style="margin-top:8px"><div class="muted">открывали ${j.views||0} раз · создана ${dt(j.created)}</div>
      <div class="row" style="margin-top:8px;gap:6px"><button class="btn sm" id="slcp">📋 Копировать</button><a class="btn sm" href="${esc(u)}" target="_blank" rel="noopener">Открыть</a><a class="btn sm" target="_blank" rel="noopener" href="https://t.me/share/url?url=${encodeURIComponent(u)}&text=${encodeURIComponent("Доска склада — техника и люди")}">Telegram</a><a class="btn sm" target="_blank" rel="noopener" href="https://wa.me/?text=${encodeURIComponent("Доска склада — техника и люди: "+u)}">WhatsApp</a></div>
      <div class="row" style="margin-top:8px;gap:6px"><button class="btn sm" id="slnew">↻ Новая ссылка (старая перестанет работать)</button><button class="btn sm" id="sloff">Отключить</button></div>`
     :`<div class="row" style="margin-top:10px"><button class="btn p" id="slnew">Создать ссылку</button></div>`}
     <div class="row" style="margin-top:12px"><button class="btn" data-close>Закрыть</button></div>`};
  const bind=box=>{const re=async()=>{box.querySelector(".box").innerHTML=await draw();bind(box)};
    const cp=$("#slcp",box);if(cp)cp.onclick=async()=>{const v=box.querySelector("input[readonly]").value;try{await navigator.clipboard.writeText(v);toast("Скопировано")}catch(_){prompt("Ссылка:",v)}};
    const nw=$("#slnew",box);if(nw)nw.onclick=()=>{if(box.querySelector("input[readonly]")&&!confirm("Старая ссылка перестанет открываться. Создать новую?"))return;act(nw,async()=>{await api("POST","/api/vs/site/link",{});await re()},"Ссылка готова")};
    const of=$("#sloff",box);if(of)of.onclick=()=>{if(!confirm("Отключить общую ссылку?"))return;act(of,async()=>{await api("POST","/api/vs/site/link",{off:true});await re()},"Ссылка отключена")}};
  modal(await draw(),bind)}
function resCard(r,now){
  const i=resInfo(r,now),l=stLabel(r,i.st),W=can.write();
  const row=x=>{const ov=pd(x.end)<now;const fut=pd(x.start)>now&&x.status==="reserved";
    return `<div style="border-top:1px dashed var(--line);padding:8px 0">
     <div><span class="pill ${x.status==="in_work"?"b":fut?"gr":"y"}">${x.status==="in_work"?(r.category==="worker"?"ЗАНЯТ":"ВЫДАНО"):fut?"БРОНЬ ВПЕРЕДИ":"ЗАБРОНИРОВАНО"}</span>
     ${tm(x.start)} – ${tm(x.end)} ${ov?`<span class="pill r">ПРОСРОЧЕНО</span>`:""}</div>
     <div><b>${esc(x.purpose)}</b> · ${esc(x.site)}</div>
     <div class="muted">Ответственный: ${esc(x.responsible)} · бронь создал ${esc(uname(x.created_by))} ${dt(x.created)}${x.comment?" · "+esc(x.comment):""}</div>
     ${jarr(x.overrides).map(o=>`<div class="pill o" style="white-space:normal;margin-top:4px">⚠ обход: ${esc(o.reason)} (${esc(o.name)})</div>`).join("")}
     ${W?`<div class="row" style="margin-top:6px">${x.status==="reserved"?`<button class="btn sm p" data-ra="${x.id}" data-a="start">Выдать в работу</button><button class="btn sm" data-ra="${x.id}" data-a="cancel">Отменить бронь</button>`:""}
       <button class="btn sm g" data-ra="${x.id}" data-a="release">Освободить</button><button class="btn sm" data-ra="${x.id}" data-a="extend">Изменить время</button></div>`:""}</div>`};
  return `<div class="card res st-${i.st}"><div class="top"><div><div class="name">${esc(r.name)}</div><div class="muted">Инв. № ${esc(r.inv_number||"—")}</div></div>
   <span class="pill ${l[1]}">${l[0]}</span></div>
   ${r.unavailable?`<div class="banner red" style="font-size:15px;margin:8px 0">НЕДОСТУПЕН<small>${esc(r.unavailable_reason)}</small></div>`:""}
   ${i.cur.concat(i.next).map(row).join("")}
   ${W?`<div class="row noprint" style="margin-top:10px">${!r.unavailable?`<button class="btn ${i.st==="free"?"acc":""} grow" data-book="${r.id}">${i.st==="free"?"ЗАБРОНИРОВАТЬ":"Бронь на другое время"}</button>`:""}
    <button class="btn sm" data-un="${r.id}">${r.unavailable?"Сделать доступным":"Недоступен"}</button>${can.manage()?`<button class="btn sm" data-ed="${r.id}">Изменить</button>`:""}</div>`:""}</div>`;
}
function bookForm(rid){
  const r=S.data.resources.find(x=>x.id===rid);const now=new Date();now.setSeconds(0,0);const end=new Date(now.getTime()+2*3600000);
  const i=resInfo(r);
  modal(`<h3>Бронирование</h3><div class="muted">${esc(r.name)} · ${esc(T.cat[r.category])}</div>
   <label class="f">Ресурс</label><select id="br">${S.data.resources.filter(x=>x.category===r.category&&!x.unavailable).map(x=>`<option value="${x.id}" ${x.id===rid?"selected":""}>${esc(x.name)}</option>`).join("")}</select>
   <label class="f">Объект / место выполнения работ *</label><input id="bs" required data-sug="site" data-chips>
   <label class="f">Назначение *</label><input id="bp" required placeholder="например: разгрузка арматуры" data-sug="purpose" data-chips>
   <div class="row"><div class="grow"><label class="f">Дата и время начала</label><input id="b1" type="datetime-local" value="${dLocalInput(now)}"></div>
   <div class="grow"><label class="f">Планируемое окончание</label><input id="b2" type="datetime-local" value="${dLocalInput(end)}"></div></div>
   <label class="f">Ответственный кладовщик</label><input id="bo" value="${esc(S.user.name||S.user.username)}" data-sug="responsible">
   <label class="f">Комментарий</label><input id="bc">
   <label class="row" style="margin-top:10px;font-weight:600"><input type="checkbox" id="bn"> Сразу выдать в работу</label>
   <div class="row" style="margin-top:14px"><button class="btn acc grow" id="mok">ПОДТВЕРДИТЬ БРОНИРОВАНИЕ</button><button class="btn" data-close>Отмена</button></div>`,
  box=>{sugAttach(box);$("#mok",box).onclick=e=>act(e.target,async()=>{
    const v=s=>$(s,box)?$(s,box).value:"";const s1=new Date(v("#b1")),s2=new Date(v("#b2"));
    if(isNaN(s1)||isNaN(s2))throw new Error("Укажите дату и время.");
    await api("POST","/api/vs/reserve",{resource:v("#br"),qty:1,site:v("#bs"),purpose:v("#bp"),start:s1.toISOString(),end:s2.toISOString(),responsible:v("#bo"),comment:v("#bc"),start_now:$("#bn",box).checked});
    closeModal();await load(["reservations"]);render(["reservations"])},"Забронировано")});
}
function resAction(resvId,a){
  const x=S.data.reservations.find(z=>z.id===resvId);
  if(a==="extend"){const e2=pd(x.end);modal(`<h3>Изменить время окончания</h3><label class="f">Новое окончание</label><input id="ne" type="datetime-local" value="${dLocalInput(e2)}">
    <div class="row" style="margin-top:14px"><button class="btn p grow" id="mok">СОХРАНИТЬ</button><button class="btn" data-close>Отмена</button></div>`,
    box=>{$("#mok",box).onclick=e=>act(e.target,async()=>{await api("POST","/api/vs/reservation/action",{reservation:resvId,action:"extend",end:new Date($("#ne",box).value).toISOString()});closeModal();await load(["reservations"]);render(["reservations"])},"Время изменено")});return}
  const q={start:"Выдать ресурс в работу?",release:"Освободить ресурс?",cancel:"Отменить бронь?"}[a];
  if(!confirm(q))return;
  act(null,async()=>{await api("POST","/api/vs/reservation/action",{reservation:resvId,action:a});await load(["reservations"]);render(["reservations"])},"Готово");
}
function unavail(rid){
  const r=S.data.resources.find(x=>x.id===rid);
  if(r.unavailable){if(confirm("Сделать «"+r.name+"» снова доступным?"))act(null,async()=>{await api("POST","/api/vs/resource/status",{resource:rid,unavailable:false});await load(["resources"]);render(["resources"])},"Ресурс доступен");return}
  modal(`<h3>Ресурс недоступен</h3><div class="muted">${esc(r.name)}</div><label class="f">Причина *</label><input id="ur" placeholder="ремонт, ТО, больничный, отпуск…">
  <div class="row" style="margin-top:14px"><button class="btn r grow" id="mok">ОТМЕТИТЬ НЕДОСТУПНЫМ</button><button class="btn" data-close>Отмена</button></div>`,
  box=>{$("#mok",box).onclick=e=>act(e.target,async()=>{await api("POST","/api/vs/resource/status",{resource:rid,unavailable:true,reason:$("#ur",box).value});closeModal();await load(["resources"]);render(["resources"])},"Сохранено")});
}
function resForm(rid,cat){
  const r=rid?S.data.resources.find(x=>x.id===rid):{category:cat,qty_total:1,unit:cat==="worker"?"":"шт"};
  modal(`<h3>${rid?"Изменить ресурс":"Новый ресурс"}</h3>
  <label class="f">Категория</label><select id="rc">${Object.keys(T.cat).map(k=>`<option value="${k}" ${k===r.category?"selected":""}>${T.cat[k]}</option>`).join("")}</select>
  <label class="f">Название техники / ФИО работника *</label><input id="rn" value="${esc(r.name)}">
  <label class="f">Инвентарный / табельный номер</label><input id="ri" value="${esc(r.inv_number)}">
  <label class="f">Склад / участок</label><input id="rw" value="${esc(r.warehouse)}">
  ${rid?`<label class="row" style="margin-top:10px;font-weight:600"><input type="checkbox" id="ra"> Списать (убрать из списка)</label>`:""}
  <div class="row" style="margin-top:14px"><button class="btn p grow" id="mok">СОХРАНИТЬ</button><button class="btn" data-close>Отмена</button></div>`,
  box=>{$("#mok",box).onclick=e=>act(e.target,async()=>{
    const c=$("#rc",box).value;const d={category:c,name:$("#rn",box).value.trim(),inv_number:$("#ri",box).value.trim(),qty_total:1,unit:c==="worker"?"":"шт",warehouse:$("#rw",box).value.trim()};
    if(!d.name)throw new Error("Укажите название.");
    if(rid&&$("#ra",box).checked){if(resInfo(r).all.length)throw new Error("У ресурса есть активные брони — сначала освободите.");d.archived=true}
    await api(rid?"PATCH":"POST","/api/collections/resources/records"+(rid?"/"+rid:""),d);closeModal();await load(["resources"]);render(["resources"])},"Сохранено")});
}
