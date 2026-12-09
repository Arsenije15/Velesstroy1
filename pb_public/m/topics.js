/* VELESSTROY — часть программы «Задачи и согласования» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
const TOP={arch:false,q:"",res:"",seq:0,people:{}};
const loadDir=()=>api("GET","/api/vs/topic/directory").then(j=>j.people);
const memberPick=(dir,sel)=>`<div class="row" style="gap:6px;flex-wrap:wrap;margin:4px 0">${Object.keys(TGR).filter(g=>dir.some(p=>p.group===g)).map(g=>`<button type="button" class="btn sm" data-grp="${g}">＋ ${TGR[g]} (${dir.filter(p=>p.group===g).length})</button>`).join("")}</div>
  <input data-mq placeholder="🔎 найти человека" style="margin:4px 0"><div style="max-height:34vh;overflow:auto">${Object.keys(TGR).map(g=>{const L=dir.filter(p=>p.group===g);return L.length?`<div class="muted" style="margin-top:8px">${TGR[g]}</div>`+L.map(u=>`<label class="row" data-mrow style="gap:8px;padding:4px 0"><input type="checkbox" data-mem="${u.id}" data-g="${g}" ${sel.includes(u.id)?"checked":""} style="width:22px;height:22px"><span>${esc(u.name)}${u.company?` <span class="muted">· ${esc(u.company)}</span>`:""}</span></label>`).join(""):""}).join("")}</div>`;
const bindPick=box=>{box.querySelectorAll("[data-grp]").forEach(b=>b.onclick=()=>{const cs=[...box.querySelectorAll(`[data-mem][data-g="${b.dataset.grp}"]`)];const on=!cs.every(c=>c.checked);cs.forEach(c=>c.checked=on)});
  const q=box.querySelector("[data-mq]");if(q)q.oninput=()=>box.querySelectorAll("[data-mrow]").forEach(r=>r.style.display=wmatch(q.value,r.textContent)?"":"none")};
function newMemberForm(topicId,onDone,post){
  modal(`<h3>＋ Новый участник</h3><div class="muted">Учётная запись создаётся сразу; входить не нужно — человек получает личную ссылку на эту тему.</div>
   <label class="f">ФИО *</label><input id="nmn" placeholder="Петров Иван Сергеевич"><label class="f">Группа</label><select id="nmg">${Object.keys(TGR).filter(Boolean).map(g=>`<option value="${g}"${g==="podr"?" selected":""}>${TGR[g]}</option>`).join("")}</select>
   <label class="f">Организация / должность</label><input id="nmc" placeholder="ООО «Монтаж», прораб"><label class="f">Телефон</label><input id="nmp" inputmode="tel">
   <div class="row" style="margin-top:12px"><button class="btn p grow" id="mok">СОЗДАТЬ И ДАТЬ ССЫЛКУ</button><button class="btn" data-close>Отмена</button></div>`,box=>{
   $("#mok",box).onclick=e=>act(e.target,async()=>{const r=await (post||((b)=>api("POST","/api/vs/topic/newuser",b)))({topic:topicId,name:$("#nmn",box).value,group:$("#nmg",box).value,company:$("#nmc",box).value,phone:$("#nmp",box).value});
     const u=topicUrl(r.token),msg=encodeURIComponent("Здравствуйте! Ваша ссылка на тему в ВЕЛЕССТРОЙ: "+u);
     box.querySelector(".box").innerHTML=`<h3>✔ ${esc(r.name)} добавлен(а)</h3><div class="muted">Отправьте личную ссылку:</div><input readonly value="${esc(u)}" style="margin-top:6px">
      <div class="row" style="margin-top:8px;gap:6px"><button class="btn sm" id="nmcp">📋 Копировать</button><a class="btn sm" target="_blank" rel="noopener" href="https://t.me/share/url?url=${encodeURIComponent(u)}">Telegram</a><a class="btn sm" target="_blank" rel="noopener" href="https://wa.me/?text=${msg}">WhatsApp</a><button class="btn" data-close>Готово</button></div>`;
     $("#nmcp",box).onclick=async()=>{try{await navigator.clipboard.writeText(u);toast("Скопировано")}catch(_){prompt("Ссылка:",u)}};
     box.querySelectorAll("[data-close]").forEach(b=>b.onclick=()=>{closeModal();onDone&&onDone(r)})},"Участник создан")});
}
async function vTopics(_id,changed){
  if(changed&&!changed.some(c=>/^(topics|subtopics)$/.test(c))&&$("#tpl"))return;
  const [list,subs]=await Promise.all([all("topics",`status="${TOP.arch?"closed":"open"}"`,"-updated"),all("subtopics","","sort")]);if(S.route!=="topics")return;
  const prog=t=>{let d=0,n=0;subs.filter(s=>s.topic===t.id).forEach(s=>{(Array.isArray(s.stages)?s.stages:[]).forEach(x=>{n++;if(x.done)d++})});return [d,n]};
  $("#main").innerHTML=`<h1>Задачи и согласования</h1><div class="tabs" style="margin-bottom:10px"><button class="${TOP.arch?"":"on"}" data-ta="0">Активные</button><button class="${TOP.arch?"on":""}" data-ta="1">Архив</button></div>
   ${!TOP.arch?`<div class="row" style="margin-bottom:10px"><button class="btn p" id="tpnew">＋ Новая тема</button></div>`:""}
   ${TOP.arch?"":hubHtml()}<div id="tpl">${list.length?`<div class="card list">${list.map(t=>{const [d,n]=prog(t),ns=subs.filter(s=>s.topic===t.id).length;return `<a class="it" href="#/topic/${t.id}"><div style="flex:1"><b>${esc(t.title)}</b>
     <div class="muted">${ns} подтем · участников ${(t.members||[]).length} · обновлено ${dt(t.updated)}</div>${n?`<div style="height:6px;background:var(--line);border-radius:3px;margin-top:6px"><div style="height:6px;width:${Math.round(d/n*100)}%;background:var(--g);border-radius:3px"></div></div>`:""}</div>
     <span class="pill ${t.status==="open"?(n&&d===n?"g":"b"):"gr"}">${n?d+" / "+n:"—"}</span></a>`}).join("")}</div>`:`<div class="card empty">${TOP.arch?"Архив пуст":"Тем пока нет — создайте первую кнопкой «＋ Новая тема»"}</div>`}</div>`;
  document.querySelectorAll("[data-ta]").forEach(b=>b.onclick=()=>{TOP.arch=b.dataset.ta==="1";vTopics()});
  const nb=$("#tpnew");if(nb)nb.onclick=()=>act(nb,()=>topicEdit(null));
  if($("#hub")){hubBind();if(!HUB.data)hubLoad()}
}
async function topicEdit(t){const dir=await loadDir();
  modal(`<h3>${t?"Изменить тему":"Новая тема"}</h3><label class="f" for="tpt">Название</label><input id="tpt" value="${esc(t?t.title:"")}" placeholder="Поставка лифтов, корпус В1">
   <label class="f" for="tpd">Описание</label><textarea id="tpd" rows="3">${esc(t?t.description:"")}</textarea>
   <label class="f">Участники темы</label>${memberPick(dir,t?t.members||[]:[S.user.id])}
   <div class="row" style="margin-top:12px"><button class="btn p grow" id="mok">СОХРАНИТЬ</button><button class="btn" data-close>Отмена</button></div>`,box=>{bindPick(box);$("#mok",box).onclick=e=>act(e.target,async()=>{
    const r=await api("POST","/api/vs/topic/save",{id:t?t.id:"",title:$("#tpt",box).value,description:$("#tpd",box).value,members:[...box.querySelectorAll("[data-mem]:checked")].map(c=>c.dataset.mem)});
    closeModal();if(t)render(null,true);else location.hash="#/topic/"+r.id},"Тема сохранена")});
}
async function subEdit(t,s,people){const dir=await loadDir();await xfLoad();
  const st=s&&Array.isArray(s.stages)?s.stages:[];const all=people.map(p=>p.id);
  const stH=(x)=>`<div class="row" data-stg="${esc(x.uid||"")}" style="gap:6px;margin-top:4px"><input data-k="name" value="${esc(x.name||"")}" placeholder="Этап: согласовать чертежи" style="flex:1;min-width:160px"><input data-k="deadline" type="date" value="${esc(x.deadline||"")}" style="width:auto"><button class="btn sm" data-stx aria-label="Удалить этап">✕</button></div>`;
  modal(`<h3>${s?"Изменить подтему":"Новая подтема"}</h3><label class="f" for="sbt">Название</label><input id="sbt" value="${esc(s?s.title:"")}">
   <label class="f" for="sbd">Описание</label><textarea id="sbd" rows="2">${esc(s?s.description:"")}</textarea>
   <label class="f">Этапы</label><div id="sbst">${(st.length?st:[{},{}]).map(stH).join("")}</div><button class="btn sm" id="sbadd" style="margin-top:6px">＋ Этап</button>
   ${xfBlock("subtopic",s?s.extra:{})}<label class="f">Кто участвует в подтеме <span class="muted">(можно любого — он добавится в тему)</span></label>${memberPick(dir,s?s.members||[]:[])}
   <div class="row" style="margin-top:12px"><button class="btn p grow" id="mok">СОХРАНИТЬ</button><button class="btn" data-close>Отмена</button></div>`,box=>{bindPick(box);xfApply(box,"subtopic");
    const bx=()=>box.querySelectorAll("[data-stx]").forEach(b=>b.onclick=()=>b.closest("[data-stg]").remove());bx();
    $("#sbadd",box).onclick=()=>{$("#sbst",box).insertAdjacentHTML("beforeend",stH({}));bx()};
    $("#mok",box).onclick=e=>act(e.target,async()=>{
      const stages=[...box.querySelectorAll("[data-stg]")].map(r=>({uid:r.dataset.stg,name:r.querySelector('[data-k="name"]').value,deadline:r.querySelector('[data-k="deadline"]').value})).filter(x=>x.name.trim());
      xfCheck(box,"subtopic");const sx=box.querySelector('[data-xf="subtopic"]');
      await api("POST","/api/vs/sub/save",Object.assign({id:s?s.id:"",topic:t.id,title:$("#sbt",box).value,description:$("#sbd",box).value,members:[...box.querySelectorAll("[data-mem]:checked")].map(c=>c.dataset.mem),stages},sx?{extra:xfRead(sx,s&&s.extra)}:{}));
      closeModal();render(null,true)},"Подтема сохранена")});
}
async function topicSearch(){const my=++TOP.seq;const q=lcq(TOP.q);const box=$("#tps");if(!box)return;
  if(q.length<2){TOP.res="";box.innerHTML="";return}box.innerHTML=`<div class="muted">Ищу…</div>`;
  const W=q.split(/\s+/).filter(Boolean).slice(0,6);
  const [mp,op]=await Promise.all([api("GET",`/api/collections/mpz_stock/records?perPage=200&sort=name&filter=${encodeURIComponent(qWords(W.join(" ")).map(w=>"("+xv(w).map(v=>`name~"${v}"||code~"${v}"`).join("||")+")").join("&&"))}`).catch(()=>({items:[],totalItems:0})),
    api("GET",`/api/collections/oper_rows/records?perPage=200&sort=pid&filter=${encodeURIComponent(wfil(W.join(" ")))}`).catch(()=>({items:[],totalItems:0}))]);
  if(my!==TOP.seq||!$("#tps"))return;
  [[op,operText],[mp,mpzText]].forEach(([j,fx])=>{const raw=j.items.length;j.items=j.items.filter(x=>wmatch(W.join(" "),fx(x)));j.totalItems=j.items.length+Math.max(0,j.totalItems-raw);j.items=j.items.slice(0,30)});
  const opRow=x=>`<div style="padding:6px 0;border-bottom:1px dashed var(--line)"><b>${esc(x.pid)}</b> · ${esc(x.name_proj||x.name_supp||x.name_1c)} <span class="muted">— ${fmtQ(x.qty_c||x.qty)} ${esc(x.unit_c||x.unit)}</span>
    <div class="muted">${esc([x.code,x.subobject].filter(Boolean).join(" · "))}</div><div>${esc(x.supplier)} ${stagePill(x.stage)}${x.torg?` <span class="muted">УПД/ТОРГ ${esc(x.torg)}</span>`:""}</div></div>`;
  TOP.res=`<div style="max-height:60vh;overflow:auto"><h3 style="margin-top:10px">Оперативка — ${op.totalItems}${op.totalItems>op.items.length?` <span class="muted">(первые ${op.items.length})</span>`:""}</h3>${op.items.length?op.items.map(opRow).join(""):`<div class="muted">ничего</div>`}
   <h3 style="margin-top:10px">Остатки МПЗ — ${mp.totalItems}</h3>${mp.items.length?`<div class="tw"><table><tr><th>Номенклатура</th><th>Код</th><th>Склад</th><th>Остаток</th><th>Качество</th></tr>${mp.items.map(x=>`<tr><td>${esc(x.name)}</td><td>${esc(x.code)}</td><td>${esc(whShort(x.warehouse))}</td><td class="r" style="white-space:nowrap">${fmtQ(x.qty_end)} ${esc(x.unit)}</td><td>${esc(x.quality)}</td></tr>`).join("")}</table></div>`:`<div class="muted">ничего</div>`}</div>`;
  $("#tps").innerHTML=TOP.res}
const topicUrl=tok=>location.origin+"/z.html?t="+tok;
async function topicLinks(t,people){
  const draw=async()=>{const L=(await api("GET","/api/vs/topic/links/"+t.id)).links;const act1=uid=>L.find(l=>l.user===uid&&!l.revoked);
    const P=people.filter(p=>p.id!==S.user.id);
    return `<h3>🔗 Личные ссылки — «${esc(t.title)}»</h3><div class="muted">Каждому участнику — своя ссылка. По ней он видит <b>только эту тему</b> (свои подтемы, этапы, сообщения и поиск материалов), отдельной страницей, без входа в программу. Отметки и сообщения пишутся под его именем. Ссылку можно отключить.</div>
     <div style="max-height:56vh;overflow:auto;margin-top:8px">${P.map(p=>{const l=act1(p.id);const msg=l?encodeURIComponent("Тема «"+t.title+"» — ваша ссылка: "+topicUrl(l.token)):"";
      return `<div style="padding:8px 0;border-bottom:1px dashed var(--line)"><b>${esc(p.name)}</b> <span class="muted">${esc(TGR[p.group]||T.roles[p.role]||p.role||"")}${p.company?" · "+esc(p.company):""}</span>
       ${l?`<div class="muted">ссылка создана ${dt(l.created)} · открывали ${l.views||0} раз${l.last_view?", последний "+dt(l.last_view):""}</div>
        <div class="row" style="margin-top:4px;gap:6px"><button class="btn sm" data-tlc="${esc(l.token)}">📋 Копировать</button><a class="btn sm" target="_blank" rel="noopener" href="https://t.me/share/url?url=${encodeURIComponent(topicUrl(l.token))}&text=${encodeURIComponent("Тема «"+t.title+"»")}">Telegram</a><a class="btn sm" target="_blank" rel="noopener" href="https://wa.me/?text=${msg}">WhatsApp</a><button class="btn sm" data-tlr="${l.id}" data-tln="${esc(p.name)}">Отключить</button></div>`
        :`<div class="row" style="margin-top:4px"><button class="btn sm p" data-tln1="${p.id}">＋ Создать ссылку</button></div>`}</div>`}).join("")||`<div class="muted">В теме нет других участников — добавьте их через «✏ Изменить».</div>`}</div>
     <div class="row" style="margin-top:12px">${P.some(p=>!act1(p.id))?`<button class="btn p grow" id="tlall">Создать ссылки всем без ссылки</button>`:""}<button class="btn" data-close>Закрыть</button></div>`};
  const bindM=box=>{
    box.querySelectorAll("[data-tlc]").forEach(b=>b.onclick=async()=>{const u=topicUrl(b.dataset.tlc);try{await navigator.clipboard.writeText(u);toast("Ссылка скопирована")}catch(_){prompt("Ссылка:",u)}});
    const mk=async ids=>{await api("POST","/api/vs/topic/links/create",{topic:t.id,users:ids});box.querySelector(".box").innerHTML=await draw();bindM(box)};
    box.querySelectorAll("[data-tln1]").forEach(b=>b.onclick=()=>act(b,()=>mk([b.dataset.tln1]),"Ссылка создана"));
    const al=$("#tlall",box);if(al)al.onclick=()=>act(al,()=>mk(people.filter(p=>p.id!==S.user.id).map(p=>p.id)),"Ссылки созданы");
    box.querySelectorAll("[data-tlr]").forEach(b=>b.onclick=()=>{if(!confirm("Отключить ссылку для «"+b.dataset.tln+"»? Она перестанет открываться."))return;
      act(b,async()=>{await api("POST","/api/vs/topic/links/revoke",{link:b.dataset.tlr});box.querySelector(".box").innerHTML=await draw();bindM(box)},"Ссылка отключена")});
  };
  modal(await draw(),bindM);
}
async function vTopic(id,changed){await xfLoad();
  if(changed&&!changed.some(c=>/^(topics|subtopics|topic_msgs)$/.test(c))&&$("#tpv"))return;
  let t;try{t=await api("GET","/api/collections/topics/records/"+id)}catch(e){if(S.route==="topic/"+id)$("#main").innerHTML=`<div class="card empty">Тема не найдена или у вас нет доступа.<br><a href="#/topics">← К темам</a></div>`;return}
  const [subs,msgs,pp]=await Promise.all([all("subtopics",`topic="${id}"`,"sort"),all("topic_msgs",`topic="${id}"`,"created"),api("GET","/api/vs/topic/people/"+id).catch(()=>({people:[]}))]);
  if(S.route!=="topic/"+id)return;
  const people=pp.people,P=i=>{const p=people.find(x=>x.id===i);return p?p.name:"—"};const me=S.user.id,open=t.status==="open";
  // 1.9.6: тему, подтемы, участников и ссылки меняет любой участник темы; в архив — руководитель или автор темы
  const B=can.boss()||(t.members||[]).includes(me),BA=can.boss()||t.created_by===me;
  const today=new Date(Date.now()+180*60000).toISOString().slice(0,10);
  $("#main").innerHTML=`<div class="row noprint"><a class="btn sm" href="#/topics">← Темы</a>${B&&open?`<button class="btn sm" id="tped">✏ Изменить</button>`:""}${B&&open?`<button class="btn sm" id="tpnu">＋ Новый участник</button>`:""}${BA?`<button class="btn sm" id="tpst">${open?"🔒 Закрыть (в архив)":"↺ Открыть снова"}</button>`:""}</div>
   <h1 id="tpv">${esc(t.title)} ${open?"":`<span class="pill gr">АРХИВ</span>`}</h1>${t.description?`<div class="card" style="white-space:pre-wrap">${esc(t.description)}</div>`:""}
   <div class="card"><div class="muted">Участники: ${people.map(p=>esc(p.name)).join(", ")||"—"}</div>
    ${B&&open?`<div class="row noprint" style="margin-top:8px"><button class="btn sm acc" id="tplink">🔗 Личные ссылки участникам</button><span class="muted">по ссылке участник видит только эту тему — отдельной страницей, без входа</span></div>`:""}</div>
   ${hubHtml()}
   <div class="row" style="justify-content:space-between;margin-top:6px"><h2>Подтемы (${subs.length})</h2>${B&&open?`<button class="btn p sm" id="sbnew">＋ Подтема</button>`:""}</div>
   ${subs.map(s=>{const st=Array.isArray(s.stages)?s.stages:[],d=st.filter(x=>x.done).length,mem=(s.members||[]).includes(me),can2=(B||mem)&&open&&(s.status==="open"||B),ms=msgs.filter(m=>m.subtopic===s.id);
     return `<div class="card" data-sub="${s.id}" style="border-left:5px solid ${s.status==="closed"?"var(--line)":st.length&&d===st.length?"var(--g)":"var(--b, #2563eb)"}">
      <div class="row" style="justify-content:space-between"><b style="font-size:17px">${esc(s.title)}</b><span class="pill ${s.status==="closed"?"gr":d===st.length&&st.length?"g":"b"}">${s.status==="closed"?"ЗАКРЫТА":d+" / "+st.length}</span></div>
      ${s.description?`<div style="white-space:pre-wrap;margin-top:4px">${esc(s.description)}</div>`:""}${xfLine("subtopic",s.extra)?`<div style="margin-top:4px">${xfLine("subtopic",s.extra)}</div>`:""}<div class="muted" style="margin-top:4px">Участвуют: ${(s.members||[]).map(P).map(esc).join(", ")}</div>
      <div style="margin-top:8px">${st.map(x=>{const late=!x.done&&x.deadline&&x.deadline<today;return `<label class="row" style="gap:10px;padding:6px 0;border-bottom:1px dashed var(--line)"><input type="checkbox" data-stage="${s.id}:${esc(x.uid)}" ${x.done?"checked":""} ${can2?"":"disabled"} style="width:24px;height:24px">
        <span style="flex:1;${x.done?"text-decoration:line-through;opacity:.7":""}">${esc(x.name)}${x.deadline?` <span class="pill ${late?"r":x.done?"g":"gr"}">до ${dmy(x.deadline)}</span>`:""}${x.done?`<div class="muted">✔ ${esc(x.done_by)}, ${dt(x.done_at)}</div>`:""}</span></label>`}).join("")||`<div class="muted">Этапов нет</div>`}</div>
      <details style="margin-top:8px" ${ms.length&&ms.length<=6?"open":""}><summary class="muted">Сообщения (${ms.filter(m=>m.kind==="msg").length})</summary><div style="max-height:260px;overflow:auto">${ms.slice(-40).map(m=>`<div style="padding:4px 0;${m.kind==="msg"?"":"opacity:.7;font-size:13px"}"><b>${esc(m.user_name)}</b> <span class="muted">${dt(m.created)}</span><div style="white-space:pre-wrap">${esc(m.text)}</div></div>`).join("")}</div></details>
      ${can2?`<div class="row" style="margin-top:6px"><input id="tm_${s.id}" placeholder="Короткое сообщение…" style="flex:1"><button class="btn sm" data-msg="${s.id}">➤</button></div>`:""}
      ${B?`<div class="row" style="margin-top:8px"><button class="btn sm" data-sbed="${s.id}">✏ Подтема</button><button class="btn sm" data-sbst="${s.id}">${s.status==="open"?"Закрыть подтему":"Открыть подтему"}</button></div>`:""}</div>`}).join("")||`<div class="card empty">Подтем пока нет</div>`}`;
  const tl=$("#tplink");if(tl)tl.onclick=()=>act(tl,()=>topicLinks(t,people));
  hubBind();if(!HUB.data)hubLoad();
  const ed=$("#tped");if(ed)ed.onclick=()=>act(ed,()=>topicEdit(t));
  const nu=$("#tpnu");if(nu)nu.onclick=()=>newMemberForm(t.id,()=>render(null,true));
  const ts=$("#tpst");if(ts)ts.onclick=()=>{if(confirm(open?"Закрыть тему и перенести в архив?":"Открыть тему снова?"))act(ts,async()=>{await api("POST","/api/vs/topic/status",{id,status:open?"closed":"open"});render(null,true)},open?"Тема в архиве":"Тема открыта")};
  const sn=$("#sbnew");if(sn)sn.onclick=()=>act(sn,()=>subEdit(t,null,people));
  document.querySelectorAll("[data-sbed]").forEach(b=>b.onclick=()=>act(b,()=>subEdit(t,subs.find(s=>s.id===b.dataset.sbed),people)));
  document.querySelectorAll("[data-sbst]").forEach(b=>b.onclick=()=>{const s=subs.find(x=>x.id===b.dataset.sbst);act(b,async()=>{await api("POST","/api/vs/sub/status",{sub:s.id,status:s.status==="open"?"closed":"open"});render(null,true)})});
  document.querySelectorAll("[data-stage]").forEach(c=>c.onchange=()=>{const [sid,uid]=c.dataset.stage.split(":");act(null,async()=>{await api("POST","/api/vs/sub/stage",{sub:sid,uid,done:c.checked});render(null,true)})});
  document.querySelectorAll("[data-msg]").forEach(b=>{const inp=$("#tm_"+b.dataset.msg);const send=()=>{if(!inp.value.trim())return;act(b,async()=>{await api("POST","/api/vs/sub/msg",{sub:b.dataset.msg,text:inp.value});inp.value="";dirty.delete(inp.id);render(null,true)})};b.onclick=send;inp.onkeydown=e=>{if(e.key==="Enter")send()}});
}
