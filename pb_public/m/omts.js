/* VELESSTROY — часть программы «ОМТС — согласование заявок» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
async function vOmts(_i,changed){if(changed&&$("#omtl"))return;
  $("#main").innerHTML=`<h1>✍ ОМТС — согласование заявок</h1><div class="muted">Откройте заявку, проверьте позиции и нажмите «Согласовано ОМТС». Подпись сразу видна складу.</div>
   <div class="card" style="margin-top:8px"><input id="omtq" placeholder="🔎 номер, объект, заявитель, материал" value="${esc(OMT.q)}" autocomplete="off"></div><div id="omtl"><div class="muted">Загрузка…</div></div>`;$("#omtq").closest(".card").insertAdjacentHTML("beforebegin",`<div id="omtpdf" style="margin:10px 0"></div>`);omtPdf();
  {let t=0;$("#omtq").oninput=()=>{clearTimeout(t);t=setTimeout(()=>{OMT.q=$("#omtq").value.trim();omtLoad()},350)}}
  await omtLoad()}
async function omtLoad(){const box=$("#omtl");if(!box)return;let j;try{j=await api("GET","/api/vs/omts/list?q="+encodeURIComponent(OMT.q))}catch(e){box.innerHTML=`<div class="banner red">${esc(e.message)}</div>`;return}
  if(!$("#omtl"))return;const nw=j.items.filter(x=>!x.omts).length;
  // 1.9.74: строка — главное крупно, второе мелко; статус — только «нет подписи» / «на почте»; действие — кнопка; «Снять подпись» — в «⋯»
  box.innerHTML=`<div class="rq2bar"><span>Без подписи ОМТС: <b>${nw}</b> · всего открытых: ${j.items.length}</span><span class="seg"><button type="button" class="${OMT.me?"":"on"}" data-ow="all">Все ${j.items.length}</button><button type="button" class="${OMT.me?"on":""}" data-ow="me">Ждут тебя ${nw}</button></span></div>`+(j.items.length?j.items.map(r=>`<div class="card omc ${OMT.me&&r.omts?"omhide":""}" data-need="${r.omts?0:1}" style="margin-bottom:10px">
    <div class="omh"><div class="rq2a"><span class="av" style="background:${avCol(r.applicant)}">${esc(initials(r.applicant))}</span><div style="min-width:0"><div class="rq2t">№ ${esc(r.number)}</div><div class="rq2s">${esc(r.object)}</div></div></div>
     <div style="min-width:0"><div class="rq2m">${esc(r.applicant)}</div><div class="rq2s">${dt(r.created)} · позиций ${r.items.length}</div></div>
     <div class="rq2c">${r.in_mail?'<span class="pill y">на почте</span>':""}${r.omts?`<span class="rq2s" style="color:var(--g)">✓ Согласовано ОМТС — ${esc(r.omts.name)} · ${dt(r.omts.at)}</span>`:`<span class="pill r">нет подписи ОМТС</span><button type="button" class="chip g" data-oms="${r.id}" data-v="1">✅ Согласовано ОМТС</button>`}</div>
     <button type="button" class="rq2x" data-omr="${r.id}" data-sg="${r.omts?1:0}" aria-label="Действия">⋯</button></div>
    <details style="margin-top:6px" ${r.omts?"":"open"}><summary>Позиции (${r.items.length})</summary><div class="tw"><table><tr><th>№</th><th>Материал</th><th>Кол-во</th><th>PID</th><th>Поставщик / УПД</th></tr>${r.items.map((x,i)=>`<tr><td>${i+1}</td><td>${esc(x.material)}</td><td style="white-space:nowrap">${fmtQ(x.qty)} ${esc(x.unit)}</td><td>${esc(x.pid||"")}</td><td>${esc([x.supplier,x.upd].filter(Boolean).join(" · "))}</td></tr>`).join("")}</table></div></details></div>`).join(""):'<div class="empty">Открытых заявок нет</div>');
  box.querySelectorAll("[data-ow]").forEach(x=>x.onclick=()=>{OMT.me=x.dataset.ow==="me";box.querySelectorAll("[data-ow]").forEach(y=>y.classList.toggle("on",y===x));box.querySelectorAll(".omc").forEach(c=>c.classList.toggle("omhide",OMT.me&&c.dataset.need==="0"))});
  box.querySelectorAll("[data-omr]").forEach(b=>b.onclick=()=>popMenu(b,[["pos","📋 Позиции — показать / скрыть"],b.dataset.sg==="1"?["un","↩ Снять подпись ОМТС"]:["sg","✅ Согласовано ОМТС"]],k=>{
    if(k==="pos"){const d=b.closest(".omc").querySelector("details");if(d)d.open=!d.open;return}
    act(b,async()=>{await api("POST","/api/vs/omts/sign",{request:b.dataset.omr,value:k==="sg"});await omtLoad()},k==="sg"?"Подписано: согласовано ОМТС":"Подпись снята")}));
  box.querySelectorAll("[data-oms]").forEach(b=>b.onclick=()=>act(b,async()=>{await api("POST","/api/vs/omts/sign",{request:b.dataset.oms,value:b.dataset.v==="1"});await omtLoad()},b.dataset.v==="1"?"Подписано: согласовано ОМТС":"Подпись снята"))}
const OPS={ok:["✅ можно выдавать","g"],wait:["⏳ УПД ещё нет","y"],no:["⛔ выдавать нельзя","r"],none:["⛔ нет в оперативке","r"]};
async function omtPrintApp(rid){const d=await api("GET","/api/vs/omts/req/"+encodeURIComponent(rid));printRequest(d.r,d.items)}
function omtTodo(d){const L=[];if(d.status==="error")return [["del","🗑 Убрать — не прочитан","r"]];
  if(d.status!=="signed"&&d.ok)L.push(["sign","✍ Вписать и подписать","g"]);if(d.wait)L.push(["wait","⏳ Ждём УПД: "+d.wait,"y"]);if(d.status==="signed"&&d.has_out&&!d.downloaded)L.push(["out","⬇ PDF с подписью","b"]);return L}
const omtSign=()=>{let o={};try{o=JSON.parse(localStorage.getItem("vs_omts_sign")||"{}")}catch(_){}return Object.assign({pos:"Вед. специалист ОМТС",org:"ООО «Велесстрой»",obj:"Геленджик Марина",fio:(S.user&&S.user.name)||"",img:""},o)};
const omtSignSave=x=>{try{localStorage.setItem("vs_omts_sign",JSON.stringify(Object.assign(omtSign(),x)))}catch(_){toast("Не сохранилось (память браузера)","err")}};
function omtOperPick(q0,cb){modal(`<h3>🔎 Оперативка — ручная проверка</h3><div class="row"><input id="ooq" class="grow" style="flex:1" value="${esc(q0||"")}" placeholder="PID, название, поставщик"><button class="btn p" id="oog">Найти</button></div><div id="oor" style="margin-top:8px;max-height:60vh;overflow:auto"></div>
  <div class="row" style="margin-top:10px"><button class="btn grow" data-close>Закрыть</button></div>`,mb=>{const go=async()=>{const box=$("#oor",mb);box.innerHTML=`<div class="muted">Ищу…</div>`;
    try{const L=(await api("GET","/api/vs/omts/oper?q="+encodeURIComponent($("#ooq",mb).value))).items||[];
      box.innerHTML=L.length?L.map((x,i)=>`<div class="card" style="padding:8px;margin-top:6px"><div class="row" style="justify-content:space-between;gap:6px"><b>PID ${esc(x.pid||"—")}</b><span class="pill ${OPS[x.st][1]}">${OPS[x.st][0]}</span></div>
        <div>${esc(x.name)}</div>${x.ns?`<div class="muted">${esc(x.ns)}</div>`:""}<div class="muted">${esc(x.sup)} · ${x.upd?"УПД "+esc(x.upd)+" от "+esc(x.date):"УПД нет"} · ${esc(x.stage)}${x.spec?" · "+esc(x.spec):""}</div>
        <button type="button" class="btn sm p" data-oot="${i}" style="margin-top:6px">Взять в строку</button></div>`).join(""):`<div class="muted">Ничего не нашёл.</div>`;
      box.querySelectorAll("[data-oot]").forEach(b=>b.onclick=()=>{cb(L[+b.dataset.oot]);closeModal()})}catch(e){box.innerHTML=`<div class="banner red">${esc(e.message)}</div>`}};
    $("#oog",mb).onclick=go;$("#ooq",mb).onkeydown=e=>{if(e.key==="Enter")go()};go()})}
async function omtPdfDl(id,kind,name){const r=await fetch(`/api/vs/omts/pdf/${id}/${kind}`,{headers:{Authorization:S.auth}});if(!r.ok)throw new Error("Файл не скачался");saveBlob(await r.blob(),name)}
async function omtPdf(){const box=$("#omtpdf");if(!box)return;let L=[];
  try{L=(await api("GET","/api/vs/omts/pdf")).items||[]}catch(e){box.innerHTML=`<div class="banner red">${esc(e.message)}</div>`;return}
  box.innerHTML=`<div class="card"><h3 style="margin-top:0">📥 Барабан: PDF заявок Монтажа</h3><div class="muted">Положите сюда PDF заявок, которые прислал Монтаж (можно несколько сразу). Программа найдёт PID и проверит по оперативке — есть ли УПД, поставлено / законтрактовано / отгружено — и впишет в тот же PDF контрагента, № и дату УПД и штамп ОМТС; № заявки — только в имени файла. Заявки, которые Монтаж сделал в программе, приходят сюда сами (📱, без PDF).</div>
    <label class="btn p" style="margin-top:8px">📥 Положить PDF<input type="file" id="omtf" accept="application/pdf,.pdf" multiple hidden></label><span class="muted" id="omtfs" style="margin-left:8px"></span>
    <details style="margin-top:10px"><summary><b>✍ Подпись ОМТС</b> <span class="muted">— штамп в 4 строки, как на бумаге: ${esc([omtSign().pos,omtSign().org,omtSign().obj,omtSign().fio].filter(Boolean).join(" · "))}${omtSign().img?" + подпись":""}</span></summary>
     <div class="g2x"><div><label class="f">Должность</label><input id="osp" value="${esc(omtSign().pos)}"></div><div><label class="f">Организация</label><input id="oso" value="${esc(omtSign().org)}"></div></div>
     <div class="g2x"><div><label class="f">Объект</label><input id="osb" value="${esc(omtSign().obj)}"></div><div><label class="f">ФИО</label><input id="osf" value="${esc(omtSign().fio)}"></div></div>
     <div class="row" style="margin-top:8px;gap:8px;align-items:center"><label class="btn sm">🖼 Скан подписи (картинка)<input type="file" id="osi" accept="image/png,image/jpeg" hidden></label>${omtSign().img?`<img src="${omtSign().img}" alt="подпись" style="height:36px;background:#fff;border-radius:6px;padding:2px"><button class="btn sm r" id="osx" type="button">убрать</button>`:""}<button class="btn sm p" id="oss" type="button">💾 Запомнить</button></div></details></div>
   ${L.length?`<div class="rq2bar" style="margin-top:8px"><span class="muted">${L.length} PDF</span><span class="seg"><button type="button" class="${OMT.need?"":"on"}" data-omw="all">Все ${L.length}</button><button type="button" class="${OMT.need?"on":""}" data-omw="me">Ждут тебя ${L.filter(d=>omtTodo(d).length).length}</button></span></div>`:""}
   ${L.map(d=>{const T=omtTodo(d);return `<div class="card omc ${OMT.need&&!T.length?"omhide":""}" style="margin-top:8px" data-opd="${d.id}" data-need="${T.length?1:0}"><div class="omh">
      <div class="rq2a"><span class="av" style="background:${d.status==="error"?"#dc2626":d.status==="signed"?"#2563eb":"#64748b"}" title="${d.kind==="app"?"заявка из программы — без PDF":"PDF"}">${d.kind==="app"?"📱":"PDF"}</span><div style="min-width:0"><div class="rq2t">${d.number?"№ "+esc(d.number):esc(d.name)}</div>
       <div class="rq2s">${d.number?esc(d.name)+" · ":""}${esc(d.by_name)}, ${dt(d.created)}${d.signed_at?` · <span title="${esc(d.signed_by)}">✍ подписано ${dt(d.signed_at)}</span>`:""}</div></div></div>
      <div class="rq2c">${d.status==="error"?`<span class="pill r">не прочитан</span>`:`<span class="pill g">✅ ${d.ok}</span>${d.wait?`<span class="pill y">⏳ ${d.wait}</span>`:""}${d.bad?`<span class="pill r">⛔ ${d.bad}</span>`:""}`}</div>
      <div class="rq2c">${T.map(x=>`<button type="button" class="chip ${x[2]}" data-omdo="${x[0]}">${esc(x[1])}</button>`).join("")}${d.status==="signed"?`<span class="chip b" style="cursor:default">✍ подписано</span>`:""}</div>
      <button type="button" class="rq2x" data-omm aria-label="Действия с PDF">⋯</button></div>
     ${d.status==="error"?`<div class="banner red" style="margin-top:6px">${esc(d.err)}</div><div class="row" style="margin-top:6px"><button class="btn sm r" data-opx>🗑 Убрать</button></div>`:`
     <div class="tw" style="margin-top:6px"><table class="opt"><tr><th>Вписать</th><th>PID</th><th>Наименование</th><th>Контрагент</th><th>№ УПД</th><th>Дата</th><th>Можно выдать?</th><th></th></tr>
      ${d.rows.map((x,i)=>{const E=x.edit||{},v=k=>E[k]!=null?E[k]:x[k];return `<tr data-orow="${i}"><td><input type="checkbox" data-opw ${(x.written!=null?x.written:x.st==="ok")?"checked":""} aria-label="Вписать строку"></td>
        <td><input data-opk="pid" value="${esc(x.pid_edit||x.pid)}" style="width:120px"></td><td>${esc(x.name)}</td><td><input data-opk="sup" value="${esc(v("sup"))}"></td><td><input data-opk="upd" value="${esc(v("upd"))}" style="width:140px"></td>
        <td><input data-opk="date" value="${esc(v("date"))}" style="width:100px"></td><td><span class="pill ${OPS[x.st][1]}" title="${esc(x.t)}">${OPS[x.st][0]}</span><div class="muted" style="font-size:12px">${esc(x.stage||"")}${x.edit?" · ✏ исправлено":""}</div></td>
        <td><button type="button" class="btn sm" data-opf title="Проверить в оперативке вручную">🔎 Оперативка</button></td></tr>`}).join("")}</table></div>
     <div class="row" style="margin-top:8px;gap:6px;flex-wrap:wrap;align-items:flex-end"><div ${d.kind==="app"?"hidden":""}><label class="f">№ заявки (для названия файла)</label><input data-opn value="${esc(d.number)}" style="width:170px"></div>
      <button class="btn g" data-opg>${d.kind==="app"?"✍ Вписать в заявку и подписать":"✍ Вписать и подписать"}</button>${d.has_out?`<button class="btn p" data-opo>⬇ PDF с подписью</button>`:""}${d.kind==="app"&&d.status==="signed"?`<button class="btn p" data-opp>🖨 Печать заявки с подписью</button>`:""}<button class="btn sm" data-opr title="Если оперативку обновили">🔄 Проверить заново</button>
      ${d.kind==="app"?"":`<button class="btn sm" data-opi>Исходный PDF</button>`}<button class="btn sm r" data-opx>🗑</button></div>`}</div>`}).join("")}`;
  $("#oss").onclick=()=>{omtSignSave({pos:$("#osp").value.trim(),org:$("#oso").value.trim(),obj:$("#osb").value.trim(),fio:$("#osf").value.trim()});toast("Подпись запомнена на этом устройстве","ok");omtPdf()};
  {const x=$("#osx");if(x)x.onclick=()=>{omtSignSave({img:""});omtPdf()}}
  $("#osi").onchange=async()=>{const f=$("#osi").files[0];if(!f)return;const bmp=await createImageBitmap(f);const k=Math.min(1,600/bmp.width);const cv=document.createElement("canvas");cv.width=Math.round(bmp.width*k);cv.height=Math.round(bmp.height*k);
    const g=cv.getContext("2d");g.drawImage(bmp,0,0,cv.width,cv.height);const D=g.getImageData(0,0,cv.width,cv.height);for(let i=0;i<D.data.length;i+=4){const m=(D.data[i]+D.data[i+1]+D.data[i+2])/3;if(m>200)D.data[i+3]=0}g.putImageData(D,0,0);   // белый фон — прозрачный
    omtSignSave({img:cv.toDataURL("image/png")});toast("Скан подписи сохранён","ok");omtPdf()};
  $("#omtf").onchange=async()=>{const fs=[...$("#omtf").files];if(!fs.length)return;$("#omtfs").textContent="Проверяю "+fs.length+" PDF…";
    try{const fd=new FormData();fs.forEach(f=>fd.append("f",f,f.name));const j=await api("POST","/api/vs/omts/pdf/upload",fd,true);
      const e=j.items.filter(x=>x.status==="error");toast(`Проверено PDF: ${j.items.length}`+(e.length?` · не прочитано: ${e.length}`:""),e.length?"err":"ok")}catch(er){toast(er.message,"err")}await omtPdf()};
  box.querySelectorAll("[data-omw]").forEach(x=>x.onclick=()=>{OMT.need=x.dataset.omw==="me";box.querySelectorAll("[data-omw]").forEach(y=>y.classList.toggle("on",y===x));box.querySelectorAll(".omc").forEach(c=>c.classList.toggle("omhide",OMT.need&&c.dataset.need==="0"))});
  box.querySelectorAll("[data-opd]").forEach(c=>{const id=c.dataset.opd,d=L.find(x=>x.id===id);const q=s=>c.querySelector(s);
    c.querySelectorAll("[data-omdo]").forEach(b=>b.onclick=()=>{const k=b.dataset.omdo;const t=k==="sign"?q("[data-opg]"):k==="out"?q("[data-opo]"):k==="del"?q("[data-opx]"):k==="recheck"?q("[data-opr]"):null;
      if(k==="wait"){const tr=[...c.querySelectorAll("[data-orow]")].find(tr=>d.rows[+tr.dataset.orow].st==="wait");if(tr){tr.scrollIntoView({block:"center"});tr.classList.add("flash");setTimeout(()=>tr.classList.remove("flash"),2500)}return}
      if(t)t.click()});
    {const m=q("[data-omm]");if(m)m.onclick=()=>popMenu(m,[d.status!=="error"?["recheck","🔄 Проверить заново по оперативке"]:null,d.kind==="app"?["print","🖨 Печать заявки"]:["src","📄 Исходный PDF"],d.has_out?["out","⬇ PDF с подписью"]:null,["del","🗑 Убрать из барабана"]].filter(Boolean),k=>{
      if(k==="print")return act(null,()=>omtPrintApp(d.request));
      const t=k==="recheck"?q("[data-opr]"):k==="src"?q("button[data-opi]"):k==="out"?q("[data-opo]"):q("[data-opx]");if(t)t.click()})}
    c.querySelectorAll("[data-opf]").forEach(bt=>bt.onclick=()=>{const tr=bt.closest("[data-orow]");omtOperPick(tr.querySelector('[data-opk="pid"]').value||d.rows[+tr.dataset.orow].name,x=>{
      tr.querySelector('[data-opk="pid"]').value=x.pid;tr.querySelector('[data-opk="sup"]').value=x.sup;tr.querySelector('[data-opk="upd"]').value=x.upd;tr.querySelector('[data-opk="date"]').value=x.date;tr.querySelector("[data-opw]").checked=true})});
    if(q("[data-opg]"))q("[data-opg]").onclick=e=>act(e.target,async()=>{const sg=omtSign();
      const rows=[...c.querySelectorAll("[data-orow]")].map(tr=>({write:tr.querySelector("[data-opw]").checked,pid:tr.querySelector('[data-opk="pid"]').value.trim(),sup:tr.querySelector('[data-opk="sup"]').value,upd:tr.querySelector('[data-opk="upd"]').value,date:tr.querySelector('[data-opk="date"]').value}));
      const r=await api("POST","/api/vs/omts/pdf/fill",{id,number:q("[data-opn]").value,rows,sign:{pos:sg.pos,org:sg.org,obj:sg.obj,fio:sg.fio},sign_img:sg.img||""});
      if(d.kind==="app"){await omtPdf();toast("Вписано в заявку № "+(r.number||"")+" и согласовано ОМТС — склад видит сразу","ok");return}   // 1.9.75: без PDF
      await omtPdfDl(id,"out",(r.number||d.name.replace(/\.pdf$/i,""))+"_OMTS.pdf");await omtPdf()},d.kind==="app"?"":"Вписано и подписано — PDF сохранён");
    if(q("[data-opp]"))q("[data-opp]").onclick=e=>act(e.target,()=>omtPrintApp(d.request));
    if(q("[data-opo]"))q("[data-opo]").onclick=e=>act(e.target,()=>omtPdfDl(id,"out",(d.number||d.name.replace(/\.pdf$/i,""))+"_OMTS.pdf"));
    if(q("[data-opr]"))q("[data-opr]").onclick=e=>act(e.target,async()=>{await api("POST","/api/vs/omts/pdf/recheck",{id});await omtPdf()},"Проверено по оперативке");
    if(q("button[data-opi]"))q("button[data-opi]").onclick=e=>act(e.target,()=>omtPdfDl(id,"file",d.name));
    if(q("[data-opx]"))q("[data-opx]").onclick=e=>{if(!confirm("Убрать PDF «"+d.name+"» из барабана?"))return;act(e.target,async()=>{await api("POST","/api/vs/omts/pdf/delete",{id});await omtPdf()},"Убрано")}})}
