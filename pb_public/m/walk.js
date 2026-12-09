/* VELESSTROY — часть программы «Обход склада» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
const WK={date:"",from:"",to:""};
const wkToday=()=>new Date(Date.now()+180*60000).toISOString().slice(0,10);
async function vWalk(id,changed){if(!can.write()||S.user.scope)return vHome();if(changed&&$("#wkm"))return;
  const d=WK.date||wkToday();await sugFresh(["walk_place"]);
  const L=await all("walk_entries",`walk_date="${d}"`,"place,created").catch(()=>[]);if(S.route!=="walk")return;const ft=L.some(x=>x.photo)?await fileToken():"";
  const G={};L.forEach(x=>(G[x.place||"—"]=G[x.place||"—"]||[]).push(x));
  $("#main").innerHTML=`<h1>🚶 Обход склада</h1>
   <div class="card" id="wkf"><div class="g2x"><div><label class="f" for="wkp">Где (место)</label><input id="wkp" data-sug="walk_place" placeholder="Площадка 3, ряд Б" value="${esc(WK.place||"")}"></div><div><label class="f" for="wkd">Дата обхода</label><input id="wkd" type="date" value="${d}"></div></div>
    <label class="f" for="wkm">Что вижу (материал)</label><input id="wkm" list="wkdl" placeholder="Начните писать — подскажу из остатков 1С" autocomplete="off"><datalist id="wkdl"></datalist>
    <div class="g2x"><div><label class="f" for="wkq">Сколько</label><input id="wkq" inputmode="decimal" placeholder="12"></div><div><label class="f" for="wku">Ед.</label><input id="wku" placeholder="шт / м / т / пачка"></div></div>
    <label class="f" for="wkn">Заметка</label><input id="wkn" placeholder="под навесом, упаковка порвана…">
    <div class="row" style="margin-top:10px;gap:6px;flex-wrap:wrap"><button class="btn p grow" id="wks">＋ ЗАПИСАТЬ</button><label class="btn acc">📷 Фото<input type="file" id="wkph" accept="image/*" capture="environment" hidden></label><span class="muted" id="wkpn"></span></div>
    <div class="muted" style="margin-top:6px">Место остаётся для следующей записи — идёте по ряду и пишете подряд. На телефоне можно диктовать (🎤 на клавиатуре).</div></div>
   <div class="card"><div class="row" style="align-items:center;gap:8px"><h3 class="grow" style="margin:0">Записано ${dmy(d)}: ${L.length}</h3></div>
    ${L.length?Object.keys(G).map(pl=>`<div style="margin-top:10px"><b>📍 ${esc(pl)}</b> <span class="muted">(${G[pl].length})</span>${G[pl].map(x=>`<div class="row" style="gap:8px;align-items:center;padding:6px 0;border-bottom:1px dashed var(--line)">
      ${x.photo?`<a href="/api/files/walk_entries/${x.id}/${encodeURIComponent(x.photo)}?token=${ft}" target="_blank" rel="noopener"><img src="/api/files/walk_entries/${x.id}/${encodeURIComponent(x.photo)}?thumb=240x240&token=${ft}" alt="" style="width:54px;height:54px;object-fit:cover;border-radius:6px"></a>`:""}
      <div class="grow">${esc(x.material)} — <b>${esc(x.qty||"?")} ${esc(x.unit||"")}</b>${x.note?`<div class="muted">${esc(x.note)}</div>`:""}</div>
      <button class="btn sm" data-wke="${x.id}" aria-label="Изменить">✎</button><button class="btn sm" data-wkx="${x.id}" aria-label="Удалить">✕</button></div>`).join("")}</div>`).join(""):`<div class="muted" style="margin-top:6px">Пока ничего не записано.</div>`}</div>
   <div class="card"><h3 style="margin-top:0">Отчёт</h3><div class="g2x"><div><label class="f">С</label><input id="wkf1" type="date" value="${WK.from||d}"></div><div><label class="f">По</label><input id="wkf2" type="date" value="${WK.to||d}"></div></div>
    <div class="row" style="margin-top:8px;gap:6px;flex-wrap:wrap"><button class="btn" id="wkx1">⬇ Excel: что где лежит</button><button class="btn p" id="wkx2">⬇ Excel: сравнение с остатками 1С (МПЗ)</button></div></div>`;
  sugAttach($("#wkf"));let photo=null;
  $("#wkd").onchange=e=>{WK.date=e.target.value;vWalk()};
  $("#wkph").onchange=async e=>{const f=e.target.files[0];e.target.value="";if(!f)return;photo=await shrinkImg(f,2000).catch(()=>f);$("#wkpn").textContent="📷 фото добавлено"};
  let tq=0;$("#wkm").oninput=e=>{clearTimeout(tq);const q=e.target.value.trim();if(q.length<3)return;tq=setTimeout(async()=>{const r=await all("mpz_stock",wfil(q),"name").catch(()=>[]);const u=[...new Map(r.filter(x=>wmatch(q,x.name)).map(x=>[x.name,x])).values()].slice(0,12);
    const dl=$("#wkdl");if(dl)dl.innerHTML=u.map(x=>`<option value="${esc(x.name)}">${esc(fmtQ(x.qty_end)+" "+(x.unit||""))}</option>`).join("");const un=$("#wku");if(un&&!un.value){const m=u.find(x=>x.name===q);if(m)un.value=m.unit||""}},350)};
  $("#wkm").onchange=async e=>{const q=e.target.value.trim();const un=$("#wku");if(un&&!un.value){const r=await all("mpz_stock",`name="${flt(q)}"`,"").catch(()=>[]);if(r[0])un.value=r[0].unit||""}};
  $("#wks").onclick=e=>act(e.target,async()=>{const pl=$("#wkp").value.trim(),m=$("#wkm").value.trim();if(!pl)throw new Error("Где? Впишите место.");if(!m)throw new Error("Что? Впишите материал.");
    const fd=new FormData();fd.append("walk_date",$("#wkd").value||d);fd.append("place",pl);fd.append("material",m);fd.append("qty",$("#wkq").value.trim());fd.append("unit",$("#wku").value.trim());fd.append("note",$("#wkn").value.trim());fd.append("created_by",S.user.id);if(photo)fd.append("photo",photo);
    await api("POST","/api/collections/walk_entries/records",fd,true);WK.place=pl;WK.date=$("#wkd").value||d;await vWalk();const x=$("#wkm");if(x)x.focus()},"Записано");
  document.querySelectorAll("[data-wkx]").forEach(b=>b.onclick=()=>{if(!confirm("Удалить запись?"))return;act(b,async()=>{await api("POST","/api/vs/walk/delete",{id:b.dataset.wkx});vWalk()},"Удалено")});
  document.querySelectorAll("[data-wke]").forEach(b=>b.onclick=()=>{const x=L.find(y=>y.id===b.dataset.wke);modal(`<h3>Запись обхода</h3><label class="f">Где</label><input id="e1" value="${esc(x.place)}"><label class="f">Что</label><input id="e2" value="${esc(x.material)}">
    <div class="g2x"><div><label class="f">Сколько</label><input id="e3" value="${esc(x.qty)}"></div><div><label class="f">Ед.</label><input id="e4" value="${esc(x.unit)}"></div></div><label class="f">Заметка</label><input id="e5" value="${esc(x.note)}">
    <div class="row" style="margin-top:12px"><button class="btn p grow" id="mok">СОХРАНИТЬ</button><button class="btn" data-close>Отмена</button></div>`,box=>{$("#mok",box).onclick=e=>act(e.target,async()=>{await api("POST","/api/vs/walk/save",{id:x.id,place:$("#e1",box).value,material:$("#e2",box).value,qty:$("#e3",box).value,unit:$("#e4",box).value,note:$("#e5",box).value});closeModal();vWalk()},"Сохранено")})});
  const rng=async()=>{const a=$("#wkf1").value,b=$("#wkf2").value;WK.from=a;WK.to=b;if(!a||!b||b<a)throw new Error("Проверьте даты отчёта.");const R=await all("walk_entries",`walk_date>="${a}"&&walk_date<="${b}"`,"walk_date,place,created");if(!R.length)throw new Error("За эти дни записей нет.");return [R,a,b]};
  $("#wkx1").onclick=e=>act(e.target,async()=>{const [R,a,b]=await rng();const T=XS.cC,r=[[{v:`Обход склада ${dmy(a)}${a!==b?" – "+dmy(b):""}`,s:XS.title}],[],["Дата","Место","Материал","Кол-во","Ед.","Заметка","Кто записал"].map(v=>({v,s:XS.head}))];
    R.forEach(x=>{const q=Number(String(x.qty).replace(",","."));r.push([{v:xlSerial(x.walk_date),s:XS.cD},{v:x.place,s:T},{v:x.material,s:T},{v:x.qty&&isFinite(q)?q:x.qty,s:XS.cN},{v:x.unit,s:T},{v:x.note,s:T},{v:uname(x.created_by),s:T}])});
    saveBlob(xlsxBlob([{name:"Обход",cols:[12,24,50,10,8,30,18],rows:r,merges:["A1:G1"],freeze:3}]),`Obhod_sklada_${a}.xlsx`)});
  $("#wkx2").onclick=e=>act(e.target,async()=>{const [R,a,b]=await rng();await wkCompare(R,a,b)})}
async function wkCompare(R,a,b){const key=t=>cNorm(t).replace(/\s+/g," ").trim();const qn=v=>{const n=Number(String(v||"").replace(/\s/g,"").replace(",","."));return isFinite(n)?n:0};
  const A=new Map();R.forEach(x=>{const k=key(x.material);const o=A.get(k)||{name:x.material,qty:0,unit:x.unit,places:new Set()};o.qty+=qn(x.qty);o.places.add(x.place);if(!o.unit)o.unit=x.unit;A.set(k,o)});
  const M=await all("mpz_stock","","name").catch(()=>[]);const MB=new Map();M.forEach(m=>{const k=key(m.name);const o=MB.get(k)||{name:m.name,qty:0,unit:m.unit,wh:new Set()};o.qty+=num(m.qty_end);o.wh.add(whShort(m.warehouse));MB.set(k,o)});
  const MT=[...MB.entries()].map(([k,o])=>({k,o,t:new Set(cToks(o.name))}));
  const best=k=>{if(MB.has(k))return MB.get(k);const t=cToks(k);if(!t.length)return null;let bo=null,bs=0;MT.forEach(m=>{const inter=t.filter(w=>m.t.has(w)).length;const sc=inter/Math.max(t.length,m.t.size);if(sc>bs){bs=sc;bo=m.o}});return bs>=.75?bo:null};
  const T=XS.cC,r=[[{v:`Обход склада и остатки 1С (МПЗ): ${dmy(a)}${a!==b?" – "+dmy(b):""}`,s:XS.title}],[],["Материал (обход)","Где видел","Посчитано","Ед.","Материал в 1С","Остаток 1С","Ед. 1С","Разница","Итог"].map(v=>({v,s:XS.head}))];
  let ok=0,lt=0,gt=0,no=0;
  [...A.values()].sort((x,y)=>x.name.localeCompare(y.name,"ru")).forEach(o=>{const m=best(key(o.name));let st,ss,df="";
    if(!m){st="Нет в 1С";ss=XS.sGr;no++}else{df=Math.round((o.qty-m.qty)*1000)/1000;if(Math.abs(df)<1e-9){st="Совпадает";ss=XS.cG;ok++}else if(df<0){st="Меньше, чем в 1С";ss=XS.cR;lt++}else{st="Больше, чем в 1С";ss=XS.sY;gt++}}
    r.push([{v:o.name,s:T},{v:[...o.places].join(", "),s:T},{v:o.qty,s:XS.cN},{v:o.unit||"",s:T},{v:m?m.name:"",s:T},{v:m?m.qty:"",s:XS.cN},{v:m?m.unit||"":"",s:T},{v:df,s:XS.cN},{v:st,s:ss}])});
  r.push([]);r.push([{v:`Совпадает: ${ok} · Меньше, чем в 1С: ${lt} · Больше: ${gt} · Нет в 1С: ${no}`,s:XS.lbl}]);
  saveBlob(xlsxBlob([{name:"Сравнение с 1С",cols:[44,26,11,8,44,11,8,10,18],rows:r,merges:["A1:I1"],freeze:3}]),`Obhod_vs_1C_${a}.xlsx`);toast(`Совпадает ${ok}, меньше ${lt}, больше ${gt}, нет в 1С ${no}`,"ok")}
