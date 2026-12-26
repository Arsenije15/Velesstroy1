/* VELESSTROY — часть программы 1.9.134: «📌 Мой день» — заявки, которые ты сам отметил «＋ В мой день», и где ты по каждой.
   «Где я» программа считает сама (выдано все / N из M, пропуск, фото, чужая закрыта) — ничего не вписывать.
   Доска только своя, хранится на сервере (одна на телефоне и ПК). Незавершённые (⏳) сами переходят на следующий день «со вчера».
   Вечером «📓 Отправить в дневник» — одна запись в «Дневник работы» (текст можно поправить). Грузится из index.html, когда нужна.
   S, api, $, esc, toast, dmy, act, xlsxBlob, saveBlob, XS — из index.html. */
let MD=null;
async function mdLoad(){MD=await api("GET","/api/vs/myday");return MD}
// кнопка на карточке заявки: «＋ В мой день» / «✓ В моём дне»
async function mdMark(id){const b=document.getElementById("rqmd");if(!b)return;try{const d=MD&&MD.day===mdToday()?MD:await mdLoad();const on=d.items.some(x=>x.id===id);b.textContent=on?"✓ В моём дне":"＋ В мой день";b.classList.toggle("acc",on);b.dataset.on=on?"1":""}catch(_){}}
async function mdToggle(id){const b=document.getElementById("rqmd");const r=await api("POST","/api/vs/myday/toggle",{id});MD=null;
  toast(r.on?"📌 Добавлено в «Мой день» ("+r.count+")":"Убрано из «Мой день»");if(b){b.textContent=r.on?"✓ В моём дне":"＋ В мой день";b.classList.toggle("acc",r.on);b.dataset.on=r.on?"1":""}return r}
// 1.9.135: материалы заявки мелко под номером: «Труба 57 — 10 шт» (выдано частично — «4 из 10»)
const mdQ=v=>String(Math.round((+v||0)*1000)/1000).replace(".",",");
function mdMat(x){const L=x.mat||[];if(!L.length)return"";const sh=L.slice(0,6);
  return `<div class="mdmat" style="font-size:12px;line-height:1.35;opacity:.8;margin-top:3px;max-width:340px">${sh.map(i=>`${esc(i.m)} — ${i.d>0&&i.d+1e-9<i.q?mdQ(i.d)+" из ":""}${mdQ(i.q)} ${esc(i.u||"")}`).join("<br>")}${L.length>6?`<br>… ещё ${L.length-6}`:""}</div>${mdLab(x)}`}
// 1.9.136: 🏷 этикетки — сверено N из M (только свои незавершённые)
function mdLab(x){const l=x.lab;if(!l||!l.n||x.foreign||x.done)return"";return `<div class="mdlab" style="font-size:12px;margin-top:3px;color:${l.bad?"#b91c1c":l.ok<l.n?"#b45309":"#15803d"}">${l.bad?"⛔ на этикетке другое: "+l.bad:l.ok<l.n?"🏷 этикетки сверены: "+l.ok+" из "+l.n:"✅ этикетки сверены"}</div>`}
const mdToday=()=>new Date(Date.now()+3*3600000).toISOString().slice(0,10);
function mdText(d){const L=d.items;return "📌 Мой день "+dmy(d.day)+": заявок "+L.length+", готово "+d.done+", в работе "+d.open+".\n"+
  L.map(x=>"№ "+x.no+(x.foreign?" (чужая"+(x.keeper?", "+x.keeper:"")+")":"")+(x.recipient?" — "+x.recipient:"")+": "+x.label+(x.done?" ✅":" ⏳")+(x.carried?" (со вчера)":"")).join("\n")}
async function vMyDay(){
  const m=$("#main");if(!$("#mdtx"))m.innerHTML=`<div class="card muted">Загрузка…</div>`;
  let d;try{d=await mdLoad()}catch(e){m.innerHTML=`<div class="card">⚠ ${esc(e.message)}</div>`;return}
  const L=d.items.slice().sort((a,b)=>(a.done-b.done)||String(a.no).localeCompare(String(b.no),"ru",{numeric:true}));
  // 1.9.136: доска обновилась сама (кто-то что-то выдал) — то, что человек сейчас печатает, не стирать
  const ot=$("#mdtx"),keep=ot&&ot.value!==ot.defaultValue?ot.value:null,ork=$("#mdrk"),foc=document.activeElement,busy=ork&&(ork.contains(foc)||[...ork.querySelectorAll("input")].some(x=>x.value!==x.defaultValue));
  m.innerHTML=`<div class="row" style="align-items:center;gap:8px;flex-wrap:wrap"><h1 style="margin:0">📌 Мой день · ${dmy(d.day)}</h1><div class="grow"></div><span class="muted">${L.length} заяв${L.length%10===1&&L.length%100!==11?"ка":"ок"}</span></div>
  <div class="row" style="gap:8px;margin:10px 0;flex-wrap:wrap">
    <div class="card" style="flex:1;min-width:140px;margin:0;background:#dcfce7;border-color:#86efac"><b style="font-size:20px">✅ ${d.done}</b><div class="muted">Готово</div></div>
    <div class="card" style="flex:1;min-width:140px;margin:0;background:#fef3c7;border-color:#fcd34d"><b style="font-size:20px">⏳ ${d.open}</b><div class="muted">В работе</div></div></div>
  ${L.length?`<div class="card" style="padding:0;overflow:auto"><table class="tbl" id="mdt"><thead><tr><th>№</th><th>Кому</th><th>Где я</th><th></th></tr></thead><tbody>
    ${L.map(x=>`<tr data-id="${esc(x.id)}" style="background:${x.done?"#f0fdf4":"#fffbeb"}"><td><a href="#/request/${esc(x.id)}"><b>${esc(x.no)}</b></a>${x.foreign?" 🤝":""}${x.carried?`<div class="muted" style="font-size:12px">со вчера</div>`:""}${mdMat(x)}</td>
      <td>${esc(x.foreign?(x.keeper?"чужая · "+x.keeper:"чужая"):x.recipient||"")}${x.foreign&&x.recipient?`<div class="muted" style="font-size:12px">${esc(x.recipient)}</div>`:""}</td>
      <td style="color:${x.done?"#15803d":"#b45309"}">${x.done?"✅":"⏳"} ${esc(x.label)}</td><td><button class="btn sm" data-rm="${esc(x.id)}" title="Убрать из «Мой день»">✕</button></td></tr>`).join("")}</tbody></table></div>`
  :`<div class="card muted">Пока пусто. Открой заявку и нажми «＋ В мой день» — она встанет сюда, а «где ты» по ней программа покажет сама.</div>`}
  <div class="card"><b>📓 В дневник работы</b>${d.sent?` <span class="muted">· уже отправлено сегодня в ${esc(new Date(d.sent).toLocaleTimeString("ru-RU",{hour:"2-digit",minute:"2-digit"}))} (можно ещё раз)</span>`:""}
    <textarea id="mdtx" rows="${Math.min(12,L.length+2)}" style="width:100%;margin-top:6px">${esc(mdText(d))}</textarea>
    <div class="row" style="gap:8px;margin-top:6px;flex-wrap:wrap"><button class="btn p" id="mdsend"${L.length?"":" disabled"}>📓 Отправить в дневник</button><button class="btn" id="mdxl"${L.length?"":" disabled"}>⬇ Excel</button><button class="btn" id="mdre">↻ Обновить</button></div></div><div class="card" id="mdrk"></div>`;
  if(keep!=null)$("#mdtx").value=keep;
  if(busy){$("#mdrk").replaceWith(ork);if(ork.contains(foc))foc.focus()}else etkRakes($("#mdrk"));   // 🧠 Мои грабли
  m.querySelectorAll("[data-rm]").forEach(b=>b.onclick=e=>act(e.target,async()=>{await api("POST","/api/vs/myday/toggle",{id:b.dataset.rm,on:false});vMyDay()}));
  $("#mdre").onclick=()=>vMyDay();
  $("#mdsend").onclick=e=>act(e.target,async()=>{const t=$("#mdtx").value.trim();if(!t)return toast("Пустой текст","err");await api("POST","/api/vs/myday/send",{text:t});$("#mdtx").value=$("#mdtx").defaultValue;toast("📓 Записано в «Дневник работы»");vMyDay()});
  $("#mdxl").onclick=()=>mdExcel(d);
}
function mdExcel(d){const H=["№ заявки","Чужая","Кому / кладовщик","Позиций","Выдано полностью","Частично","Пропуск","Фото","Где я","Статус","С какого дня"];
  const rows=[{h:20,c:[{v:"📌 Мой день — "+dmy(d.day)+" · готово "+d.done+", в работе "+d.open,s:XS.title}]},{h:30,c:H.map(h=>({v:h,s:XS.head}))}];
  d.items.forEach(x=>rows.push({c:[x.no,x.foreign?"да":"",x.foreign?(x.keeper||"")+(x.recipient?" · "+x.recipient:""):x.recipient||"",x.n,x.full,x.part,x.pass?"да":"",x.photo?"да":"",x.label,x.done?"готово":"в работе",dmy(x.from)].map((v,k)=>({v,s:k===9?(x.done?XS.full:XS.part):k>=3&&k<=5?XS.num:XS.txt}))}));
  saveBlob(xlsxBlob([{name:"Мой день",cols:[11,8,34,9,10,10,9,7,40,11,12],rows,freeze:2,filter:"A2:K"+rows.length}]),"Moy_den_"+d.day+".xlsx")}
