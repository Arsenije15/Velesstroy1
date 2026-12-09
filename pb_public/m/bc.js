/* VELESSTROY — часть программы «Сообщение всем» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
async function vBc(){if(!can.admin()||S.user.scope)return vHome();
  const [Q,B]=await Promise.all([all("bc_quotes","","sent_count,created").catch(()=>[]),api("GET","/api/collections/broadcasts/records?perPage=20&sort=-created").then(j=>j.items).catch(()=>[])]);if(S.route!=="bc")return;
  $("#main").innerHTML=`<h1>📣 Сообщение / цитата всем</h1>
   <div class="card"><label class="f" for="bct">Текст — придёт всем в 🔔, всплывёт на экране и системным уведомлением. Отправлять можете только вы.</label><textarea id="bct" rows="3" placeholder="Напишите сообщение или цитату"></textarea>
    <div class="row" style="margin-top:8px;gap:6px;flex-wrap:wrap"><button class="btn p" id="bcs">📣 ОТПРАВИТЬ ВСЕМ</button>${Q.length?`<button class="btn" id="bcr">🎲 Случайную из моих цитат</button>`:""}</div></div>
   <div class="card"><h3 style="margin-top:0">Мои цитаты (${Q.length})</h3><textarea id="bcq" rows="4" placeholder="Вставьте свои цитаты — каждая с новой строки"></textarea>
    <div class="row" style="margin-top:8px;gap:6px"><button class="btn" id="bca">＋ Добавить в список</button>${Q.length?`<button class="btn sm" id="bcx" style="margin-left:auto">Очистить список</button>`:""}</div>
    ${Q.length?`<div style="margin-top:10px">${Q.map(q=>`<div class="row" style="gap:8px;align-items:center;padding:8px 0;border-bottom:1px dashed var(--line)"><div class="grow">${esc(q.text)}<div class="muted">${q.sent_count?`отправлена ${q.sent_count} раз, последний ${dt(q.last_sent)}`:"ещё не отправлялась"}</div></div>
      <button class="btn sm" data-bqs="${q.id}">📣 Отправить</button><button class="btn sm" data-bqx="${q.id}" aria-label="Удалить">✕</button></div>`).join("")}</div>`:""}</div>
   <div class="card"><h3 style="margin-top:0">Отправленные</h3>${B.length?B.map(b=>`<div class="row" style="gap:8px;align-items:center;padding:6px 0;border-bottom:1px dashed var(--line)"><div class="grow">${esc(b.text)}<div class="muted">${dt(b.created)}</div></div><button class="btn sm" data-bcd="${b.id}" title="Убрать у всех" aria-label="Убрать у всех">✕</button></div>`).join(""):`<div class="muted">Пока ничего не отправляли</div>`}</div>`;
  const sent=t=>{toast("Отправлено всем: "+t.slice(0,60),"ok");vBc();ntfLoad()};
  $("#bcs").onclick=e=>act(e.target,async()=>{const t=$("#bct").value.trim();if(!t)throw new Error("Напишите текст.");const r=await api("POST","/api/vs/bc/send",{text:t});sent(r.text)});
  const r=$("#bcr");if(r)r.onclick=()=>act(r,async()=>{const x=await api("POST","/api/vs/bc/send",{random:true});sent(x.text)});
  $("#bca").onclick=e=>act(e.target,async()=>{const L=$("#bcq").value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean);if(!L.length)throw new Error("Вставьте цитаты — каждая с новой строки.");
    const x=await api("POST","/api/vs/bc/quotes",{lines:L});toast("Добавлено: "+x.added+(x.dup?", уже были: "+x.dup:""),"ok");vBc()});
  const cx=$("#bcx");if(cx)cx.onclick=()=>{if(!confirm("Удалить все цитаты из списка?"))return;act(cx,async()=>{await api("POST","/api/vs/bc/quote_delete",{all:true});vBc()},"Список очищен")};
  document.querySelectorAll("[data-bqs]").forEach(b=>b.onclick=()=>act(b,async()=>{const x=await api("POST","/api/vs/bc/send",{quote:b.dataset.bqs});sent(x.text)}));
  document.querySelectorAll("[data-bqx]").forEach(b=>b.onclick=()=>act(b,async()=>{await api("POST","/api/vs/bc/quote_delete",{id:b.dataset.bqx});vBc()},"Удалено"));
  document.querySelectorAll("[data-bcd]").forEach(b=>b.onclick=()=>{if(!confirm("Убрать это сообщение у всех?"))return;act(b,async()=>{await api("POST","/api/vs/bc/delete",{id:b.dataset.bcd});vBc();ntfLoad()},"Убрано")})}
