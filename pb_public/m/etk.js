/* VELESSTROY — часть программы 1.9.136: «🏷 Сверь этикетку» и «🧠 Мои грабли».
   etkCard — строка под каждой позицией на карточке заявки; etkTun — в «Погрузке по шагам» у выбранной позиции;
   etkRows — отметки у строк «На машине»; etkRakes — список памяток внизу «Мой день». Ничего не запрещает — только показывает.
   S, api, $, esc, act, toast, modal, closeModal, fmtQ, uploadReqFiles — из index.html. */
(()=>{const c=document.createElement("style");c.textContent=`.etk-r,.etk-y,mark.etk-g,mark.etk-b{color-scheme:light}.etk-r{background:#fee2e2!important;color:#7f1d1d!important}.etk-y{background:#fef3c7!important;color:#713f12!important}.etk-r,.etk-y{border-radius:8px;padding:8px 10px;margin-top:6px}.etk-r *:not(input):not(button):not(mark),.etk-y *:not(mark){color:inherit!important}
mark.etk-g,mark.etk-b{padding:0 4px;border-radius:4px;font-weight:700}mark.etk-g{background:#bbf7d0!important;color:#14532d!important}mark.etk-b{background:#fecaca!important;color:#7f1d1d!important}`;document.head.appendChild(c)})();
const ETK={};   // позиция → последний ответ сервера
// подсветить слова, которыми материалы отличаются (граница — не буква и не цифра)
function etkHi(t,ws,col){t=String(t||"");const W=(ws||[]).filter(Boolean).sort((a,b)=>b.length-a.length);if(!W.length)return esc(t);
  const rx=W.map(w=>w.replace(/[.*+?^${}()|[\]\\]/g,"\\$&").replace(/е/g,"[её]").replace(/(\d)\\\.(\d)/g,"$1[.,]$2").replace(/(\d)х(?=\d)/g,"$1\\s*[xх×*]\\s*")).join("|");
  let re;try{re=new RegExp("(?<![a-zа-яё0-9])("+rx+")(?![a-zа-яё])","gi")}catch(_){return esc(t)}
  let o="",i=0;t.replace(re,(m,a,k)=>{o+=esc(t.slice(i,k))+`<mark class="${col}">${esc(m)}</mark>`;i=k+m.length;return m});return o+esc(t.slice(i))}
const ETG="etk-g",ETR="etk-b";
async function etkGet(q){const j=await api("GET","/api/vs/label?"+q);Object.assign(ETK,j.items);return j.items}
const etkState=d=>d.chk&&d.chk.answer==="ok"?["✅ Этикетка сверена"+(d.chk.got?" · «"+d.chk.got+"»":"")]:d.chk&&d.chk.answer==="bad"?["⛔ На этикетке другое: «"+(d.chk.got||"?")+"»","#b91c1c"]:d.chk?["⏳ Этикетка не сверена — отложено","#b45309"]:null;
function etkHtml(id,d){const st=etkState(d);const more=!st&&d.warn;
  return `${d.rakes.map(r=>`<div class="etkr etk-r" style="font-weight:700">🧠 Мои грабли: ${esc(r.note)}</div>`).join("")}
   ${more?`<div class="etkw etk-y"><b>⚠ Есть похожий — не перепутайте</b>${d.sim.slice(0,2).map(s=>`<div style="margin-top:4px">${etkHi(s.name,s.b,ETR)}<br><small>${s.src==="МПЗ"?"МПЗ: остаток "+fmtQ(s.q)+" "+esc(s.unit):"Оперативка"}${s.sup?" · "+esc(s.sup):""}</small></div>`).join("")}${(d.sims||0)>2?`<small>… ещё ${d.sims-2}</small>`:""}${d.sups.length>1?`<div style="margin-top:4px">Приходил от разных поставщиков: <b>${d.sups.map(esc).join(" · ")}</b></div>`:""}</div>`:""}
   <button type="button" class="btn sm noprint" data-etkb="${esc(id)}" style="margin-top:6px">${st?esc(st[0]):"🏷 Сверить этикетку"}</button>`}
function etkPut(el,id,after){const d=ETK[id];if(!d||!el||!el.isConnected)return;el.innerHTML=etkHtml(id,d);el.querySelectorAll("[data-etkb]").forEach(b=>b.onclick=()=>etkAsk(id,()=>{etkPut(el,id,after);if(after)after()}))}
// карточка заявки
async function etkCard(){const E=[...document.querySelectorAll("[data-etk]")];E.forEach(el=>etkPut(el,el.dataset.etk));   // уже известное — сразу, потом свежее порциями по 4 (сервер не занимать надолго)
  try{for(let i=0;i<E.length;i+=4){const P=E.slice(i,i+4).filter(e=>e.isConnected);if(!P.length)return;await etkGet("items="+P.map(e=>e.dataset.etk).join(","));P.forEach(el=>etkPut(el,el.dataset.etk))}}catch(_){}}
// «Погрузка по шагам»: выбранная позиция
async function etkTun(id,after){const el=document.getElementById("tsetk");if(!el)return;try{if(!ETK[id])await etkGet("items="+encodeURIComponent(id));if(el.dataset.item===id)etkPut(el,id,after)}catch(_){}}
// строки «На машине»: сверено / нет
async function etkRows(box){const E=[...box.querySelectorAll("[data-etkm]")];if(!E.length)return;const need=[...new Set(E.map(e=>e.dataset.etkm))].filter(i=>!ETK[i]);
  try{if(need.length)await etkGet("items="+need.join(","))}catch(_){return}
  const put=()=>E.forEach(e=>{const d=ETK[e.dataset.etkm];if(!d||!e.isConnected)return;const st=etkState(d);e.innerHTML=`<a href="#" style="font-size:13px;color:inherit">${st?esc(st[0]):d.warn||d.rakes.length?"⚠ этикетка не сверена — есть похожий":"🏷 этикетка не сверена"}</a>`;
    e.firstChild.onclick=ev=>{ev.preventDefault();etkAsk(e.dataset.etkm,put)}});put()}
// окно «Что написано на этикетке?» — поверх туннеля погрузки
function etkAsk(id,done){const d=ETK[id];if(!d)return;
  const old=document.getElementById("etkm");if(old)old.remove();const m=document.createElement("div");m.className="modal";m.id="etkm";m.style.zIndex="80";const close=()=>m.remove();
  const opt=(k,h)=>`<button type="button" class="btn" data-eo="${k}" style="display:block;width:100%;text-align:left;margin-top:8px;min-height:46px;white-space:normal">${h}</button>`;
  m.innerHTML=`<div class="box"><h3>🏷 Что написано на этикетке?</h3><div class="muted">По заявке:</div><div style="font-size:18px;font-weight:700">${etkHi(d.material,d.miss,ETG)}</div>
    <div class="muted">${d.supplier?"Поставщик: "+esc(d.supplier):"Поставщик в заявке не указан — если на складе есть похожий, уточните у заявителя"}</div>
    ${d.rakes.map(r=>`<div class="etk-r" style="font-weight:700">🧠 ${esc(r.note)}</div>`).join("")}
    ${d.sups.length>1?`<div class="etk-y">Приходил от разных поставщиков: <b>${d.sups.map(esc).join(" · ")}</b></div>`:""}
    ${opt("same","✅ То же, что в заявке")}
    ${d.sim.map((s,i)=>opt(i,`${etkHi(s.name,s.b,ETR)}<br><small class="muted">${s.src==="МПЗ"?"МПЗ: остаток "+fmtQ(s.q)+" "+esc(s.unit)+(s.wh?" · "+esc(s.wh):""):"Оперативка"}${s.sup?" · "+esc(s.sup):""}</small>`)).join("")}
    <div class="row" style="gap:6px;margin-top:8px;flex-wrap:nowrap"><input id="etkt" placeholder="Другое — впишите, что на этикетке" aria-label="Что написано на этикетке" style="flex:1"><button type="button" class="btn" data-eo="text">Записать</button></div>
    ${opt("later","⏳ Не смотрел — напомнить в «Мой день»")}<div id="etkres" aria-live="polite"></div>
    <button type="button" class="btn" data-ex style="width:100%;margin-top:10px">Закрыть</button></div>`;
  document.body.appendChild(m);m.querySelector("[data-ex]").onclick=close;const R=m.querySelector("#etkres");
  const save=async(answer,got)=>{const c=await api("POST","/api/vs/label",{item:id,answer,got});ETK[id].chk=c;if(done)done()};
  const bad=(got)=>{R.innerHTML=`<div class="etk-r"><b>⛔ Записано: на этикетке другое.</b> Грузить можно, но в заявке останется отметка.
      <div style="margin-top:8px">Запомнить как грабли — подскажу, когда этот материал встретится снова:</div><input id="etkrm" aria-label="Материал" value="${esc(d.material)}" style="margin-top:6px"><input id="etkrn" aria-label="Что помнить" value="${esc("Брать «"+d.material+"», не «"+got+"»")}" style="margin-top:6px">
      <button type="button" class="btn sm" id="etkrs" style="margin-top:6px">🧠 Запомнить</button></div>`;
    m.querySelector("#etkrs").onclick=e=>act(e.target,async()=>{await api("POST","/api/vs/rakes",{match:m.querySelector("#etkrm").value,note:m.querySelector("#etkrn").value});await etkGet("items="+id);if(done)done();close()},"🧠 Запомнил");
    R.scrollIntoView({block:"nearest"})};
  m.querySelectorAll("[data-eo]").forEach(b=>b.onclick=()=>act(b,async()=>{const k=b.dataset.eo;
    if(k==="same"){await save("ok","");toast("✅ Этикетка сверена","ok");return close()}
    if(k==="later"){await save("later","");toast("⏳ Отложено — видно в «Мой день»");return close()}
    if(k==="text"){const t=m.querySelector("#etkt").value.trim();if(!t)throw new Error("Впишите, что написано на этикетке.");await save("bad",t);return bad(t)}
    const s=d.sim[+k];if(s.a.length){await save("bad",s.name);return bad(s.name)}
    /* название подходит по всем словам заявки, но на этикетке есть уточнение, которого в заявке нет */
    await save("ok",s.name);R.innerHTML=`<div class="etk-y"><b>Подходит по словам заявки.</b> Но «${esc(s.b.join(", "))}» в заявке не указано — если важно, уточните у заявителя.</div>`;R.scrollIntoView({block:"nearest"})}))}
// «🧠 Мои грабли» — список внизу «Мой день»: добавить, изменить, удалить
async function etkRakes(el){if(!el)return;let L;try{L=(await api("GET","/api/vs/rakes")).items}catch(e){el.innerHTML=`<div class="muted">${esc(e.message)}</div>`;return}
  el.innerHTML=`<b>🧠 Мои грабли</b> <span class="muted">— ошибся один раз, записал, и программа напомнит, когда материал встретится в заявке. Видно только мне.</span>
   ${L.map(r=>`<div class="line" data-rk="${r.id}" style="gap:6px;align-items:center;flex-wrap:wrap"><input data-m value="${esc(r.match)}" aria-label="Материал" style="flex:1 1 240px;min-width:0"><input data-n value="${esc(r.note)}" aria-label="Что помнить" style="flex:2 1 240px;min-width:0"><button class="btn sm" data-s>Сохранить</button><button class="btn sm" data-d aria-label="Удалить памятку">✕</button></div>`).join("")}
   <div class="row" style="gap:6px;margin-top:8px;flex-wrap:wrap"><input id="rkm" placeholder="Материал: геотекстиль 500" aria-label="Материал" style="flex:1 1 240px;min-width:0"><input id="rkn" placeholder="Что помнить: только Технониколь" aria-label="Что помнить" style="flex:2 1 240px;min-width:0"><button class="btn p" id="rka">＋ Запомнить</button></div>`;
  $("#rka",el).onclick=e=>act(e.target,async()=>{await api("POST","/api/vs/rakes",{match:$("#rkm",el).value,note:$("#rkn",el).value});etkRakes(el)},"🧠 Запомнил");
  el.querySelectorAll("[data-rk]").forEach(x=>{const id=x.dataset.rk;x.querySelector("[data-s]").onclick=e=>act(e.target,()=>api("POST","/api/vs/rakes",{id,match:x.querySelector("[data-m]").value,note:x.querySelector("[data-n]").value}).then(()=>x.querySelectorAll("input").forEach(i=>{i.defaultValue=i.value})),"Сохранено");
    x.querySelector("[data-d]").onclick=e=>{if(confirm("Удалить памятку?"))act(e.target,async()=>{await api("POST","/api/vs/rakes/del",{id});etkRakes(el)},"Удалено")}})}
