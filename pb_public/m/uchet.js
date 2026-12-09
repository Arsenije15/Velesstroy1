/* VELESSTROY — часть программы «Учёт» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
const UC={box:[],missing:[]};
const UCS={ready:["можно передать","g"],in_uchet:["уже в учёте — войдёт в реестр","b"],in_reg:["уже в реестре","gr"],open:["открыта — сначала закрыть","r"],cancelled:["аннулирована","gr"]};
async function vUchet(){if(!dshOk()){location.hash="#/home";return}
  $("#main").innerHTML=`<h1>📗 Папка «Учёт»</h1><div class="muted" style="margin:-6px 0 10px">Добавьте сколько угодно заявок — номерами или галочками из закрытых. «Передать в учёт» — все сразу, и готов реестр: PDF и Excel с подписями «Передал (склад)» / «Принял (учёт)».</div>
   <div id="ucdraft" style="margin-bottom:10px"></div>
   <div class="card"><label class="f" for="ucn">Номера заявок (через запятую, пробел или с новой строки)</label><textarea id="ucn" rows="2" placeholder="например: 7015, 7016, 455-АР"></textarea>
    <div class="row" style="margin-top:8px;gap:6px;flex-wrap:wrap"><button class="btn p" id="ucadd">＋ Добавить в папку</button><button class="btn" id="ucpick">☑ Выбрать из закрытых</button><button class="btn" id="ucclr">Очистить папку</button></div>
    <div id="ucmiss"></div></div>
   <div class="card" style="margin-top:10px"><h3 style="margin-top:0">В папке: <span id="ucn2">0</span></h3><div id="ucbox"></div>
    <div class="row" style="margin-top:10px">${can.write()?`<button class="btn g grow" id="ucgo">📗 ПЕРЕДАТЬ В УЧЁТ И СДЕЛАТЬ РЕЕСТР</button>`:""}</div></div>
   <h3>История реестров</h3><div id="uchist"><div class="muted">Загрузка…</div></div>`;
  const add=async(nums,ids)=>{const j=await api("POST","/api/vs/uchet/check",{numbers:nums||[],ids:ids||[]});j.items.forEach(x=>{if(!UC.box.some(y=>y.id===x.id))UC.box.push(x)});UC.missing=j.missing||[];ucPaint()};
  $("#ucadd").onclick=e=>act(e.target,async()=>{const n=$("#ucn").value.split(/[\s,;]+/).map(x=>x.trim()).filter(Boolean);if(!n.length)throw new Error("Впишите номера заявок");await add(n);$("#ucn").value=""});
  $("#ucclr").onclick=()=>{UC.box=[];UC.missing=[];ucPaint()};
  $("#ucpick").onclick=e=>act(e.target,async()=>{const L=(await api("GET","/api/vs/uchet/ready")).items||[];
    modal(`<h3>Закрытые, ещё не в учёте (${L.length})</h3>${L.length?`<label class="btn sm"><input type="checkbox" id="ucall"> Все</label><div style="max-height:55vh;overflow:auto;margin-top:6px">${L.map(x=>`<label class="row" style="gap:8px;padding:6px 0;border-bottom:1px solid var(--line)"><input type="checkbox" data-ucp="${x.id}" ${UC.box.some(y=>y.id===x.id)?"checked":""}>
      <span class="grow"><b>№ ${esc(x.number)}</b> · ${esc(x.object||"")} · ${esc(x.recipient||"")}<br><span class="muted">закрыта ${dt(x.closed_at)}</span></span></label>`).join("")}</div>`:`<div class="muted">Нет закрытых заявок, которые ещё не переданы в учёт.</div>`}
     <div class="row" style="margin-top:12px"><button class="btn p grow" id="mok">Добавить отмеченные</button><button class="btn" data-close>Отмена</button></div>`,
    mb=>{const a=$("#ucall",mb);if(a)a.onchange=()=>mb.querySelectorAll("[data-ucp]").forEach(c=>c.checked=a.checked);
      $("#mok",mb).onclick=ev=>act(ev.target,async()=>{const ids=[...mb.querySelectorAll("[data-ucp]:checked")].map(c=>c.dataset.ucp);closeModal();if(ids.length)await add([],ids)})})});
  {const g=$("#ucgo");if(g)g.onclick=e=>act(e.target,async()=>{const ok=UC.box.filter(x=>x.state==="ready"||x.state==="in_uchet");
    if(!ok.length)throw new Error("В папке нет заявок, которые можно передать (нужны закрытые).");
    const bad=UC.box.filter(x=>!(x.state==="ready"||x.state==="in_uchet"));
    if(bad.length&&!confirm(`Не войдут в реестр (${bad.length}): ${bad.map(x=>"№ "+x.number+" — "+UCS[x.state][0]).join("; ")}.\nПередать остальные ${ok.length}?`))return;
    const r=await api("POST","/api/vs/uchet/reg",{ids:ok.map(x=>x.id)});UC.box=UC.box.filter(x=>!ok.includes(x));ucPaint();await ucHist();ucDone(r)},"Передано в учёт")}
  ucPaint();ucDraft(add);await ucHist()}
async function ucDraft(add){const box=$("#ucdraft");if(!box)return;let j;try{j=await api("GET","/api/vs/uchet/draft")}catch(_){return}if(!$("#ucdraft"))return;const d=j.draft;
  box.innerHTML=d&&!d.used&&(d.ids||[]).length?`<div class="banner yellow" style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><span class="grow">📋 <b>Черновик реестра</b> (${esc(dt(d.at))}${d.why?" · "+esc(d.why):""}): закрытых заявок не в учёте — <b>${d.ids.length}</b><br><span class="muted">${esc((d.numbers||[]).slice(0,12).join(", "))}${d.numbers.length>12?" …":""}</span></span>
     ${can.write()?`<button class="btn p" id="ucdu">＋ Положить в папку</button>`:""}</div>`
   :`<div class="muted">📋 Черновик реестра собирается сам: <b>${esc(j.when)}</b>${j.on?"":" — выключено"}${d&&d.used?` · последний положен в папку${d.used_by?" ("+esc(d.used_by)+")":""}`:""}. ${can.write()?`<button class="btn sm" id="ucdm">🔄 Собрать сейчас</button>`:""} <button class="btn sm" id="ucdc">⚙</button></div>`;
  {const u=$("#ucdu");if(u)u.onclick=e=>act(e.target,async()=>{await add([],d.ids);await api("POST","/api/vs/uchet/draft",{use:true});ucDraft(add)},"Черновик в папке — проверьте и нажмите «Передать в учёт»")}
  {const m=$("#ucdm");if(m)m.onclick=e=>act(e.target,async()=>{await api("POST","/api/vs/uchet/draft",{});await ucDraft(add)},"Черновик собран")}
  {const c=$("#ucdc");if(c)c.onclick=()=>autoCfg(()=>ucDraft(add))}}
function ucPaint(){const b=$("#ucbox");if(!b)return;$("#ucn2").textContent=UC.box.length;
  $("#ucmiss").innerHTML=UC.missing.length?`<div class="banner yellow" style="margin-top:8px">Не найдены: ${UC.missing.map(esc).join(", ")}</div>`:"";
  b.innerHTML=UC.box.length?UC.box.map((x,i)=>`<div class="row" style="gap:8px;padding:7px 0;border-bottom:1px solid var(--line);align-items:center"><span class="grow" style="flex:1"><b>№ ${esc(x.number)}</b> · ${esc(x.object||"")} · ${esc(x.recipient||"")}
     <br><span class="muted">${x.closed_at?"закрыта "+dt(x.closed_at):"не закрыта"}${x.reg?" · реестр № "+x.reg:""}</span></span><span class="pill ${UCS[x.state][1]}">${UCS[x.state][0]}</span>
     ${x.state==="open"?`<a class="btn sm" href="#/request/${x.id}">Закрыть и добавить →</a>`:""}<button class="btn sm" data-ucx="${i}" aria-label="Убрать из папки">✕</button></div>`).join("")
   :`<div class="muted">Папка пуста.</div>`;
  b.querySelectorAll("[data-ucx]").forEach(x=>x.onclick=()=>{UC.box.splice(+x.dataset.ucx,1);ucPaint()})}
async function ucHist(){const h=$("#uchist");if(!h)return;let L=[];try{L=(await api("GET","/api/vs/uchet/regs")).items||[]}catch(e){h.innerHTML=`<div class="banner red">${esc(e.message)}</div>`;return}
  h.innerHTML=L.length?`<div class="tw"><table><tr><th>Реестр №</th><th>Дата</th><th>Передал</th><th>Заявок</th><th>Позиций</th><th>Заявки</th><th></th></tr>${L.map(g=>`<tr><td><b>${g.no}</b></td><td>${dt(g.created)}</td><td>${esc(g.by_name)}</td><td class="r">${g.n_req}</td><td class="r">${g.n_items}</td>
    <td style="max-width:420px">${esc(g.numbers.join(", "))}</td><td style="white-space:nowrap"><button class="btn sm" data-ucpdf="${g.id}">🖨 PDF</button> <button class="btn sm" data-ucxl="${g.id}">⬇ Excel</button></td></tr>`).join("")}</table></div>`:`<div class="muted">Реестров пока нет.</div>`;
  h.querySelectorAll("[data-ucpdf]").forEach(b=>b.onclick=e=>act(e.target,async()=>ucPdf(await api("GET","/api/vs/uchet/reg/"+b.dataset.ucpdf))));
  h.querySelectorAll("[data-ucxl]").forEach(b=>b.onclick=e=>act(e.target,async()=>ucExcel(await api("GET","/api/vs/uchet/reg/"+b.dataset.ucxl)),"Excel сохранён"))}
function ucDone(r){modal(`<h3>✅ Реестр № ${r.no} — передано в учёт</h3><div>Заявок: <b>${r.n_req}</b>, позиций: <b>${r.n_items}</b></div>
   <div class="row" style="margin-top:14px;gap:6px"><button class="btn p grow" id="ucp">🖨 PDF (печать)</button><button class="btn grow" id="ucx">⬇ Excel</button><button class="btn" data-close>Готово</button></div>`,
  mb=>{$("#ucp",mb).onclick=()=>ucPdf(r);$("#ucx",mb).onclick=e=>act(e.target,async()=>ucExcel(r),"Excel сохранён")})}
const ucRows=r=>{const R=[];r.snap.forEach(q=>q.items.forEach(it=>R.push({q,it})));return R};
function ucPdf(r){const R=ucRows(r),day=dmy((r.created||"").slice(0,10));
  const html=`<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8"><title>Реестр в учёт № ${r.no}</title><style>@page{size:A4 landscape;margin:10mm}body{font-family:Arial,sans-serif;font-size:10pt;color:#000}
   h1{font-size:15pt;margin:0 0 4px}table{width:100%;border-collapse:collapse}th,td{border:1px solid #000;padding:3px 5px;vertical-align:top}th{background:#1c2430;color:#fff;font-size:9pt}tr.q td{background:#e8eef7;font-weight:bold}
   td.n{text-align:right;white-space:nowrap}.sg{display:flex;gap:40px;margin-top:22px}.sg div{flex:1}.ln{border-bottom:1px solid #000;height:22px;margin:4px 0}.m{color:#444;font-size:9pt}</style></head><body>
   <h1>РЕЕСТР № ${r.no} — заявки, переданные в учёт</h1><div class="m">ВЕЛЕССТРОЙ склад · от ${esc(day)} · заявок: ${r.n_req}, позиций: ${r.n_items} · сформировал: ${esc(r.by_name)}</div><br>
   <table><tr><th>№</th><th>Заявка №</th><th>Закрыта</th><th>Объект</th><th>Получатель</th><th>Материал</th><th>Ед.</th><th>Выдано</th><th>Факт: ед.</th><th>Факт: кол-во</th><th>Расходный документ</th><th>Ном. №</th><th>Наименование в МПЗ</th></tr>
   ${r.snap.map(q=>`<tr class="q"><td colspan="13">Заявка № ${esc(q.number)} · ${esc(q.object||"")} · ${esc(q.recipient||"")} · закрыта ${esc(dt(q.closed_at))}</td></tr>`+q.items.map((it,i)=>`<tr><td class="n">${i+1}</td><td>${esc(q.number)}</td><td>${esc(dmy(String(q.closed_at||"").slice(0,10)))}</td><td>${esc(q.object||"")}</td><td>${esc(q.recipient||"")}</td>
     <td>${esc(it.material)}</td><td>${esc(it.unit)}</td><td class="n">${fmtQ(it.issued)}</td><td>${esc(it.fact_unit)}</td><td class="n">${esc(it.fact_qty)}</td><td>${esc(it.issue_doc)}</td><td>${esc(it.mpz_code||"")}</td><td>${esc(it.mpz_name||"")}</td></tr>`).join("")).join("")}</table>
   <div class="sg"><div><b>Передал (склад)</b><div class="ln"></div><div class="m">подпись / ФИО / дата</div></div><div><b>Принял (учёт)</b><div class="ln"></div><div class="m">подпись / ФИО / дата</div></div></div></body></html>`;
  const f=document.createElement("iframe");f.style.cssText="position:fixed;right:0;bottom:0;width:0;height:0;border:0";document.body.appendChild(f);
  f.contentDocument.open();f.contentDocument.write(html);f.contentDocument.close();window.__ucPdf=html;
  setTimeout(()=>{try{f.contentWindow.focus();f.contentWindow.print()}catch(_){}setTimeout(()=>f.remove(),60000)},300)}
function ucExcel(r){const T=XS.txt,H=v=>({v,s:XS.head}),R=ucRows(r),day=dmy((r.created||"").slice(0,10));
  const rows=[[{v:"РЕЕСТР № "+r.no+" — ЗАЯВКИ, ПЕРЕДАННЫЕ В УЧЁТ",s:XS.title}],[{v:"ВЕЛЕССТРОЙ склад · от "+day+" · заявок: "+r.n_req+", позиций: "+r.n_items+" · сформировал: "+r.by_name,s:T}],[],
    ["№","Заявка №","Закрыта","Объект","Получатель","Материал","Ед.","Выдано","Факт: ед.","Факт: кол-во","Расходный документ","Ном. №","Наименование в МПЗ"].map(H)];
  let n=0;r.snap.forEach(q=>{rows.push([{v:"Заявка № "+q.number+" · "+(q.object||"")+" · "+(q.recipient||""),s:XS.sB}].concat(Array(12).fill({v:"",s:XS.sB})));
    q.items.forEach((it,i)=>{n++;rows.push([{v:i+1,s:XS.num},{v:q.number,s:T},q.closed_at?{v:xDate(q.closed_at),s:XS.dt}:{v:"",s:T},{v:q.object||"",s:T},{v:q.recipient||"",s:T},{v:it.material,s:T},{v:it.unit,s:T},{v:num(it.issued),s:XS.num},{v:it.fact_unit,s:T},{v:it.fact_qty,s:T},{v:it.issue_doc,s:T},{v:it.mpz_code||"",s:it.mpz_code?XS.sG:T},{v:it.mpz_name||"",s:T}])})});
  rows.push([],[],[{v:"Передал (склад): ______________________  /  ______________________  /  «___» __________ 20__",s:XS.lbl}],[],[{v:"Принял (учёт):    ______________________  /  ______________________  /  «___» __________ 20__",s:XS.lbl}]);
  const q2=[[{v:"ЗАЯВКИ В РЕЕСТРЕ № "+r.no,s:XS.title}],[],["Заявка №","Объект","Получатель","Закрыта","Передана в учёт","Позиций"].map(H)];
  r.snap.forEach(q=>q2.push([{v:q.number,s:T},{v:q.object||"",s:T},{v:q.recipient||"",s:T},q.closed_at?{v:xDate(q.closed_at),s:XS.dt}:{v:"",s:T},q.uchet_at?{v:xDate(q.uchet_at),s:XS.dt}:{v:"",s:T},{v:q.items.length,s:XS.num}]));
  saveBlob(xlsxBlob([{name:"Реестр",cols:[5,12,17,26,22,52,7,10,9,11,24,14,44],rows,merges:["A1:M1","A2:M2"],freeze:4},{name:"Заявки",cols:[12,30,26,17,17,10],rows:q2,merges:["A1:F1"],freeze:3}]),"Reestr_v_uchet_"+r.no+"_"+(r.created||"").slice(0,10)+".xlsx")}
