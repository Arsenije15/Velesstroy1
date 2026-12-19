/* VELESSTROY — часть программы 1.9.124: «📨 Замечания» — сообщения Арсению от СКК / склада (со страницы «УПД → ЖВК»).
   Грузится из index.html, только когда раздел открывают. S, api, $, esc, act, toast, fileToken, dt — из index.html. */
const FBK={tab:"open"};
const fbOk=()=>!!S.user&&!S.user.scope&&["admin","manager"].includes(S.user.role);
async function vFeedback(){if(!fbOk())return vHome();
  const flt=FBK.tab==="open"?"done=false":FBK.tab==="done"?"done=true":"";
  let L=[];try{const j=await api("GET",`/api/collections/feedback/records?perPage=200&skipTotal=1&sort=-created${flt?"&filter="+encodeURIComponent(flt):""}`);L=j.items||[]}catch(e){toast(e.message,"err")}
  const ft=L.some(x=>(x.files||[]).length)?await fileToken().catch(()=>""):"";
  const isV=f=>/\.(mp4|mov|webm|m4v|avi|3gp|mkv)$/i.test(f);
  const med=x=>(x.files||[]).map(f=>{const u=`/api/files/feedback/${x.id}/${encodeURIComponent(f)}?token=${ft}`;
    return isV(f)?`<video src="${u}" controls preload="metadata" style="max-width:100%;max-height:320px;border-radius:8px;margin:6px 6px 0 0"></video>`
      :`<a href="${u}" target="_blank" rel="noopener"><img src="${u}&thumb=300x300" alt="скриншот" loading="lazy" style="width:120px;height:120px;object-fit:cover;border-radius:8px;margin:6px 6px 0 0"></a>`}).join("");
  $("#main").innerHTML=`<h1>📨 Замечания и предложения</h1><div class="muted" style="margin:-6px 0 10px">Пишут СКК и склад со страницы «🧾 УПД → ЖВК» (иконка 💬). Видео хранится 90 дней, текст и скриншоты — всегда. Попадают и в «📤 Для Claude».</div>
   <div class="tabs" style="margin-bottom:10px">${[["open","Новые"],["done","Сделано"],["all","Все"]].map(t=>`<button class="${FBK.tab===t[0]?"on":""}" data-fbt="${t[0]}">${t[1]}</button>`).join("")}</div>
   ${L.map(x=>`<div class="card" style="padding:10px;margin-top:8px;${x.done?"opacity:.75":""}"><div class="row" style="gap:8px;align-items:center;flex-wrap:wrap"><b>${esc(x.by_name||"")}</b>
     <span class="pill ${x.kind==="idea"?"b":"y"}">${x.kind==="idea"?"ПРЕДЛОЖЕНИЕ":"ЗАМЕЧАНИЕ"}</span><span class="muted">${esc(dt(x.created))}</span>${x.done?`<span class="pill g">СДЕЛАНО ${esc(x.done_at?dt(x.done_at):"")}</span>`:""}</div>
     ${x.text?`<div style="white-space:pre-wrap;margin-top:6px">${esc(x.text)}</div>`:""}${med(x)?`<div>${med(x)}</div>`:""}${x.video_removed?`<div class="muted" style="font-size:13px">видео удалено через 90 дней: ${x.video_removed}</div>`:""}
     <div class="row" style="gap:6px;margin-top:8px">${x.done?`<button class="btn sm" data-fbu="${x.id}">↩ Вернуть в новые</button>`:`<button class="btn sm acc" data-fbd="${x.id}">✔ Сделано</button>`}</div></div>`).join("")||`<div class="card empty">${FBK.tab==="open"?"Новых нет.":"Пусто."}</div>`}`;
  document.querySelectorAll("[data-fbt]").forEach(b=>b.onclick=()=>{FBK.tab=b.dataset.fbt;vFeedback()});
  document.querySelectorAll("[data-fbd]").forEach(b=>b.onclick=()=>act(b,async()=>{await api("PATCH","/api/collections/feedback/records/"+b.dataset.fbd,{done:true,done_at:new Date().toISOString().replace("T"," ").slice(0,19),done_by:S.user.name||S.user.username});await vFeedback();try{ntfLoad&&ntfLoad()}catch(_){}},"Отмечено «Сделано»"));
  document.querySelectorAll("[data-fbu]").forEach(b=>b.onclick=()=>act(b,async()=>{await api("PATCH","/api/collections/feedback/records/"+b.dataset.fbu,{done:false,done_at:"",done_by:""});await vFeedback()}))}
