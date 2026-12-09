/* VELESSTROY — часть программы «Отчёт дня» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
const GAPT={open:["Не закрыта",""],close_nophoto:["Закрыта без фото","r"],debt:["Нет подписей","v"],ship_nophoto:["Отгрузка без фото","r"],ship_steps:["Этапы не отмечены","y"],ship_open:["Отгрузка не завершена","y"],uchet:["Учёт не завершён","b"],note:["Заметка не выполнена","gr"]};
const ACTRU=a=>({request_create:"Заявка создана",request_issue:"Выдача",request_close:"Заявка закрыта",request_reopen:"Открыта повторно",request_cancel:"Аннулирована",request_sign:"Подпись",request_update:"Изменение заявки",
  request_note:"Заметка",request_note_done:"Заметка выполнена",request_uchet:"Учёт",request_file_delete:"Удалено фото",shipment_prepare:"Отгрузка создана",shipment_send:"Отгрузка отправлена",shipment_deliver:"Доставлено",
  shipment_cancel:"Отгрузка отменена",shipment_step:"Этап отгрузки",receipt_complete:"Приёмка завершена",receipt_update:"Приёмка",receipt_delete:"🗑 Приёмка удалена",override:"⚠ Обход запрета",share_create:"Ссылка получателю",share_revoke:"Ссылка отключена",
  reserve:"Бронь техники",mpz_import:"Загружены остатки МПЗ",archive_import:"Загружен архив"})[a]||a;
const REP={day:null,data:null};
async function vReport(_id,changed){if(changed&&$("#repb"))return; // отчёт — снимок; обновить: выбрать день заново
  const today=new Date(Date.now()+180*60000).toISOString().slice(0,10);REP.day=REP.day||today;
  $("#main").innerHTML=`<h1>Отчёт за день</h1><div class="card noprint"><div class="row" style="align-items:flex-end">
   <div><label class="f" for="repd">День</label><input type="date" id="repd" value="${REP.day}" max="${today}"></div>
   <button class="btn sm" id="repprev">← вчера</button>${REP.day<today?`<button class="btn sm" id="repnext">завтра →</button>`:""}
   <span class="grow"></span><button class="btn sm" id="reptx">📋 Текст для Telegram</button><button class="btn sm" id="repxl">⬇ Excel</button></div></div><div id="repb"><div class="card empty">Собираю отчёт…</div></div>`;
  const sh=d=>{const x=new Date(REP.day+"T12:00:00Z");x.setUTCDate(x.getUTCDate()+d);REP.day=x.toISOString().slice(0,10);vReport()};
  $("#repd").onchange=e=>{REP.day=e.target.value||today;vReport()};$("#repprev").onclick=()=>sh(-1);const nx=$("#repnext");if(nx)nx.onclick=()=>sh(1);
  try{const j=await api("GET","/api/vs/report/day?date="+REP.day);if(S.route!=="report")return;REP.data=j;const c=j.counts;
    const crit=j.gaps.filter(g=>g.sev===2).length;const rl=r=>r?`<a href="#/request/${r.id}">№ ${esc(r.number)}</a>${r.object?` <span class="muted">${esc(r.object)}</span>`:""}`:"—";
    const by={};j.gaps.forEach(g=>(by[g.type]=by[g.type]||[]).push(g));
    $("#repb").innerHTML=`<div class="grid">
      <div class="kpi g"><div class="n">${c.total}</div><div class="t">Действий за день</div></div>
      <div class="kpi"><div class="n">${c.created} / ${c.closed}</div><div class="t">Заявок создано / закрыто</div></div>
      <div class="kpi"><div class="n">${c.issued}</div><div class="t">Выдач материала</div></div>
      <div class="kpi"><div class="n">${c.sent} / ${c.delivered}</div><div class="t">Отгрузок отправлено / доставлено</div></div>
      <div class="kpi ${crit?"r":"g"}"><div class="n">${j.gaps.length}</div><div class="t">Пропусков${crit?`, из них важных: ${crit}`:""}</div></div></div>
     <h2>Пропуски</h2>${j.gaps.length?`<div class="card"><div class="row" style="gap:6px;margin-bottom:8px">${Object.keys(by).map(t=>`<span class="pill ${GAPT[t][1]}">${GAPT[t][0]} · ${by[t].length}</span>`).join(" ")}</div>
      <div class="tw"><table id="repgaps"><tr><th></th><th>Что</th><th>Заявка</th><th>Подробно</th></tr>${j.gaps.map(g=>`<tr class="${g.sev===2?"gap2":""}"><td>${g.sev===2?"🔴":g.sev===1?"🟡":"⚪"}</td><td><span class="pill ${GAPT[g.type][1]}">${GAPT[g.type][0]}</span></td><td style="white-space:nowrap">${rl(g.request)}</td><td>${esc(g.text)}</td></tr>`).join("")}</table></div></div>`:`<div class="card empty">Пропусков нет 👍</div>`}
     <h2>Сделано за ${REP.day.split("-").reverse().join(".")}</h2><div class="card">${j.done.length?`<div class="tw"><table id="repdone"><tr><th>Время</th><th>Кто</th><th>Действие</th><th>Заявка</th><th>Подробно</th></tr>${j.done.map(d=>`<tr><td>${dt(d.at).slice(-5)}</td><td>${esc(d.user)}</td><td>${esc(ACTRU(d.action))}</td><td style="white-space:nowrap">${d.request?rl(d.request):""}</td><td>${esc(d.summary)}</td></tr>`).join("")}</table></div>`:`<div class="empty">За этот день действий нет</div>`}</div>`;
  }catch(e){const b=$("#repb");if(b)b.innerHTML=`<div class="banner red">${esc(e.message)}</div>`}
  $("#repxl").onclick=()=>{if(REP.data)reportExcel(REP.data)};
  $("#reptx").onclick=()=>{const j=REP.data;if(!j)return;const c=j.counts;const by={};j.gaps.forEach(g=>(by[g.type]=by[g.type]||[]).push(g));
    const t=[`📊 ОТЧЁТ ЗА ${j.day.split("-").reverse().join(".")} — ВЕЛЕССТРОЙ`,`Действий: ${c.total} · заявок создано ${c.created}, закрыто ${c.closed} · выдач ${c.issued} · отгрузок отправлено ${c.sent}, доставлено ${c.delivered}`,
      j.gaps.length?`\n⚠ ПРОПУСКИ (${j.gaps.length}):`:"\n✅ Пропусков нет"].concat(Object.keys(by).map(k=>`\n${GAPT[k][0]} — ${by[k].length}:\n`+by[k].slice(0,15).map(g=>`• ${g.request?"№ "+g.request.number+": ":""}${g.text}`).join("\n")+(by[k].length>15?`\n… ещё ${by[k].length-15}`:""))).join("\n");
    copyText(t)};
}
function reportExcel(j){
  const D=j.day.split("-").reverse().join(".");const S2={r:XS.sR,y:XS.sY,v:XS.sV,b:XS.sB,gr:XS.sGr,"":XS.sO};
  const r1=[[{v:"ОТЧЁТ ЗА ДЕНЬ "+D+" — ПРОПУСКИ",s:XS.title}],[{v:"Сформировано "+new Date().toLocaleString("ru-RU")+" · пропусков: "+j.gaps.length,s:XS.sub}],[],["Важность","Что","Заявка №","Объект","Подробно"].map(v=>({v,s:XS.head}))];
  j.gaps.forEach(g=>r1.push([{v:g.sev===2?"ВАЖНО":g.sev===1?"внимание":"инфо",s:g.sev===2?XS.sR:g.sev===1?XS.sY:XS.sGr},{v:GAPT[g.type][0],s:S2[GAPT[g.type][1]]},{v:g.request?g.request.number:"",s:XS.txt},{v:g.request?g.request.object:"",s:XS.txt},{v:g.text,s:XS.txt}]));
  const c=j.counts;const r2=[[{v:"ОТЧЁТ ЗА ДЕНЬ "+D+" — СДЕЛАНО",s:XS.title}],[{v:`Действий: ${c.total} · заявок создано ${c.created}, закрыто ${c.closed} · выдач ${c.issued} · отгрузок отправлено ${c.sent}, доставлено ${c.delivered} · подписей ${c.signed} · этапов ${c.steps}`,s:XS.sub}],[],
    ["Время","Кто","Действие","Заявка №","Подробно"].map(v=>({v,s:XS.head}))];
  j.done.forEach(d=>r2.push([{v:dt(d.at).slice(-5),s:XS.txt},{v:d.user,s:XS.txt},{v:ACTRU(d.action),s:d.action==="override"?XS.sO:XS.txt},{v:d.request?d.request.number:"",s:XS.txt},{v:d.summary,s:XS.txt}]));
  saveBlob(xlsxBlob([{name:"Пропуски",cols:[11,22,11,22,80],rows:r1,freeze:4,merges:["A1:E1","A2:E2"],filter:"A4:E"+Math.max(4,r1.length)},{name:"Сделано",cols:[8,20,22,11,90],rows:r2,freeze:4,merges:["A1:E1","A2:E2"],filter:"A4:E"+Math.max(4,r2.length)}]),"Otchet_za_den_"+j.day+".xlsx");
}
