/* VELESSTROY — часть программы «История операций» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
async function vHistory(){
  $("#main").innerHTML=`<h1>История операций</h1>
  <div class="tabs"><span class="tab ${H.tab==="receipts"?"on":""}" data-t="receipts">Приёмки</span><span class="tab ${H.tab==="log"?"on":""}" data-t="log">Журнал действий</span><span class="tab ${H.tab==="ovr"?"on":""}" data-t="ovr" style="${H.tab==="ovr"?"background:var(--o);border-color:var(--o)":"color:var(--o);border-color:var(--o)"}">⚠ Обходы запретов</span></div>
  <div class="card noprint"><div class="row">
   <div class="grow"><label class="f">${H.tab==="receipts"?"Номер УПД":"Поиск по тексту"}</label><input id="hq" value="${esc(H.q)}"></div>
   ${H.tab==="receipts"?`<div class="grow"><label class="f">Поставщик</label><input id="hs" value="${esc(H.sup)}"></div>`:""}
   <div class="grow"><label class="f">С даты</label><input id="hf" type="date" value="${H.from}"></div>
   <div class="grow"><label class="f">По дату</label><input id="ht" type="date" value="${H.to}"></div></div>
   <div style="height:10px"></div><button class="btn p" id="hb">НАЙТИ</button></div>
  <div id="hr" class="card"><div class="empty">Загрузка…</div></div>`;
  document.querySelectorAll("[data-t]").forEach(t=>t.onclick=()=>{H.tab=t.dataset.t;H.page=1;H.q="";H.sup="";vHistory()});
  $("#hb").onclick=()=>{H.q=$("#hq").value.trim();H.sup=$("#hs")?$("#hs").value.trim():"";H.from=$("#hf").value;H.to=$("#ht").value;H.page=1;vHistory()};
  const f=[];const qq=s=>s.replace(/["\\]/g,"");
  if(H.from)f.push(`created>="${new Date(H.from+"T00:00").toISOString().replace("T"," ")}"`);
  if(H.to)f.push(`created<"${new Date(new Date(H.to+"T00:00").getTime()+86400000).toISOString().replace("T"," ")}"`);
  try{
    if(H.tab==="receipts"){
      if(H.q)f.push(`upd_number~"${qq(H.q)}"`);if(H.sup)f.push("("+wfil(H.sup)+")");
      const j=await api("GET","/api/collections/receipts/records?"+new URLSearchParams({page:H.page,perPage:50,sort:"-created",filter:f.join("&&")}));
      if(!$("#hr"))return;$("#hr").innerHTML=j.items.length?`<div class="tw"><table><tr><th>Дата</th><th>УПД</th><th>Поставщик</th><th>Кладовщик</th><th>Итог</th></tr>
       ${j.items.map(x=>{const s=T.rst[x.status]||[x.status,"gr"];return `<tr style="cursor:pointer" onclick="location.hash='#/receipt/${x.id}'"><td>${dt(x.created)}</td><td><b>${esc(x.upd_number)}</b></td><td>${esc(x.supplier)}</td><td>${esc(uname(x.storekeeper))}</td><td><span class="pill ${s[1]}">${s[0]}</span></td></tr>`}).join("")}</table></div>${pager(j)}`:`<div class="empty">Ничего не найдено</div>`;
    }else{
      if(H.q)f.push("("+wfil(H.q)+")");
      if(H.tab==="ovr")f.push(`action="override"`);
      const j=await api("GET","/api/collections/activity_log/records?"+new URLSearchParams({page:H.page,perPage:100,sort:"-created",filter:f.join("&&")}));
      if(!$("#hr"))return;$("#hr").innerHTML=j.items.length?`<div class="tw"><table><tr><th>Время</th><th>Кто</th><th>Действие</th></tr>
       ${j.items.map(x=>`<tr ${x.action==="override"?'class="ovr"':""}><td style="white-space:nowrap">${dt(x.created)}</td><td>${esc(x.user_name)}</td><td>${(x.entity==="receipts"||x.entity==="requests")&&x.entity_id?`<a href="#/${x.entity==="receipts"?"receipt":"request"}/${x.entity_id}">${esc(x.summary)}</a>`:esc(x.summary)}
        ${x.action==="update"&&x.details&&typeof x.details==="object"?`<div class="muted">${Object.keys(x.details).map(k=>esc(k)+": «"+esc(x.details[k]["было"])+"» → «"+esc(x.details[k]["стало"])+"»").join("; ")}</div>`:""}</td></tr>`).join("")}</table></div>${pager(j)}`:`<div class="empty">Записей нет</div>`;
    }
    document.querySelectorAll("[data-pg]").forEach(b=>b.onclick=()=>{H.page=+b.dataset.pg;vHistory()});
  }catch(e){if($("#hr"))$("#hr").innerHTML=`<div class="banner red">${esc(e.message)}</div>`}
}
