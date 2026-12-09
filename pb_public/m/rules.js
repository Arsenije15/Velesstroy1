/* VELESSTROY — часть программы «Инструкции и поставщики» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
let RF={q:"",show:"active"};
function vRules(sub){
  const tabs=`<div class="tabs"><a class="tab ${sub==="acts"?"":"on"}" href="#/rules">Правила по УПД</a><a class="tab ${sub==="acts"?"on":""}" href="#/rules/acts">Акты несоответствия</a></div>`;
  if(sub==="acts"){if(!$("#actsbox")){$("#main").innerHTML=`<h1>База ограничений и инструкций</h1>${tabs}<div id="actsbox"></div>`;vActs($("#actsbox"))}return}
  const today=tday();
  let L=(S.data.rules||[]);
  if(RF.show==="active")L=L.filter(r=>r.active);
  if(RF.q){L=L.filter(r=>wmatch(RF.q,[r.upd_number,r.supplier,r.sender,r.description,r.reason].join(" ")))}
  const tp=S.data.checklist_templates||[];
  $("#main").innerHTML=`<h1>База ограничений и инструкций</h1>${tabs}
  <div class="card noprint"><div class="row"><div class="grow"><input id="rq" placeholder="Поиск: УПД, поставщик, текст" value="${esc(RF.q)}"></div>
   <select id="rs" style="width:auto"><option value="active" ${RF.show==="active"?"selected":""}>Только активные</option><option value="all" ${RF.show==="all"?"selected":""}>Все</option></select>
   ${can.manage()?`<button class="btn acc" id="rn">＋ Новое правило</button>`:""}</div></div>
  ${L.length?L.map(r=>{const a=T.act[r.action]||[r.action,"gr"];const exp=r.valid_to&&r.valid_to.slice(0,10)<today,fut=r.valid_from&&r.valid_from.slice(0,10)>today;
   return `<div class="card"><div class="row"><span class="pill ${a[1]}">${a[0].toUpperCase()}</span>${!r.active?`<span class="pill gr">НЕАКТИВНО</span>`:""}${exp?`<span class="pill gr">СРОК ИСТЁК</span>`:""}${fut?`<span class="pill gr">ЕЩЁ НЕ ДЕЙСТВУЕТ</span>`:""}
    <span class="muted">версия ${r.version||1}</span></div>
    <div style="margin-top:6px;font-weight:700">${r.upd_number?"УПД № "+esc(r.upd_number):""}${r.upd_number&&(r.supplier||r.sender)?" · ":""}${esc(r.supplier)}${r.sender?" · отправитель: "+esc(r.sender):""}</div>
    <div>${esc(r.description)}</div>${r.reason?`<div class="muted">Причина: ${esc(r.reason)}</div>`:""}
    <div class="muted">${r.action==="approval"?"Согласует: "+(r.approver_role==="admin"?"администратор":"руководитель")+" · ":""}Действует: ${r.valid_from?r.valid_from.slice(0,10).split("-").reverse().join("."):"сразу"} – ${r.valid_to?r.valid_to.slice(0,10).split("-").reverse().join("."):"бессрочно"} · изменил ${esc(uname(r.updated_by||r.created_by))} ${dt(r.updated)}</div>
    ${can.manage()?`<div class="row noprint" style="margin-top:8px"><button class="btn sm" data-re="${r.id}">Изменить</button><button class="btn sm" data-rt="${r.id}">${r.active?"Деактивировать":"Активировать"}</button></div>`:""}</div>`}).join(""):`<div class="card empty">Правил нет</div>`}
  ${can.admin()?`<h2>Шаблон чек-листа приёмки</h2><div class="card">${tp.map(t=>`<div class="chk"><div style="flex:1"><div class="t" style="${t.active?"":"text-decoration:line-through;color:#888"}">${esc(t.title)}</div>
   <div class="muted">порядок ${t.sort} · ${t.required?"обязательный":"необязательный"}${t.active?"":" · отключён"}</div></div><button class="btn sm" data-te="${t.id}">Изменить</button></div>`).join("")}
   <div style="height:8px"></div><button class="btn sm" id="tn">＋ Добавить пункт</button><div class="muted" style="margin-top:6px">Изменения применяются к новым приёмкам.</div></div>`:""}`;
  $("#rq").oninput=e=>{RF.q=e.target.value;clearTimeout(window._rq);window._rq=setTimeout(()=>{vRules();const i=$("#rq");i.focus();i.setSelectionRange(i.value.length,i.value.length)},300)};
  $("#rs").onchange=e=>{RF.show=e.target.value;vRules()};
  const n=$("#rn");if(n)n.onclick=()=>ruleForm(null);
  document.querySelectorAll("[data-re]").forEach(b=>b.onclick=()=>ruleForm(b.dataset.re));
  document.querySelectorAll("[data-rt]").forEach(b=>b.onclick=()=>{const r=S.data.rules.find(x=>x.id===b.dataset.rt);
    if(confirm((r.active?"Деактивировать":"Активировать")+" правило?"))act(b,async()=>{await api("PATCH","/api/collections/rules/records/"+r.id,{active:!r.active});await load(["rules"]);vRules()},"Сохранено")});
  document.querySelectorAll("[data-te]").forEach(b=>b.onclick=()=>tplForm(b.dataset.te));
  const tn=$("#tn");if(tn)tn.onclick=()=>tplForm(null);
}
function ruleForm(id){
  const r=id?S.data.rules.find(x=>x.id===id):{action:"deny",approver_role:"manager",active:true};
  modal(`<h3>${id?"Изменить правило":"Новое правило"}</h3><div class="muted">Заполните хотя бы одно поле: номер УПД, поставщик или отправитель.</div>
  <label class="f">Номер УПД (необязательно)</label><input id="fu" value="${esc(r.upd_number)}">
  <label class="f">Поставщик</label><input id="fs" value="${esc(r.supplier)}"><label class="f">Грузоотправитель</label><input id="fn" value="${esc(r.sender)}">
  <label class="f">Решение *</label><select id="fa"><option value="deny" ${r.action==="deny"?"selected":""}>ЗАПРЕЩЕНО (красный)</option><option value="approval" ${r.action==="approval"?"selected":""}>ТРЕБУЕТСЯ СОГЛАСОВАНИЕ (жёлтый)</option><option value="allow" ${r.action==="allow"?"selected":""}>РАЗРЕШЕНО (зелёный)</option></select>
  <label class="f">Кто согласует</label><select id="fr"><option value="manager" ${r.approver_role!=="admin"?"selected":""}>Руководитель или администратор</option><option value="admin" ${r.approver_role==="admin"?"selected":""}>Только администратор</option></select>
  <label class="f">Инструкция для кладовщика *</label><textarea id="fd">${esc(r.description)}</textarea>
  <label class="f">Причина ограничения</label><input id="fe" value="${esc(r.reason)}">
  <div class="row"><div class="grow"><label class="f">Действует с</label><input id="f1" type="date" value="${r.valid_from?r.valid_from.slice(0,10):""}"></div><div class="grow"><label class="f">Действует по</label><input id="f2" type="date" value="${r.valid_to?r.valid_to.slice(0,10):""}"></div></div>
  <label class="row" style="margin-top:10px;font-weight:600"><input type="checkbox" id="fv" ${r.active?"checked":""}> Правило активно</label>
  <div class="row" style="margin-top:14px"><button class="btn p grow" id="mok">СОХРАНИТЬ</button><button class="btn" data-close>Отмена</button></div>`,
  box=>{$("#mok",box).onclick=e=>act(e.target,async()=>{const v=s=>$(s,box).value.trim();
    const d={upd_number:v("#fu"),supplier:v("#fs"),sender:v("#fn"),action:v("#fa"),approver_role:v("#fr"),description:v("#fd"),reason:v("#fe"),
      valid_from:v("#f1")?v("#f1")+" 00:00:00.000Z":"",valid_to:v("#f2")?v("#f2")+" 00:00:00.000Z":"",active:$("#fv",box).checked};
    if(!d.description)throw new Error("Заполните инструкцию.");
    if(!d.upd_number&&!d.supplier&&!d.sender)throw new Error("Укажите номер УПД, поставщика или отправителя.");
    if(d.valid_from&&d.valid_to&&d.valid_to<d.valid_from)throw new Error("Дата окончания раньше даты начала.");
    await api(id?"PATCH":"POST","/api/collections/rules/records"+(id?"/"+id:""),d);closeModal();await load(["rules"]);vRules()},"Правило сохранено")});
}
function tplForm(id){
  const t=id?S.data.checklist_templates.find(x=>x.id===id):{required:true,active:true,sort:((S.data.checklist_templates||[]).reduce((m,x)=>Math.max(m,x.sort||0),0)+10)};
  modal(`<h3>Пункт чек-листа</h3><label class="f">Текст *</label><textarea id="tt">${esc(t.title)}</textarea>
  <label class="f">Порядок</label><input id="to" type="number" value="${t.sort}">
  <label class="row" style="margin-top:10px;font-weight:600"><input type="checkbox" id="tr" ${t.required?"checked":""}> Обязательный</label>
  <label class="row" style="margin-top:10px;font-weight:600"><input type="checkbox" id="ta" ${t.active?"checked":""}> Активен</label>
  <div class="row" style="margin-top:14px"><button class="btn p grow" id="mok">СОХРАНИТЬ</button><button class="btn" data-close>Отмена</button></div>`,
  box=>{$("#mok",box).onclick=e=>act(e.target,async()=>{const d={title:$("#tt",box).value.trim(),sort:parseInt($("#to",box).value||"0",10),required:$("#tr",box).checked,active:$("#ta",box).checked};
    if(!d.title)throw new Error("Введите текст.");await api(id?"PATCH":"POST","/api/collections/checklist_templates/records"+(id?"/"+id:""),d);closeModal();await load(["checklist_templates"]);vRules()},"Сохранено")});
}
