/* VELESSTROY — часть программы «Пульт» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
const PLT={tile:"open",bad:false,q:"",d:null,t:0,iv:0};
const PLT_T=[["mail","📬","Заявки на почте"],["open","📋","Открытые заявки"],["debt","✍","Долг — нет подписей"],["rcp","▣","Приёмка"],["pass","🛡","Пропуска"],["inb","📥","Папки: заявки и УПД"],["rem","⏰","Напоминания"]];
const missCls=k=>({rem:"r",mail2:"y",uchet:"b",photo:"r",sign:"r",late:"r",nc:"r",upd:"r",approve:"y",place:"y",phone:"y",veh:"y",head:"y",items:"y",sup:"y",mail:"b",conf:"b",ok:"b"}[k]||"");
const missReal=i=>i.miss.some(m=>m.k!=="conf"&&m.k!=="mail"&&m.k!=="ok");
const MISS_DO={rem:"Закрыть по шагам",mail2:"Принять или вернуть",uchet:"Передать в учёт",photo:"Добавить фото",sign:"Собрать подписи",phone:"Записать телефон",late:"Срок вышел — закрыть или продлить",mail:"Принять заявку",approve:"Согласовать",nc:"Разобрать несоответствие",upd:"Вписать № УПД",sup:"Указать поставщика",items:"Добавить материалы",place:"Отметить место",conf:"Подтвердить",veh:"Вписать машину",head:"Вписать руководителя"};
function countUp(el,n){const from=+(el.dataset.v||0);el.dataset.v=n;if(from===n&&el.textContent!=="…"){el.textContent=n;return}const t0=performance.now();
  const step=t=>{const k=Math.min(1,(t-t0)/450);el.textContent=Math.round(from+(n-from)*(1-Math.pow(1-k,3)));if(k<1&&el.isConnected)requestAnimationFrame(step)};requestAnimationFrame(step)}
async function vPult(sub,changed){
  if(!cmdOk()){location.hash="#/home";return}
  if(changed&&$("#pultg")){if(changed.some(c=>["requests","request_items","request_shipments","request_files","receipts","attachments"].includes(c))){clearTimeout(PLT.t);PLT.t=setTimeout(pultLoad,1200)}return}
  if(sub&&PLT_T.some(t=>t[0]===sub))PLT.tile=sub;
  $("#main").innerHTML=`<div class="fx"><div class="top"><h1>⚡ Пульт</h1><form class="cmd" id="pcf"><input id="pcmd" autocomplete="off" placeholder="Команда: пропуск 7015 первые две · открытые заявки…"><button class="btn" type="submit" aria-label="Выполнить">⚡</button></form><span class="muted" id="pultat"></span></div>
   <div class="muted" id="pcmh" style="margin:-4px 0 10px;color:#7dd3fc;min-height:20px"></div>
   <div class="fxg" id="pultg">${PLT_T.map(t=>`<div class="fxt" data-pt="${t[0]}" tabindex="0" role="button" aria-label="${t[2]}"><div class="ic">${t[1]}</div><div class="n">…</div><div><div class="t">${t[2]}</div><div class="s"></div></div></div>`).join("")}</div>
   <div class="row" style="gap:8px;margin-top:12px;align-items:center;flex-wrap:wrap"><input id="pultq" placeholder="🔎 номер, объект, поставщик" value="${esc(PLT.q)}" autocomplete="off" style="flex:1;min-width:160px;background:#0f172a;color:#fff;border-color:#1e3a5f">
    <span class="seg segd"><button type="button" id="pultall" class="${PLT.bad?"":"on"}">Все <b id="pultn1"></b></button><label class="${PLT.bad?"on":""}" id="pultme"><input type="checkbox" id="pultbad" ${PLT.bad?"checked":""}> Ждут тебя <b id="pultn2"></b></label></span></div>
   <div class="fxl" id="pultl"><div class="muted">Загрузка…</div></div></div>`;
  $("#pcmd").oninput=()=>{const c=cmdParse($("#pcmd").value);$("#pcmh").textContent=c?"Понял: "+c.label:""};
  $("#pcf").onsubmit=async e=>{e.preventDefault();const v=$("#pcmd").value;const c=cmdParse(v);if(!c)return;if((c.kind==="find"||c.loose)&&await aiOn())return cmdOpen(v,true);cmdRun(c).catch(er=>toast(er.message,"err"))};
  document.querySelectorAll("[data-pt]").forEach(el=>{const pick=()=>{PLT.tile=el.dataset.pt;history.replaceState(null,"","#/pult/"+PLT.tile);S.route="pult/"+PLT.tile;pultPaint()};el.onclick=pick;el.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();pick()}}});
  {let t=0;$("#pultq").oninput=()=>{clearTimeout(t);t=setTimeout(()=>{PLT.q=$("#pultq").value.trim();pultList()},250)}}
  $("#pultbad").onchange=e=>{PLT.bad=e.target.checked;$("#pultme").classList.toggle("on",PLT.bad);$("#pultall").classList.toggle("on",!PLT.bad);pultList()};
  $("#pultall").onclick=()=>{PLT.bad=false;$("#pultbad").checked=false;$("#pultme").classList.remove("on");$("#pultall").classList.add("on");pultList()};
  clearInterval(PLT.iv);PLT.iv=setInterval(()=>{if(!$("#pultg")){clearInterval(PLT.iv);return}if(!document.hidden)pultLoad()},60000);
  await pultLoad()}
async function pultLoad(){let d;try{d=await api("GET","/api/vs/pult")}catch(e){const l=$("#pultl");if(l)l.innerHTML=`<div class="banner red">${esc(e.message)}</div>`;return}if(!$("#pultg"))return;PLT.d=d;pultPaint()}
function pultPaint(){const d=PLT.d;if(!d||!$("#pultg"))return;
  document.querySelectorAll("[data-pt]").forEach(el=>{const k=el.dataset.pt,x=d[k]||{n:0,bad:0,items:[]};const cnt={};x.items.forEach(i=>i.miss.forEach(m=>{if(m.k!=="conf"&&m.k!=="mail"&&m.k!=="ok")cnt[m.k]=(cnt[m.k]||0)+1}));
    countUp(el.querySelector(".n"),x.n);el.classList.toggle("on",k===PLT.tile);el.classList.toggle("bad",x.bad>0);el.classList.toggle("ok",x.n>0&&!x.bad);
    el.querySelector(".s").innerHTML=k==="rem"?(x.n?`${x.n} — пора сделать`:"всё вовремя ✓"):k==="inb"?(x.n?`${x.ready||0} ждут подтверждения${x.fresh?" · "+x.fresh+" не отправлено":""}${x.bad?" · "+x.bad+" с ошибкой":""}`:"пусто ✓"):x.n?(k==="pass"?(x.drafts?`${x.drafts} не подтверждено`:"все подтверждены ✓")+" · за 90 дн.":x.bad?`${x.bad} — чего-то нет`:"всё на месте ✓")+(Object.keys(cnt).length?"<br>"+Object.entries(cnt).sort((a,b)=>b[1]-a[1]).slice(0,4).map(([k,v])=>`${MISS_IC[k]||"•"} ${v}`).join(" · "):""):"пусто"});
  $("#pultat").textContent="обновлено "+new Date().toLocaleTimeString("ru-RU",{hour:"2-digit",minute:"2-digit"});pultList()}
function pultList(){const box=$("#pultl");if(!box||!PLT.d)return;const x=PLT.d[PLT.tile]||{n:0,items:[]};const T=PLT_T.find(t=>t[0]===PLT.tile);
  let L=x.items;if(PLT.q)L=L.filter(i=>wmatch(PLT.q,[i.no,i.t1,i.t2].join(" ")));const nAll=L.length,nMe=L.filter(missReal).length;if(PLT.bad)L=L.filter(missReal);
  {const a=$("#pultn1"),b=$("#pultn2");if(a)a.textContent=nAll;if(b)b.textContent=nMe}
  // 1.9.74: строка — главное крупно, второе мелко; «чего нет» — кнопки «нужно сделать»; прочее — «⋯»
  box.innerHTML=`<h3 style="color:#fff;margin:4px 0 8px;display:flex;gap:8px;align-items:center;flex-wrap:wrap">${T[1]} ${T[2]} — ${L.length}${L.length!==x.n?" из "+x.n:""}${PLT.tile==="rem"?`<button type="button" class="chip" id="pultauto" style="margin-left:auto;background:#1e293b;color:#e2e8f0;border-color:#334155">⚙ Сроки и автоматизации</button>`:""}</h3>`+(L.length?`<div class="fx2 fx2h"><div>${PLT.tile==="pass"?"Пропуск":PLT.tile==="rcp"?"Приёмка":PLT.tile==="inb"?"Файл":"Заявка"}</div><div>Кто / откуда</div><div>Нужно сделать</div><div></div></div>`+L.map(i=>`<a class="fxi fx2" ${i.pass?`data-pass="${i.pass}" href="#/pult/pass"`:`href="${i.href}"`}>
    <div class="rq2a"><span class="av" style="background:${avCol(i.t2||i.t1||i.no)}">${esc(initials(i.t2||i.t1||i.no||"?"))}</span><div style="min-width:0"><div class="rq2t">${i.no?"№ "+esc(i.no):"без номера"}</div><div class="rq2s" style="color:#cbd5e1">${esc(i.t1||"")}</div></div></div>
    <div style="min-width:0"><div class="rq2m" style="color:#e2e8f0">${esc(i.t2||"—")}</div><div class="rq2s">${i.at?dt(i.at):""}</div></div>
    <div class="rq2c">${i.miss.length?i.miss.map(m=>`<span class="chip ${missCls(m.k)}" title="${esc(MISS_DO[m.k]||"")}">${MISS_IC[m.k]||"•"} ${esc(m.t)}</span>`).join(""):'<span class="chip b">✓ всё на месте</span>'}</div>
    <button type="button" class="rq2x" data-pm="${esc(i.pass||i.href||"")}" aria-label="Действия">⋯</button></a>`).join("")
    :`<div class="muted" style="padding:10px">${PLT.bad||PLT.q?"Ничего не найдено":"Пусто"}</div>`);
  {const ab=$("#pultauto");if(ab)ab.onclick=()=>autoCfg(()=>pultLoad())}
  box.querySelectorAll("[data-pm]").forEach(b=>b.onclick=e=>{e.preventDefault();e.stopPropagation();const a=b.closest("a");const h=a.getAttribute("href");const rq=(h.match(/^#\/request\/(\w+)/)||[])[1];
    popMenu(b,[["open","📄 Открыть"],rq&&PLT.tile!=="mail"&&can.write()?["close","✅ Закрыть по шагам"]:null,rq?["print","🖨 Печать формы"]:null].filter(Boolean),k=>{
      if(k==="open"){if(a.dataset.pass)a.click();else location.hash=h}else if(k==="close")rqDo("close",rq);else if(k==="print")act(null,async()=>{const r=await api("GET","/api/collections/requests/records/"+rq);printRequest(r,await all("request_items",`request="${rq}"`,"sort"))})})});
  box.querySelectorAll("[data-pass]").forEach(a=>a.onclick=async e=>{e.preventDefault();try{passEdit(await api("GET","/api/collections/passes/records/"+a.dataset.pass))}catch(er){toast(er.message,"err")}})}
