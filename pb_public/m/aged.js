/* VELESSTROY — часть программы «Лежит дольше» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
const AGD={n:(()=>{try{return parseInt(localStorage.getItem("vs_agedN"),10)||30}catch(_){return 30}})(),d:null};
async function vAged(){if(role()===""||S.user.scope)return vHome();AGD.d=null;
  $("#main").innerHTML=`<div class="row noprint"><a class="btn sm" href="#/map">← Карта склада</a></div><h1>🕰 Лежит дольше ${AGD.n} дн.</h1>
   <div class="muted" style="margin:-6px 0 10px">Материал на флажках карты склада, который пришёл давно и ещё лежит. Выдавайте сначала старую партию — в заявке она отмечена «⬅ выдать первой».</div>
   <div class="card noprint"><div class="row" style="align-items:flex-end;gap:8px;flex-wrap:wrap"><div><label class="f" for="agn">Лежит не меньше, дней</label><input id="agn" inputmode="numeric" value="${AGD.n}" style="width:130px"></div>
    <button class="btn p" id="agb">Показать</button><button class="btn" id="agx">⬇ Excel</button></div></div><div id="agl"><div class="card empty">Загрузка…</div></div>`;
  const go=()=>{const v=parseInt($("#agn").value,10);if(!(v>=1&&v<=3650)){toast("Дней — от 1 до 3650","err");return}AGD.n=v;try{localStorage.setItem("vs_agedN",String(v))}catch(_){}vAged()};
  $("#agb").onclick=go;$("#agn").onkeydown=e=>{if(e.key==="Enter")go()};$("#agx").onclick=e=>act(e.target,agedExcel);
  let d;try{d=await api("GET","/api/vs/aged?days="+AGD.n)}catch(e){if($("#agl"))$("#agl").innerHTML=`<div class="card empty">${esc(e.message)}</div>`;return}
  AGD.d=d;const box=$("#agl");if(!box)return;const col=n=>n>=90?"var(--r)":n>=60?"#c2410c":"#a16207";
  box.innerHTML=d.rows.length?`<div class="banner yellow" id="agsum">Лежит дольше ${d.days} дн.: <b>${d.total}</b> поз. на <b>${d.flags}</b> флажках · самое старое — <b>${Math.max(...d.rows.map(r=>r.days))}</b> дн.</div>
   <div class="card" style="padding:0;overflow:auto"><table class="tbl" id="agt"><thead><tr><th>Дней</th><th>Материал</th><th style="text-align:right">Осталось</th><th>Где</th><th>Пришло</th><th>УПД · поставщик</th></tr></thead><tbody>
   ${d.rows.map(r=>`<tr><td><b style="font-size:18px;color:${col(r.days)}">${r.days}</b></td><td><b>${esc(r.m)}</b>${r.old?' <span class="pill gr" style="font-size:12px">🕰 старый запас</span>':""}${r.nomat?' <span class="muted">— состав не указан</span>':""}</td>
    <td style="text-align:right;white-space:nowrap">${r.q?esc(r.q)+" "+esc(r.u):"—"}</td><td><a href="#/map/f=${r.flag}">${r.no?"🚩 № "+r.no+" · ":""}${esc(r.zone||"на карте")}</a></td><td style="white-space:nowrap">${dmy(String(r.created).slice(0,10))}</td><td>${r.upd?"№ "+esc(r.upd):""}${r.sup?" · "+esc(r.sup):""}</td></tr>`).join("")}</tbody></table></div>`
   :`<div class="card empty">Ничего не лежит дольше ${d.days} дн.</div>`}
async function agedExcel(){const d=AGD.d||await api("GET","/api/vs/aged?days="+AGD.n);if(!d.rows.length)throw new Error("Нечего выгружать.");const T=XS.txt;
  const r=[[{v:"ЛЕЖИТ НА СКЛАДЕ ДОЛЬШЕ "+d.days+" ДН.",s:XS.title}],[{v:"Выгружено "+dt(new Date().toISOString())+" · позиций "+d.total+" · флажков "+d.flags+" · красным — 90 дней и больше",s:T}],[],
    ["Дней лежит","Материал","Осталось","Ед.","Флажок №","Где","Пришло","УПД №","Поставщик","Старый запас"].map(v=>({v,s:XS.head}))];
  d.rows.forEach(x=>{const q=num(x.q);r.push([{v:x.days,s:x.days>=90?XS.sR:x.days>=60?XS.sO:XS.sY},{v:x.m,s:T},{v:x.q?q:"",s:XS.num},{v:x.u,s:T},{v:x.no||"",s:XS.num},{v:x.zone,s:T},{v:xDate(x.created),s:XS.dt},{v:x.upd,s:T},{v:x.sup,s:T},{v:x.old?"да":"",s:x.old?XS.sY:T}])});
  saveBlob(xlsxBlob([{name:"Лежит долго",cols:[11,52,11,8,10,26,17,16,32,13],rows:r,merges:["A1:J1","A2:J2"],freeze:4,filter:"A4:J"+(4+d.rows.length)}]),"Lezhit_dolgo_"+tday()+".xlsx")}
