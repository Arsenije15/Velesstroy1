/* VELESSTROY — часть программы «Склад Велесстрой Монтаж» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
const MZK={in:["Приход","g","＋"],out:["Выдача","o","−"],ret:["Возврат","b","↩"],wo:["Списание","r","✕"],count:["Пересчёт","gr","="]};
const MZ={sec:"arm",q:"",low:false,from:"",to:""};
const mzW=()=>can.mz()&&S.user.role==="storekeeper";
const mzLow=x=>num(x.min_qty)>0&&num(x.qty)<num(x.min_qty);
const mzThumb=(x,ft,sz)=>x.photo?`<a href="/api/files/mz_items/${x.id}/${encodeURIComponent(x.photo)}?token=${ft}" target="_blank" rel="noopener"><img src="/api/files/mz_items/${x.id}/${encodeURIComponent(x.photo)}?thumb=240x240&token=${ft}" alt="фото" style="width:${sz||64}px;height:${sz||64}px;object-fit:cover;border-radius:8px"></a>`:`<div style="width:${sz||64}px;height:${sz||64}px;border-radius:8px;background:#eef1f5;display:flex;align-items:center;justify-content:center;font-size:${(sz||64)/2.4}px" title="нет фото">${MZS[x.section][1]}</div>`;
const mzFiles=(col,r,f,ft)=>(Array.isArray(r[f])?r[f]:r[f]?[r[f]]:[]).map(n=>/\.pdf$/i.test(n)?`<a class="btn sm" href="/api/files/${col}/${r.id}/${encodeURIComponent(n)}?token=${ft}" target="_blank" rel="noopener">📄 PDF</a>`:`<a href="/api/files/${col}/${r.id}/${encodeURIComponent(n)}?token=${ft}" target="_blank" rel="noopener"><img src="/api/files/${col}/${r.id}/${encodeURIComponent(n)}?thumb=240x240&token=${ft}" alt="" style="width:56px;height:56px;object-fit:cover;border-radius:6px;margin:2px"></a>`).join("");
async function mzItems(sec){return all("mz_items",sec?`section="${sec}"`:"","grp,name,size")}
function mzBeep(){try{const C=window.AudioContext||window.webkitAudioContext;const c=new C();[0,0.25,0.5].forEach((d,i)=>{const o=c.createOscillator(),g=c.createGain();o.type="square";o.frequency.value=i===2?1320:880;g.gain.setValueAtTime(0.18,c.currentTime+d);g.gain.exponentialRampToValueAtTime(0.001,c.currentTime+d+0.2);o.connect(g);g.connect(c.destination);o.start(c.currentTime+d);o.stop(c.currentTime+d+0.22)})}catch(_){}}
async function mzNtf(){const ev=[];let low=[];try{low=(await all("mz_items","min_qty>0","section,name")).filter(mzLow)}catch(_){}
  low.forEach(i=>ev.push({t:String(i.updated),kind:"mzlow",i}));
  const today=new Date(Date.now()+180*60000).toISOString().slice(0,10);
  try{(await all("mz_tasks",`status="open"&&due!=""&&due<="${today}"`,"due")).forEach(k=>ev.push({t:k.due+" 06:00:00.000Z",kind:"mztask",k}))}catch(_){}
  try{const d14=new Date(Date.now()-14*86400000).toISOString().replace("T"," ");(await all("broadcasts",`created>="${d14}"`,"-created")).forEach(b=>ev.push({t:b.created,kind:"bc",b}))}catch(_){}
  NTF.items=ev.sort((x,y)=>String(y.t).localeCompare(String(x.t)));NTF.loaded=true;
  const key="vs_mz_low_"+S.user.id;let was=[];try{was=JSON.parse(localStorage.getItem(key)||"[]")}catch(_){}
  const fresh=low.filter(i=>!was.includes(i.id));
  if(fresh.length){mzBeep();toast(`⚠ Ниже минимума: ${fresh.slice(0,3).map(i=>i.name+(i.size?" "+i.size:"")).join(", ")}${fresh.length>3?" и ещё "+(fresh.length-3):""}`,"err");
    try{if(window.Notification&&Notification.permission==="granted")new Notification("Склад Монтаж — ниже минимума",{body:fresh.map(i=>i.name).slice(0,5).join(", "),tag:"mzlow"})}catch(_){}}
  try{localStorage.setItem(key,JSON.stringify(low.map(i=>i.id)))}catch(_){}
  ntfPaint();return low}
async function vMz(){if(!can.mz())return;const ft=await fileToken();
  if(!MZ.demoChecked){MZ.demoChecked=1;MZ.demo=await mzDemoEnsure()}   // 1.9.33: пример данных — один раз, до первой настоящей таблицы
  const all0=await mzItems("");if(S.route!=="mz")return;const demoN=all0.filter(x=>x.demo).length;
  const cnt={},lowN={};all0.forEach(x=>{cnt[x.section]=(cnt[x.section]||0)+1;if(mzLow(x))lowN[x.section]=(lowN[x.section]||0)+1});
  const L=all0.filter(x=>(MZ.q?true:x.section===MZ.sec)&&(!MZ.low||mzLow(x))&&(!MZ.q||wmatch(MZ.q,x.search_lc||x.name)));const W=mzW();   // поиск — по всем разделам
  $("#main").innerHTML=`<div class="row" style="align-items:center;gap:8px;flex-wrap:wrap"><h1 class="grow" style="margin:0">Склад Велесстрой Монтаж</h1>
    ${"Notification" in window&&Notification.permission==="default"?`<button class="btn sm" id="mzntf">🔔 Включить уведомления</button>`:""}</div>
   <div class="row noprint" style="gap:6px;flex-wrap:wrap;margin:10px 0">${Object.keys(MZS).map(k=>`<button class="btn ${MZ.sec===k?"p":""}" data-mzs="${k}">${MZS[k][1]} ${MZS[k][0]} <span class="muted" style="${MZ.sec===k?"color:#fff":""}">${cnt[k]||0}</span>${lowN[k]?` <span class="pill r">${lowN[k]}</span>`:""}</button>`).join("")}</div>
   ${demoN?`<div class="banner yellow" style="margin-bottom:10px">👀 Сейчас показан <b>ПРИМЕР</b> — придуманные позиции, выдачи, накладные и заявка на закупку (${demoN} поз.), чтобы было видно, как всё работает. Пример исчезнет сам при первой загрузке вашей таблицы.${W?` <button class="btn sm" id="mzdemox">Убрать пример сейчас</button>`:""}</div>`:""}
   ${MZ.q?`<div class="muted" style="margin-bottom:6px">🔎 Поиск по всем разделам: найдено ${L.length}</div>`:""}
   ${MZ.sec==="mat"?`<div class="banner yellow" style="margin-bottom:10px">🧱 <b>Оперативка и МПЗ</b> подключим, когда пришлёте свои таблицы — у вас они другого вида. Отправьте пример: «📖 Инструкция» → «Отправить пример таблицы». Пока материал можно вести здесь как остальные разделы.</div>`:""}
   <div class="card noprint"><div class="row" style="gap:6px;flex-wrap:wrap;align-items:center"><input id="mzq" value="${esc(MZ.q)}" placeholder="🔎 наименование, размер, место, код" style="flex:1;min-width:200px">
    <label class="row" style="gap:6px;align-items:center;white-space:nowrap"><input type="checkbox" id="mzlo" ${MZ.low?"checked":""}> только ниже минимума</label></div>
    <div class="row" style="gap:6px;flex-wrap:wrap;margin-top:8px">${W?`<button class="btn p" id="mziss">📤 Выдача по накладной</button><button class="btn" id="mzpur">🛒 Заявка на закупку</button><button class="btn acc" id="mzadd">＋ Новая позиция</button><button class="btn" id="mzimp">⬆ Загрузить таблицу</button>`:""}<button class="btn" id="mzrep">⬇ Отчёты Excel</button></div></div>
   <div id="mzl">${L.length?L.map(x=>{const lo=mzLow(x);return `<div class="card" style="display:flex;gap:10px;align-items:center;padding:10px;margin-top:8px;${lo?"border-left:5px solid var(--r)":""}">
     ${mzThumb(x,ft)}<a href="#/mzitem/${x.id}" style="flex:1;min-width:0;color:inherit;text-decoration:none">${x.grp||MZ.q?`<div class="muted" style="font-size:12px">${MZ.q?MZS[x.section][1]+" "+MZS[x.section][0]+(x.grp?" · ":""):""}${esc(x.grp||"")}${x.demo?' · <span class="pill y" style="font-size:10px">ПРИМЕР</span>':""}</div>`:""}<b>${esc(x.name)}</b>${x.size?` <span class="pill gr">${esc(x.size)}</span>`:""}
      <div class="muted">${x.place?"📍 "+esc(x.place)+" · ":""}${num(x.min_qty)>0?"мин. "+fmtQ(x.min_qty)+" "+esc(x.unit||""):"минимум не задан"}${x.code?" · "+esc(x.code):""}</div></a>
     <div style="text-align:right;white-space:nowrap"><b style="font-size:20px;color:${lo?"var(--r)":"inherit"}">${fmtQ(x.qty)}</b> ${esc(x.unit||"")}${lo?`<div><span class="pill r">НИЖЕ МИНИМУМА</span></div>`:""}</div>
     ${W?`<div class="noprint" style="display:flex;flex-direction:column;gap:4px"><button class="btn sm g" data-mzm="in" data-id="${x.id}" title="Приход">＋</button><button class="btn sm" data-mzm="out" data-id="${x.id}" title="Выдача" style="background:#fff3e0">−</button></div>`:""}</div>`}).join(""):`<div class="card empty" style="margin-top:8px">${cnt[MZ.sec]?"Ничего не найдено":"В разделе пока нет позиций — добавьте или загрузите таблицу"}</div>`}</div>`;
  document.querySelectorAll("[data-mzs]").forEach(b=>b.onclick=()=>{MZ.sec=b.dataset.mzs;vMz()});
  let t=0;$("#mzq").oninput=e=>{clearTimeout(t);t=setTimeout(()=>{MZ.q=e.target.value.trim();vMz().then(()=>{const q=$("#mzq");if(q){q.focus();q.setSelectionRange(q.value.length,q.value.length)}})},400)};
  $("#mzlo").onchange=e=>{MZ.low=e.target.checked;vMz()};
  const nb=$("#mzntf");if(nb)nb.onclick=()=>Notification.requestPermission().then(()=>vMz());
  const ad=$("#mzadd");if(ad)ad.onclick=()=>mzItemForm(null,MZ.sec,()=>vMz());
  {const b=$("#mziss");if(b)b.onclick=()=>mzIssueForm();const c=$("#mzpur");if(c)c.onclick=()=>mzPurchaseForm();
   const dx=$("#mzdemox");if(dx)dx.onclick=()=>{if(confirm("Убрать пример данных (позиции, выдачи, документы с пометкой ПРИМЕР)?"))act(dx,async()=>{await api("POST","/api/vs/mz/demo",{action:"clear"});await vMz();mzNtf()},"Пример убран")}}
  const im=$("#mzimp");if(im)im.onclick=()=>mzImportForm();
  $("#mzrep").onclick=()=>mzReports();
  document.querySelectorAll("[data-mzm]").forEach(b=>b.onclick=()=>mzMoveForm(all0.find(x=>x.id===b.dataset.id),b.dataset.mzm,()=>vMz()))}
function mzItemForm(x,sec,done){const it=x||{section:sec,unit:"шт"};
  modal(`<h3>${x?"Позиция":"Новая позиция"} — ${MZS[it.section][1]} ${MZS[it.section][0]}</h3>
   <label class="f">Раздел</label><select id="mis">${Object.keys(MZS).map(k=>`<option value="${k}" ${k===it.section?"selected":""}>${MZS[k][0]}</option>`).join("")}</select>
   <label class="f">Группа (например: Опалубка стеновая, Спецодежда лето)</label><input id="mig" data-sug="mz_grp" value="${esc(it.grp||"")}">
   <label class="f">Наименование *</label><input id="min" value="${esc(it.name||"")}" placeholder="например: Щит опалубки 3000×1200">
   <div class="g2x"><div><label class="f">Размер / марка / диаметр</label><input id="miz" value="${esc(it.size||"")}" placeholder="d12, 104-108/170-176, 3000×1200"></div><div><label class="f">Ед. изм.</label><input id="miu" data-sug="mz_unit" value="${esc(it.unit||"")}"></div></div>
   <div class="g2x"><div><label class="f">Минимальный остаток (сигнал)</label><input id="mim" inputmode="decimal" value="${num(it.min_qty)>0?fmtQ(it.min_qty):""}" placeholder="0 — без сигнала"></div><div><label class="f">Место на складе</label><input id="mip" data-sug="mz_place" value="${esc(it.place||"")}"></div></div>
   <label class="f" id="minpw" style="display:${it.section==="mat"?"flex":"none"};gap:8px;align-items:center"><input type="checkbox" id="minp" ${it.nonproj?"checked":""} style="width:auto"> Непроектный материал — Монтаж закупает сам (попадает в заявку на закупку)</label>
   <label class="f">Код / инв. № / артикул</label><input id="mic" value="${esc(it.code||"")}">
   <label class="f">Примечание</label><input id="mio" value="${esc(it.note||"")}">
   <label class="f">Фото позиции</label><label class="btn acc" style="display:inline-flex">📷 ${x&&x.photo?"Заменить фото":"Сфотографировать / выбрать"}<input type="file" id="miph" accept="image/*" hidden></label> <span class="muted" id="miphn"></span>
   <div class="row" style="margin-top:12px"><button class="btn p grow" id="mok">СОХРАНИТЬ</button><button class="btn" data-close>Отмена</button></div>`,box=>{sugAttach(box);let ph=null;$("#mis",box).addEventListener("change",()=>{$("#minpw",box).style.display=$("#mis",box).value==="mat"?"flex":"none"});
   $("#miph",box).onchange=async e=>{const f=e.target.files[0];if(f){ph=await shrinkImg(f,2000).catch(()=>f);$("#miphn",box).textContent="📷 фото выбрано"}};
   $("#mok",box).onclick=e=>act(e.target,async()=>{const fd=new FormData();const v=s=>$(s,box).value.trim();if(!v("#min"))throw new Error("Укажите наименование.");
     fd.append("section",v("#mis"));fd.append("grp",v("#mig"));fd.append("name",v("#min"));fd.append("size",v("#miz"));fd.append("unit",v("#miu"));fd.append("place",v("#mip"));fd.append("code",v("#mic"));fd.append("note",v("#mio"));fd.append("nonproj",v("#mis")==="mat"&&$("#minp",box).checked?"true":"false");
     fd.append("min_qty",String(num(v("#mim").replace(",","."))||0));if(ph)fd.append("photo",ph);if(!x)fd.append("created_by",S.user.id);
     await api(x?"PATCH":"POST","/api/collections/mz_items/records"+(x?"/"+x.id:""),fd,true);closeModal();await done()},"Сохранено")})}
function mzMoveForm(x,kind,done){const k=MZK[kind];const arm=x.section==="arm"&&kind==="in";
  modal(`<h3>${k[2]} ${k[0]}: ${esc(x.name)}${x.size?" · "+esc(x.size):""}</h3><div class="muted">На складе: <b>${fmtQ(x.qty)} ${esc(x.unit||"")}</b>${num(x.min_qty)>0?" · минимум "+fmtQ(x.min_qty):""}</div>
   ${arm?`<div class="banner yellow" style="margin-top:6px">Арматура: приход сохраняется <b>только с фото груза и фото/сканом накладной</b>.</div>`:""}
   <label class="f">${kind==="count"?"Фактически на складе":"Количество"}, ${esc(x.unit||"")} *</label><input id="mvq" inputmode="decimal">
   ${kind==="out"||kind==="ret"?`<label class="f">${kind==="out"?"Кому выдано *":"Кто вернул"} (бригада / ФИО)</label><input id="mvw" data-sug="mz_who">`:""}
   ${kind==="in"?`<label class="f">№ накладной${arm?" *":""}</label><input id="mvd"><label class="f">Накладная (фото / скан / PDF)${arm?" *":""}</label><label class="btn" style="display:inline-flex">📄 Добавить накладную<input type="file" id="mvdf" accept="image/*,application/pdf" multiple hidden></label> <span class="muted" id="mvdn"></span>`:""}
   <label class="f">Фото${arm?" груза *":" (по желанию)"}</label><label class="btn acc" style="display:inline-flex">📷 Сфотографировать / выбрать<input type="file" id="mvp" accept="image/*" multiple hidden></label> <span class="muted" id="mvpn"></span>
   <label class="f">${kind==="wo"?"Причина списания *":"Примечание"}</label><input id="mvn">
   <div class="row" style="margin-top:12px"><button class="btn ${kind==="wo"?"r":"p"} grow" id="mok">${k[0].toUpperCase()}</button><button class="btn" data-close>Отмена</button></div>`,box=>{sugAttach(box);let ph=[],dc=[];
   $("#mvp",box).onchange=async e=>{ph=[];for(const f of e.target.files)ph.push(await shrinkImg(f,2000).catch(()=>f));$("#mvpn",box).textContent=ph.length?`📷 ${ph.length} фото`:""};
   const df=$("#mvdf",box);if(df)df.onchange=async e=>{dc=[];for(const f of e.target.files)dc.push(/pdf/i.test(f.type)?f:await shrinkImg(f,2600).catch(()=>f));$("#mvdn",box).textContent=dc.length?`📄 ${dc.length}`:""};
   $("#mok",box).onclick=e=>act(e.target,async()=>{const fd=new FormData();fd.append("item",x.id);fd.append("kind",kind);fd.append("qty",$("#mvq",box).value.replace(",","."));fd.append("created_by",S.user.id);
     const w=$("#mvw",box);if(w)fd.append("who",w.value.trim());const d=$("#mvd",box);if(d)fd.append("doc_no",d.value.trim());fd.append("note",$("#mvn",box).value.trim());
     ph.forEach(f=>fd.append("photos",f));dc.forEach(f=>fd.append("doc_files",f));
     await api("POST","/api/collections/mz_moves/records",fd,true);closeModal();await done();mzNtf()},k[0]+" записан")})}
async function vMzItem(id){if(!can.mz())return;const x=await api("GET","/api/collections/mz_items/records/"+id);const M=await all("mz_moves",`item="${id}"`,"-created");const ft=await fileToken();if(!S.route.startsWith("mzitem"))return;
  const W=mzW();const lo=mzLow(x);
  $("#main").innerHTML=`<div class="row noprint"><a class="btn sm" href="#/mz">← ${MZS[x.section][0]}</a></div>
   <div class="card" style="display:flex;gap:14px;flex-wrap:wrap;align-items:flex-start">${mzThumb(x,ft,160)}<div style="flex:1;min-width:220px">${x.grp?`<div class="muted">${esc(x.grp)}</div>`:""}<h1 style="margin:2px 0">${esc(x.name)}${x.size?` <span class="pill gr">${esc(x.size)}</span>`:""}</h1>
    <div style="font-size:26px;margin:6px 0"><b style="color:${lo?"var(--r)":"inherit"}">${fmtQ(x.qty)}</b> ${esc(x.unit||"")} ${lo?'<span class="pill r">НИЖЕ МИНИМУМА</span>':""}</div>
    <div class="muted">${num(x.min_qty)>0?"Минимум: "+fmtQ(x.min_qty)+" "+esc(x.unit||""):"Минимум не задан"}${x.place?" · 📍 "+esc(x.place):""}${x.code?" · код "+esc(x.code):""}</div>${x.note?`<div class="muted">${esc(x.note)}</div>`:""}
    ${W?`<div class="row noprint" style="gap:6px;flex-wrap:wrap;margin-top:10px">${Object.keys(MZK).map(k=>`<button class="btn sm ${k==="in"?"g":k==="wo"?"r":""}" data-mzk="${k}">${MZK[k][2]} ${MZK[k][0]}</button>`).join("")}<button class="btn sm p" id="mziss1">📤 В накладную</button><button class="btn sm" id="mzed">✎ Изменить / фото</button>${num(x.qty)===0?`<button class="btn sm" id="mzdel">🗑 Убрать позицию</button>`:""}</div>`:""}</div></div>
   ${mzBuy(x)?"":`<div class="card" id="mzsup" style="margin-top:10px"><b>🏗 Снабжение от Велесстроя</b> <span class="muted">— ${x.section==="mat"?"проектный материал":MZS[x.section][0].toLowerCase()} не закупается, приходит по заявкам</span><div class="muted" style="margin-top:6px">Загрузка…</div></div>`}
   <h2>Движение (${M.length})</h2>${M.map(m=>`<div class="card" style="padding:10px;margin-top:6px"><span class="pill ${MZK[m.kind][1]}">${MZK[m.kind][0].toUpperCase()}</span> <b>${m.kind==="count"?"= "+fmtQ(m.qty):(m.kind==="in"||m.kind==="ret"?"+":"−")+fmtQ(m.qty)} ${esc(x.unit||"")}</b> → остаток <b>${fmtQ(m.balance)}</b>
     <span class="muted"> · ${dt(m.created)} · ${esc(uname(m.created_by))}</span>${m.who?`<div>👷 ${esc(m.who)}</div>`:""}${m.doc_no?`<div>📄 Накладная № ${esc(m.doc_no)}</div>`:""}${m.note?`<div class="muted">${esc(m.note)}</div>`:""}
     ${m.doc?`<div>📤 <a href="#/mzdoc/${m.doc}">Накладная на выдачу</a></div>`:""}<div>${mzFiles("mz_moves",m,"doc_files",ft)}${mzFiles("mz_moves",m,"photos",ft)}</div></div>`).join("")||'<div class="card empty">Движения пока не было</div>'}`;
  document.querySelectorAll("[data-mzk]").forEach(b=>b.onclick=()=>mzMoveForm(x,b.dataset.mzk,()=>vMzItem(id)));
  const ed=$("#mzed");if(ed)ed.onclick=()=>mzItemForm(x,x.section,()=>vMzItem(id));
  {const b=$("#mziss1");if(b)b.onclick=()=>mzIssueForm([{item:id}])}
  if(!mzBuy(x))mzSupply(x)
  const dl=$("#mzdel");if(dl)dl.onclick=()=>{if(confirm("Убрать позицию из списка?"))act(dl,async()=>{await api("POST","/api/vs/mz/item/remove",{id});location.hash="#/mz"},"Позиция убрана")}}
async function mzSupply(x){const box=$("#mzsup");if(!box)return;let r;try{r=await api("GET","/api/vs/mz/supply/"+x.id)}catch(e){box.querySelector(".muted:last-child").textContent="Не удалось получить данные: "+e.message;return}
  if(!$("#mzsup"))return;const u=esc(x.unit||"");
  box.innerHTML=`<div class="row" style="align-items:center;gap:8px;flex-wrap:wrap"><b class="grow">🏗 Снабжение от Велесстроя</b><button class="btn sm" id="supx">⬇ Excel</button></div>
   <div class="muted">${x.section==="mat"?"Проектный материал":MZS[x.section][0]} Монтаж не закупает — получает по заявкам со склада Велесстроя.</div>
   <div class="row" style="gap:10px;flex-wrap:wrap;margin:10px 0">
    <div class="card" style="flex:1;min-width:150px;padding:10px"><div class="muted">Остаток в МПЗ Велесстроя</div><div style="font-size:22px"><b>${fmtQ(r.mpz_qty)}</b></div><div class="muted">${r.mpz.length} строк${r.mpz[0]&&r.mpz[0].period?" · "+esc(r.mpz[0].period):""}</div></div>
    <div class="card" style="flex:1;min-width:150px;padding:10px"><div class="muted">Заказано Монтажом по заявкам</div><div style="font-size:22px"><b>${fmtQ(r.ordered)}</b></div><div class="muted">${r.req.length} строк заявок</div></div>
    <div class="card" style="flex:1;min-width:150px;padding:10px"><div class="muted">Выдано Монтажу</div><div style="font-size:22px"><b style="color:var(--g)">${fmtQ(r.issued)}</b></div><div class="muted">не выдано: ${fmtQ(Math.max(0,r.ordered-r.issued))}</div></div></div>
   ${r.mpz.length?`<details><summary>МПЗ: ${r.mpz.length} строк</summary><div class="tw"><table><tr><th>Наименование (1С)</th><th>Код</th><th>Склад</th><th>Остаток</th></tr>${r.mpz.map(m=>`<tr><td>${esc(m.name)}</td><td>${esc(m.code)}</td><td>${esc(m.warehouse)}</td><td><b>${fmtQ(m.qty)}</b> ${esc(m.unit)}</td></tr>`).join("")}</table></div></details>`:'<div class="muted">В последней выгрузке МПЗ такой позиции не найдено.</div>'}
   ${r.req.length?`<details open><summary>Заявки Монтажа: ${r.req.length}</summary><div class="tw"><table><tr><th>Заявка</th><th>Дата</th><th>Материал в заявке</th><th>Заказано</th><th>Выдано</th><th>Объект</th></tr>${r.req.map(q=>`<tr><td>№ ${esc(q.number)}</td><td>${dmy(q.date)}</td><td>${esc(q.material)}</td><td>${fmtQ(q.ordered)} ${esc(q.unit)}</td><td><b style="color:${q.issued>=q.ordered?"var(--g)":"inherit"}">${fmtQ(q.issued)}</b>${q.issued_at?` <span class="muted">${dmy(q.issued_at)}</span>`:""}</td><td class="muted">${esc(q.object)}</td></tr>`).join("")}</table></div></details>`:'<div class="muted">Заявок Монтажа на эту позицию не найдено.</div>'}`;
  $("#supx").onclick=()=>{const T=XS.cC;const rr=[[{v:`Снабжение: ${x.name}${x.size?" "+x.size:""}`,s:XS.title}],[{v:`Остаток в МПЗ: ${fmtQ(r.mpz_qty)} · заказано по заявкам: ${fmtQ(r.ordered)} · выдано: ${fmtQ(r.issued)} · не выдано: ${fmtQ(Math.max(0,r.ordered-r.issued))}`,s:T}],[],
     ["Заявка","Дата","Материал в заявке","Ед.","Заказано","Выдано","Дата выдачи","Объект","Получатель"].map(v=>({v,s:XS.head}))];
    r.req.forEach(q=>rr.push([{v:q.number,s:T},{v:dmy(q.date),s:T},{v:q.material,s:T},{v:q.unit,s:T},{v:q.ordered,s:XS.cN},{v:q.issued,s:q.issued>=q.ordered?XS.cG:XS.sY},{v:q.issued_at?dmy(q.issued_at):"",s:T},{v:q.object,s:T},{v:q.recipient,s:T}]));
    const mm=[[{v:"Остатки МПЗ Велесстроя",s:XS.title}],[],["Наименование (1С)","Код","Склад","Ед.","Остаток"].map(v=>({v,s:XS.head}))];r.mpz.forEach(m=>mm.push([{v:m.name,s:T},{v:m.code,s:T},{v:m.warehouse,s:T},{v:m.unit,s:T},{v:m.qty,s:XS.cN}]));
    saveBlob(xlsxBlob([{name:"По заявкам",cols:[12,11,44,7,11,11,12,26,28],rows:rr,merges:["A1:I1","A2:I2"],freeze:4},{name:"МПЗ",cols:[50,14,26,7,12],rows:mm,merges:["A1:E1"],freeze:3}]),`Snabzhenie_${(x.name+" "+(x.size||"")).trim().replace(/[^\wа-яё]+/gi,"_")}.xlsx`)}}
async function mzParse(f){const x=await readXlsx(f);const out=[];
  for(const sh of x.sheets){const rows=await x.rows(sh);let hi=-1,H=[];
    for(let i=0;i<Math.min(rows.length,20);i++){const r=(rows[i]||[]).map(c=>String(c==null?"":c).replace(/\s+/g," ").trim().toLowerCase());if(r.some(c=>/наименование/.test(c))&&r.some(c=>/^(остаток|количество|кол-во|факт|наличие)/.test(c))){hi=i;H=r;break}}
    if(hi<0)continue;const fi=re=>H.findIndex(h=>re.test(h));
    const ci={name:fi(/наименование/),size:fi(/^размер|марка|диаметр/),unit:fi(/^ед/),qty:H.findIndex(h=>/^остаток/.test(h))>=0?H.findIndex(h=>/^остаток/.test(h)):fi(/^(количество|кол-во|факт|наличие)/),min:fi(/мин/),grp:fi(/^(группа|сезон|уточнение|вид)/),place:fi(/^место/),code:fi(/^(код|инв|артикул)/)};
    let g="";for(let i=hi+1;i<rows.length;i++){const r=rows[i]||[];const v=k=>ci[k]>=0?r[ci[k]]:"";const nm=xlStr(v("name"));if(ci.grp>=0&&xlStr(v("grp")))g=xlStr(v("grp"));if(!nm)continue;
      const q=v("qty");out.push({sheet:sh.name,grp:g||"",name:nm,size:xlStr(v("size")),unit:xlStr(v("unit")),qty:q===""||q==null?"":typeof q==="number"?q:xlStr(q),min:v("min")===""?"":v("min"),place:xlStr(v("place")),code:xlStr(v("code"))})}}
  return out}
function mzImportForm(){modal(`<h3>⬆ Загрузить таблицу</h3><div class="muted">Excel (.xlsx) — первая строка с заголовками: <b>Наименование</b>, Размер, Ед., <b>Остаток</b> (или Количество / Факт), Мин. остаток, Место, Группа, Код. Можно несколько листов (как в таблице СИЗ — все листы с размерами). Позиции с тем же наименованием и размером обновятся, новые добавятся, остаток станет как в таблице (запишется «пересчёт»). <b>Первая загрузка убирает пример данных.</b></div>
   <label class="f">Раздел</label><select id="mzis">${Object.keys(MZS).map(k=>`<option value="${k}" ${k===MZ.sec?"selected":""}>${MZS[k][0]}</option>`).join("")}</select>
   <label class="btn acc" style="display:inline-flex;margin-top:10px">📂 Выбрать файл<input type="file" id="mzif" accept=".xlsx" hidden></label><div id="mzip" class="muted" style="margin-top:8px"></div>
   <div class="row" style="margin-top:12px"><button class="btn p grow" id="mok" disabled>ЗАГРУЗИТЬ</button><button class="btn" data-close>Отмена</button></div>`,box=>{let R=[],fn="";
   $("#mzif",box).onchange=e=>{const f=e.target.files[0];if(!f)return;fn=f.name;act(null,async()=>{R=await mzParse(f);const sh=[...new Set(R.map(r=>r.sheet))];
     $("#mzip",box).innerHTML=R.length?`Найдено строк: <b>${R.length}</b> (листы: ${sh.map(esc).join(", ")})<br>Например: ${R.slice(0,3).map(r=>esc(r.name+(r.size?" "+r.size:"")+" — "+(r.qty===""?"?":r.qty))).join("; ")}`:"Не нашёл строк — проверьте заголовки (нужны «Наименование» и «Остаток»/«Количество»).";$("#mok",box).disabled=!R.length})};
   $("#mok",box).onclick=e=>act(e.target,async()=>{const sec=$("#mzis",box).value;let s={created:0,updated:0,counted:0,demo:false};
     for(let i=0;i<R.length;i+=1000){$("#mzip",box).textContent=`Загружаю ${Math.min(i+1000,R.length)} из ${R.length}…`;const j=await api("POST","/api/vs/mz/import",{section:sec,rows:R.slice(i,i+1000),file_name:fn});s.created+=j.created;s.updated+=j.updated;s.counted+=j.counted;if(j.demo_cleared)s.demo=true}
     closeModal();MZ.sec=sec;await vMz();await mzNtf();toast(`${s.demo?"Пример данных убран. ":""}Новых позиций: ${s.created}, обновлено: ${s.updated}, остаток изменён: ${s.counted}`,"ok")})})}
function mzTemplate(sec){const T=XS.cC;const ex={arm:[["Арматура А500С","d12","т",12.5,5,"Площадка 1","",""],["Арматура А240","d8","т",3,1,"Площадка 1","",""]],
  scaf:[["Опалубка стеновая","Щит 3000×1200","шт",120,40,"Площадка 2",""],["Леса рамные","Рама 2000×1000","шт",300,100,"Площадка 3",""]],
  tool:[["Электроинструмент","Перфоратор Makita HR2470","","шт",6,2,"Контейнер 1","ИНВ-0123"],["Ручной инструмент","Кувалда 5 кг","","шт",10,3,"Контейнер 1",""]],
  cons:[["Сварка","Электроды УОНИ 13/55","d3","кг",80,20,"Контейнер 2",""],["Абразив","Круг отрезной","125×1,2","шт",500,100,"Контейнер 2",""]],
  siz:[["Спецодежда лето","Костюм Рабочий (лето)","104-108/170-176","компл",49,20,"Склад СИЗ",""],["Средства защиты головы","Каска для рабочих оранжевая","","шт",273,100,"Склад СИЗ",""]],
  mat:[["","Бетон В25","","м3",0,"","",""],["","Песок строительный","","т",12,5,"Площадка 4",""]]}[sec]||[];
  const H=["Группа","Наименование","Размер","Ед.","Остаток","Мин. остаток","Место","Код / инв. №"];
  const rows=[[{v:`Пример таблицы — ${MZS[sec][0]} (Склад Велесстрой Монтаж)`,s:XS.title}],[{v:"Заполняйте с 4-й строки. Обязательно: Наименование и Остаток. Одинаковое наименование + размер = одна позиция.",s:T}],[],H.map(v=>({v,s:XS.head}))];
  ex.forEach(r=>{const a=sec==="arm"||sec==="scaf"?["",...r]:r;rows.push(a.slice(0,8).map((v,i)=>({v,s:i===4||i===5?XS.cN:T})))});
  saveBlob(xlsxBlob([{name:MZS[sec][0].slice(0,30),cols:[22,40,18,8,10,12,16,14],rows,merges:["A1:H1","A2:H2"],freeze:4}]),`Primer_${sec}.xlsx`)}
async function mzReports(){const d=new Date(Date.now()+180*60000);const iso=x=>x.toISOString().slice(0,10);if(!MZ.from){MZ.to=iso(d);MZ.from=iso(new Date(d.getTime()-7*864e5))}
  modal(`<h3>⬇ Отчёты Excel</h3>
   <button class="btn p" id="mzr1" style="width:100%;margin-top:6px">📊 Остатки по всем разделам (ниже минимума — красным)</button>
   <div class="g2x" style="margin-top:12px"><div><label class="f">С</label><input id="mzf" type="date" value="${MZ.from}"></div><div><label class="f">По</label><input id="mzt" type="date" value="${MZ.to}"></div></div>
   <button class="btn" id="mzr2" style="width:100%;margin-top:6px">🔁 Движение за период + выдано по бригадам</button>
   <div class="row" style="margin-top:12px"><button class="btn grow" data-close>Закрыть</button></div>`,box=>{
   $("#mzr1",box).onclick=e=>act(e.target,async()=>{const I=await mzItems("");const T=XS.cC;const sheets=[];
     const low=I.filter(mzLow);const H=["Раздел","Группа","Наименование","Размер","Ед.","Остаток","Мин.","Не хватает","Место","Код","Фото"];
     const mk=(title,list)=>{const r=[[{v:title,s:XS.title}],[{v:"На "+dt(new Date().toISOString())+" · позиций: "+list.length,s:T}],[],H.map(v=>({v,s:XS.head}))];
       list.forEach(x=>{const lo=mzLow(x);r.push([{v:MZS[x.section][0],s:T},{v:x.grp,s:T},{v:x.name,s:T},{v:x.size,s:T},{v:x.unit,s:T},{v:num(x.qty),s:lo?XS.cR:XS.cN},{v:num(x.min_qty)||"",s:XS.cN},{v:lo?Math.round((num(x.min_qty)-num(x.qty))*1000)/1000:"",s:lo?XS.cR:XS.cN},{v:x.place,s:T},{v:x.code,s:T},{v:x.photo?"есть":"нет",s:x.photo?XS.cG:T}])});return r};
     sheets.push({name:"Ниже минимума",cols:[16,22,44,16,7,10,8,11,16,12,7],rows:mk("НИЖЕ МИНИМУМА — заказать / пополнить",low),merges:["A1:K1"],freeze:4});
     Object.keys(MZS).forEach(k=>{const l=I.filter(x=>x.section===k);if(l.length)sheets.push({name:MZS[k][0].slice(0,30),cols:[16,22,44,16,7,10,8,11,16,12,7],rows:mk("Остатки — "+MZS[k][0],l),merges:["A1:K1"],freeze:4})});
     saveBlob(xlsxBlob(sheets),`Sklad_Montazh_ostatki_${iso(d)}.xlsx`)});
   $("#mzr2",box).onclick=e=>act(e.target,async()=>{const a=$("#mzf",box).value,b=$("#mzt",box).value;if(!a||!b||b<a)throw new Error("Проверьте даты.");MZ.from=a;MZ.to=b;
     const Mv=await all("mz_moves",`created>="${a} 00:00:00"&&created<="${b} 23:59:59"`,"created","item");if(!Mv.length)throw new Error("За эти дни движения нет.");const T=XS.cC;
     const KS={in:XS.cG,out:XS.sY,ret:XS.cC,wo:XS.cR,count:T};
     const r1=[[{v:`Движение ${dmy(a)} – ${dmy(b)}`,s:XS.title}],[],["Дата","Раздел","Наименование","Размер","Операция","Кол-во","Ед.","Остаток после","Кому / кто","Накладная","Фото","Примечание","Записал"].map(v=>({v,s:XS.head}))];
     Mv.forEach(m=>{const x=(m.expand||{}).item||{};r1.push([{v:dt(m.created),s:T},{v:MZS[x.section]?MZS[x.section][0]:"",s:T},{v:x.name,s:T},{v:x.size,s:T},{v:MZK[m.kind][0],s:KS[m.kind]},{v:num(m.qty),s:XS.cN},{v:x.unit,s:T},{v:num(m.balance),s:XS.cN},{v:m.who,s:T},{v:m.doc_no+((m.doc_files||[]).length?" (скан)":""),s:T},{v:(m.photos||[]).length||"",s:XS.cN},{v:m.note,s:T},{v:uname(m.created_by),s:T}])});
     const G={};Mv.filter(m=>m.kind==="out").forEach(m=>{const x=(m.expand||{}).item||{};const k=(m.who||"—")+"|"+x.id;(G[k]=G[k]||{who:m.who||"—",x,q:0,n:0});G[k].q+=num(m.qty);G[k].n++});
     const r2=[[{v:`Выдано по бригадам ${dmy(a)} – ${dmy(b)}`,s:XS.title}],[],["Кому","Раздел","Наименование","Размер","Выдано","Ед.","Раз"].map(v=>({v,s:XS.head}))];
     Object.values(G).sort((p,q)=>p.who.localeCompare(q.who,"ru")).forEach(g=>r2.push([{v:g.who,s:T},{v:MZS[g.x.section]?MZS[g.x.section][0]:"",s:T},{v:g.x.name,s:T},{v:g.x.size,s:T},{v:Math.round(g.q*1000)/1000,s:XS.cN},{v:g.x.unit,s:T},{v:g.n,s:XS.cN}]));
     saveBlob(xlsxBlob([{name:"Движение",cols:[16,14,40,14,11,9,6,11,20,16,6,24,16],rows:r1,merges:["A1:M1"],freeze:3},{name:"Выдано по бригадам",cols:[24,14,40,14,10,6,6],rows:r2,merges:["A1:G1"],freeze:3}]),`Sklad_Montazh_dvizhenie_${a}_${b}.xlsx`)})})}
async function vMzTasks(){if(!can.mz())return;const L=await all("mz_tasks","",'status,due,-created').catch(()=>[]);const TP=await all("mz_topics","","title").catch(()=>[]);const ft=await fileToken();if(S.route!=="mztasks")return;
  const today=new Date(Date.now()+180*60000).toISOString().slice(0,10);const W=mzW();const tn=id=>{const t=TP.find(x=>x.id===id);return t?t.title:""};
  const card=k=>{const late=k.status==="open"&&k.due&&k.due<today;return `<div class="card" style="padding:10px;margin-top:8px;${late?"border-left:5px solid var(--r)":k.status==="done"?"opacity:.75":""}">
    <div class="row" style="gap:8px;align-items:flex-start"><div style="flex:1;min-width:0"><b>${esc(k.title)}</b> ${k.status==="done"?'<span class="pill g">ВЫПОЛНЕНО</span>':late?'<span class="pill r">ПРОСРОЧЕНО</span>':'<span class="pill y">В РАБОТЕ</span>'}
     <div class="muted">${k.due?"⏰ до "+dmy(k.due)+" · ":""}${k.place?"📍 "+esc(k.place)+" · ":""}${k.topic?"☰ "+esc(tn(k.topic))+" · ":""}${esc(uname(k.created_by))}, ${dt(k.created)}</div>
     ${k.people?`<div>👷 ${esc(k.people)}</div>`:""}${k.tech?`<div>🚜 ${esc(k.tech)}</div>`:""}${k.note?`<div class="muted">${esc(k.note)}</div>`:""}${k.result?`<div>✅ ${esc(k.result)} <span class="muted">${esc(k.done_at?dt(k.done_at):"")}</span></div>`:""}
     <div>${mzFiles("mz_tasks",k,"photos",ft)}</div></div>
     ${W&&k.status==="open"?`<button class="btn sm g" data-mtd="${k.id}">✔ Выполнено</button>`:""}${W?`<button class="btn sm" data-mte="${k.id}">✎</button>`:""}</div></div>`};
  const op=L.filter(k=>k.status!=="done"),dn=L.filter(k=>k.status==="done").slice(0,30);
  $("#main").innerHTML=`<div class="row" style="align-items:center"><h1 class="grow">Задачи — люди и техника</h1>${W?`<button class="btn acc" id="mtn">＋ Задача</button>`:""}</div>
   <h2>В работе (${op.length})</h2>${op.map(card).join("")||'<div class="card empty">Нет задач в работе</div>'}<h2>Выполнено</h2>${dn.map(card).join("")||'<div class="card empty">—</div>'}`;
  const n=$("#mtn");if(n)n.onclick=()=>mzTaskForm(null,TP,vMzTasks);
  document.querySelectorAll("[data-mte]").forEach(b=>b.onclick=()=>mzTaskForm(L.find(k=>k.id===b.dataset.mte),TP,vMzTasks));
  document.querySelectorAll("[data-mtd]").forEach(b=>b.onclick=()=>{const k=L.find(x=>x.id===b.dataset.mtd);modal(`<h3>✔ Выполнено: ${esc(k.title)}</h3><label class="f">Результат</label><textarea id="mtr" placeholder="что сделано"></textarea>
    <label class="f">Фото результата</label><label class="btn acc" style="display:inline-flex">📷 Добавить фото<input type="file" id="mtp" accept="image/*" multiple hidden></label> <span class="muted" id="mtpn"></span>
    <div class="row" style="margin-top:12px"><button class="btn g grow" id="mok">ВЫПОЛНЕНО</button><button class="btn" data-close>Отмена</button></div>`,box=>{let ph=[];
    $("#mtp",box).onchange=async e=>{ph=[];for(const f of e.target.files)ph.push(await shrinkImg(f,2000).catch(()=>f));$("#mtpn",box).textContent=ph.length?`📷 ${ph.length}`:""};
    $("#mok",box).onclick=e=>act(e.target,async()=>{const fd=new FormData();fd.append("status","done");fd.append("result",$("#mtr",box).value.trim());fd.append("done_at",new Date().toISOString().replace("T"," "));ph.forEach(f=>fd.append("photos+",f));
      await api("PATCH","/api/collections/mz_tasks/records/"+k.id,fd,true);closeModal();vMzTasks()},"Задача выполнена")})})}
function mzTaskForm(k,TP,done){const t=k||{};const topicOpts=TP.map(x=>`<option value="${x.id}" ${t.topic===x.id?"selected":""}>${x.parent?"— ":""}${esc(x.title)}</option>`).join("");
  modal(`<h3>${k?"Задача":"Новая задача"}</h3><label class="f">Что сделать *</label><input id="mtt" value="${esc(t.title||"")}" placeholder="например: Разгрузить арматуру, перенести щиты на секцию 2">
   <label class="f">Люди (через запятую)</label><input id="mtpp" data-sug="mz_people" value="${esc(t.people||"")}" placeholder="бригада Иванова, стропальщик Петров">
   <label class="f">Техника</label><input id="mtte" data-sug="mz_tech" value="${esc(t.tech||"")}" placeholder="кран КС-45717, погрузчик">
   <div class="g2x"><div><label class="f">Где</label><input id="mtpl" data-sug="mz_place" value="${esc(t.place||"")}"></div><div><label class="f">Срок</label><input id="mtdu" type="date" value="${esc(t.due||"")}"></div></div>
   <label class="f">Тема</label><select id="mttp"><option value="">— без темы —</option>${topicOpts}</select>
   <label class="f">Подробности</label><textarea id="mtno">${esc(t.note||"")}</textarea>
   <div class="row" style="margin-top:12px"><button class="btn p grow" id="mok">СОХРАНИТЬ</button><button class="btn" data-close>Отмена</button></div>`,box=>{sugAttach(box);
   $("#mok",box).onclick=e=>act(e.target,async()=>{const v=s=>$(s,box).value.trim();if(!v("#mtt"))throw new Error("Напишите, что сделать.");
     const d={title:v("#mtt"),people:v("#mtpp"),tech:v("#mtte"),place:v("#mtpl"),due:v("#mtdu"),topic:v("#mttp"),note:v("#mtno")};if(!k){d.status="open";d.created_by=S.user.id}
     await api(k?"PATCH":"POST","/api/collections/mz_tasks/records"+(k?"/"+k.id:""),d);closeModal();done()},"Сохранено")})}
async function vMzTopics(){if(!can.mz())return;const TP=await all("mz_topics","","-updated").catch(()=>[]);if(S.route!=="mztopics")return;const W=mzW();
  const top=TP.filter(t=>!t.parent),sub=p=>TP.filter(t=>t.parent===p);
  $("#main").innerHTML=`<div class="row" style="align-items:center"><h1 class="grow">Темы и подтемы</h1>${W?`<button class="btn acc" id="mtpn">＋ Тема</button>`:""}</div>
   ${top.map(t=>`<div class="card" style="padding:10px;margin-top:8px"><a href="#/mztopic/${t.id}" style="color:inherit"><b>☰ ${esc(t.title)}</b></a> ${t.status==="closed"?'<span class="pill gr">ЗАКРЫТА</span>':""}<span class="muted"> · ${dt(t.updated)}</span>
     ${sub(t.id).map(s=>`<div style="margin:6px 0 0 18px"><a href="#/mztopic/${s.id}">↳ ${esc(s.title)}</a> ${s.status==="closed"?'<span class="pill gr">ЗАКРЫТА</span>':""}</div>`).join("")}</div>`).join("")||'<div class="card empty">Тем пока нет</div>'}`;
  const n=$("#mtpn");if(n)n.onclick=()=>mzTopicForm(null,vMzTopics)}
function mzTopicForm(parent,done){modal(`<h3>${parent?"Подтема к «"+esc(parent.title)+"»":"Новая тема"}</h3><label class="f">Название *</label><input id="mtpt"><label class="f">Описание</label><textarea id="mtpd"></textarea>
   <div class="row" style="margin-top:12px"><button class="btn p grow" id="mok">СОЗДАТЬ</button><button class="btn" data-close>Отмена</button></div>`,box=>{
   $("#mok",box).onclick=e=>act(e.target,async()=>{const t=$("#mtpt",box).value.trim();if(!t)throw new Error("Напишите название.");
     const r=await api("POST","/api/collections/mz_topics/records",{title:t,note:$("#mtpd",box).value.trim(),status:"open",parent:parent?parent.id:"",created_by:S.user.id});closeModal();done(r)},"Создано")})}
async function vMzTopic(id){if(!can.mz())return;const t=await api("GET","/api/collections/mz_topics/records/"+id);const [P,SB,TK]=await Promise.all([all("mz_posts",`topic="${id}"`,"created"),all("mz_topics",`parent="${id}"`,"title"),all("mz_tasks",`topic="${id}"`,"status,due")]);
  const par=t.parent?await api("GET","/api/collections/mz_topics/records/"+t.parent).catch(()=>null):null;const ft=await fileToken();if(!S.route.startsWith("mztopic"))return;const W=mzW();
  $("#main").innerHTML=`<div class="row noprint"><a class="btn sm" href="${par?"#/mztopic/"+par.id:"#/mztopics"}">← ${par?esc(par.title):"Темы"}</a></div>
   <h1>${par?`<span class="muted">${esc(par.title)} ›</span> `:""}${esc(t.title)} ${t.status==="closed"?'<span class="pill gr">ЗАКРЫТА</span>':""}</h1>${t.note?`<div class="muted">${esc(t.note)}</div>`:""}
   ${W?`<div class="row noprint" style="gap:6px;margin:8px 0;flex-wrap:wrap">${!t.parent?`<button class="btn sm" id="mtsub">＋ Подтема</button>`:""}<button class="btn sm" id="mttask">＋ Задача по теме</button><button class="btn sm" id="mtcl">${t.status==="closed"?"Открыть снова":"Закрыть тему"}</button></div>`:""}
   ${SB.length?`<h3>Подтемы</h3>${SB.map(s=>`<div><a href="#/mztopic/${s.id}">↳ ${esc(s.title)}</a> ${s.status==="closed"?'<span class="pill gr">ЗАКРЫТА</span>':""}</div>`).join("")}`:""}
   ${TK.length?`<h3>Задачи</h3>${TK.map(k=>`<div>${k.status==="done"?"✅":"⏳"} ${esc(k.title)}${k.due?` <span class="muted">до ${dmy(k.due)}</span>`:""}</div>`).join("")}`:""}
   <h3>Сообщения</h3>${P.map(p=>`<div class="card" style="padding:10px;margin-top:6px"><div class="muted">${esc(uname(p.created_by))} · ${dt(p.created)}</div><div style="white-space:pre-wrap">${esc(p.text)}</div><div>${mzFiles("mz_posts",p,"photos",ft)}</div></div>`).join("")||'<div class="muted">Пока нет</div>'}
   ${W?`<div class="card noprint" style="margin-top:10px"><textarea id="mpt" placeholder="Написать… (что сделано, что нужно, вопросы)"></textarea><div class="row" style="gap:6px;margin-top:6px"><label class="btn">📷 Фото / PDF<input type="file" id="mpp" accept="image/*,application/pdf" multiple hidden></label><span class="muted" id="mppn"></span><button class="btn p grow" id="mps">ОТПРАВИТЬ</button></div></div>`:""}`;
  if(!W)return;let ph=[];
  $("#mpp").onchange=async e=>{ph=[];for(const f of e.target.files)ph.push(/pdf/i.test(f.type)?f:await shrinkImg(f,2000).catch(()=>f));$("#mppn").textContent=ph.length?`📎 ${ph.length}`:""};
  $("#mps").onclick=e=>act(e.target,async()=>{const tx=$("#mpt").value.trim();if(!tx&&!ph.length)throw new Error("Напишите текст или добавьте фото.");const fd=new FormData();fd.append("topic",id);fd.append("text",tx);fd.append("created_by",S.user.id);ph.forEach(f=>fd.append("photos",f));
    await api("POST","/api/collections/mz_posts/records",fd,true);await api("PATCH","/api/collections/mz_topics/records/"+id,{note:t.note});vMzTopic(id)},"Отправлено");
  const sb=$("#mtsub");if(sb)sb.onclick=()=>mzTopicForm(t,r=>{location.hash="#/mztopic/"+r.id});
  $("#mttask").onclick=async()=>{const TP=await all("mz_topics","","title");mzTaskForm({topic:id},TP,()=>vMzTopic(id))};
  $("#mtcl").onclick=e=>act(e.target,async()=>{await api("PATCH","/api/collections/mz_topics/records/"+id,{status:t.status==="closed"?"open":"closed"});vMzTopic(id)})}
function vMzHelp(){if(!can.mz())return;const W=mzW();
  const sec=(k,txt)=>`<div class="card" style="margin-top:8px"><h3 style="margin-top:0">${MZS[k][1]} ${MZS[k][0]}</h3><div>${txt}</div><button class="btn sm" data-mzt="${k}" style="margin-top:6px">⬇ Пример таблицы</button></div>`;
  $("#main").innerHTML=`<h1>📖 Инструкция — Склад Велесстрой Монтаж</h1>
   <div class="card"><h3 style="margin-top:0">Как это устроено</h3><ol style="margin:0;padding-left:20px;line-height:1.6">
    <li><b>Позиция</b> — то, что лежит на складе: наименование, размер/марка, единица, <b>фото</b>, место, <b>минимальный остаток</b>.</li>
    <li><b>Остаток</b> программа считает сама по движению: <b>＋ Приход</b>, <b>− Выдача</b> (кому — бригада/ФИО), <b>↩ Возврат</b> (леса, опалубка, инструмент вернулись), <b>✕ Списание</b> (с причиной), <b>= Пересчёт</b> (инвентаризация).</li>
    <li>К каждой операции — <b>фото</b>, к приходу — <b>накладная</b> (фото/скан/PDF). <b>Арматура: приход без фото груза и накладной не сохраняется.</b></li>
    <li><b>Минимальный остаток</b>: как только остаток стал меньше — 🔔 со звуком и позиция красная. Включите уведомления кнопкой «🔔 Включить уведомления» на странице склада.</li>
    <li><b>Таблица</b>: «⬆ Загрузить таблицу» — позиции добавятся/обновятся, остаток станет как в таблице (запишется «пересчёт»). Удобно для начального остатка и сверки.</li>
    <li><b>Задачи</b> — кто (люди), чем (техника), где, к какому сроку; по выполнении — результат и фото. Просрочено — красным и в 🔔.</li>
    <li><b>Темы и подтемы</b> — обсуждение по участку/вопросу с фото и документами; к теме можно привязать задачи.</li>
    <li><b>Отчёты Excel</b>: остатки по разделам (ниже минимума — отдельный лист), движение за период, выдано по бригадам.</li>
    <li><b>📤 Выдача по накладной</b> — несколько позиций одному получателю за раз: программа подсказывает получателей, работы и позиции (начните писать — «арм», «щит», «электр…»), проверяет остаток и оформляет <b>накладную</b> (PDF на подпись и Excel). Номер — сам (ВН-0001…).</li>
    <li><b>🛒 Заявка на закупку</b> — только <b>расходники, инструмент и непроектный материал</b> (у материала — отметка «Непроектный» в карточке). Арматура, проектный материал, СИЗ, леса и опалубка не закупаются: в их карточке блок «Снабжение от Велесстроя» — остаток в МПЗ и сколько Монтаж заказал и получил по заявкам (с Excel). Что нужно купить; кнопка «Добавить всё, что ниже минимума». Готовый документ — PDF и Excel на подпись (Составил / Согласовал / Утвердил), статус «Отправлена» / «Подписана», к нему — скан с подписями.</li>
    <li><b>Журнал</b> — весь приход и расход за период с фильтрами (раздел, операция, кому) и поиском; вкладка «Числится за получателями» — что сейчас на руках у каждой бригады.</li>
    <li><b>Поиск</b> на странице «Склад» ищет сразу по всем разделам.</li>
    <li><b>📐 Нормативы</b> — расход материала на единицу работ (введите вид работ и объём — программа посчитает, сколько нужно, сравнит с остатком и нехватку отправит в заявку на закупку) и нормы выдачи (сколько бригаде на 30 дней; при выдаче сверх нормы — предупреждение). Таблицу нормативов можно загрузить из Excel.</li>
    <li><b>🗣 Переводчик</b> — готовые фразы для выдачи инструмента на узбекском, таджикском, киргизском, сербском и английском; «Показать крупно» — человеку на экране телефона.</li>
    <li><b>Пример данных</b> — придуманные позиции, выдачи и документы с пометкой «ПРИМЕР», чтобы было видно, как всё выглядит. Исчезают сами при первой загрузке вашей таблицы (или кнопкой «Убрать пример сейчас»).</li></ol></div>
   <h2>Что присылать каждое утро</h2><div class="card"><ol style="margin:0;padding-left:20px;line-height:1.6"><li><b>Оперативка</b> и <b>МПЗ</b> (остатки 1С) — пока пришлите пример (ниже), подключим загрузку под ваш вид.</li>
    <li><b>СИЗ</b> — ваша таблица по размерам (листы «Размерный ряд…», «Прочее» и т.д.) → «⬆ Загрузить таблицу», раздел СИЗ. Программа сама найдёт листы с колонками «Наименование товара», «Размер», «Остаток».</li>
    <li>Если вели учёт в Excel — таблицы по арматуре, лесам/опалубке, инструменту, расходникам по примерам ниже. Дальше — движение прямо в программе.</li></ol></div>
   <h2>Разделы и примеры таблиц</h2>
   ${sec("arm","Марка и диаметр в «Размер» (d12, d16). Ед. — т или м. Приход — только с фото и накладной.")}
   ${sec("scaf","Каждый элемент отдельно: щиты, стойки, балки, рамы, ригели, замки, домкраты — с размером. Выдача на участок/бригаду, возврат — когда вернули.")}
   ${sec("tool","Электро- и ручной инструмент. Инвентарный № — в «Код». Выдача под бригаду/ФИО, возврат. Фото — чтобы все одинаково называли.")}
   ${sec("cons","Электроды, круги, диски, крепёж, смазка. Минимальный остаток — чтобы не закончилось внезапно.")}
   ${sec("siz","Наименование + размер (104-108/170-176, 42). Группа — Спецодежда лето/зима, Средства защиты головы и т.п.")}
   ${sec("mat","Оперативка и МПЗ — подключим под ваш вид. Пока можно вести материал вручную.")}
   ${W?`<h2>Отправить пример таблицы</h2><div class="card"><div class="muted">Оперативка, МПЗ, PDF заявки — то, что у вас отличается. Мы посмотрим и подключим.</div>
    <div class="g2x"><div><label class="f">Что это</label><select id="msk"><option>Оперативка</option><option>МПЗ (остатки 1С)</option><option>PDF заявки</option><option>Другое</option></select></div><div><label class="f">Комментарий</label><input id="msn"></div></div>
    <label class="btn acc" style="display:inline-flex;margin-top:8px">📤 Выбрать файл и отправить<input type="file" id="msf" hidden></label></div>`:""}
   <h2>Что можно добавить дальше</h2><div class="card"><ul style="margin:0;padding-left:20px;line-height:1.6"><li>QR-наклейки на стеллажи и инструмент — сканируешь телефоном и сразу «выдать/вернуть».</li><li>Карточка бригады: что за ней числится (инструмент, леса), с напоминанием вернуть.</li><li>Заявка на пополнение одним нажатием из листа «Ниже минимума».</li><li>Ежедневный отчёт руководителю в 8:00 автоматически.</li><li>Инвентаризация с телефона по местам хранения.</li></ul></div>`;
  document.querySelectorAll("[data-mzt]").forEach(b=>b.onclick=()=>mzTemplate(b.dataset.mzt));
  const sf=$("#msf");if(sf)sf.onchange=e=>{const f=e.target.files[0];e.target.value="";if(!f)return;act(null,async()=>{const fd=new FormData();fd.append("kind",$("#msk").value);fd.append("note",$("#msn").value.trim());fd.append("file",/^image\//.test(f.type)?await shrink(f):f);fd.append("created_by",S.user.id);
    await api("POST","/api/collections/mz_samples/records",fd,true)},"Пример отправлен — спасибо!")}}
const mzBuy=x=>x&&(x.section==="cons"||x.section==="tool"||(x.section==="mat"&&x.nonproj));
const MZD={kind:"issue",q:""};
const MZJ={from:"",to:"",sec:"",kind:"",who:"",q:"",tab:"moves"};
const mzItemLabel=x=>`${x.name}${x.size?" "+x.size:""} · ${MZS[x.section][0]} · остаток ${fmtQ(x.qty)} ${x.unit||""}`;
async function mzDemoEnsure(){if(!mzW())return null;try{let st=await api("GET","/api/vs/mz/demo");if(!st.seeded){await api("POST","/api/vs/mz/demo",{action:"seed"});st=await api("GET","/api/vs/mz/demo")}return st}catch(_){return null}}
function mzDocNum(d){return (d.kind==="issue"?"Накладная на выдачу № ":"Заявка на закупку № ")+d.number}
async function mzIssueForm(pre){const I=await mzItems("");await sugFresh(["mz_who","mz_basis","mz_lnote","mz_org"]);const byL=new Map(I.map(x=>[mzItemLabel(x),x]));
  let rows=(pre&&pre.length?pre:[{}]).map(p=>({item:p.item||"",qty:p.qty||"",note:""}));
  modal(`<h3>📤 Выдача по накладной</h3><div class="muted">Кому выдаёте и что — программа подсказывает получателей, работы и позиции, которые уже были. После сохранения — накладная для подписи (PDF и Excel).</div>
   <label class="f">Кому выдано * (бригада / ФИО / организация)</label><input id="iwho" data-sug="mz_who" placeholder="Бригада Иванова (монолит, секция 2)">
   <label class="f">Основание / на какие работы</label><input id="ibas" data-sug="mz_basis" placeholder="Армирование стен, секция 2">
   <datalist id="ildl">${I.map(x=>`<option value="${esc(mzItemLabel(x))}">`).join("")}</datalist>
   <div id="irows" style="margin-top:10px"></div><button class="btn sm" id="iadd">＋ Ещё позиция</button>
   <label class="f">Примечание</label><input id="inote">
   <div class="row" style="margin-top:12px"><button class="btn p grow" id="mok">ВЫДАТЬ И ОФОРМИТЬ НАКЛАДНУЮ</button><button class="btn" data-close>Отмена</button></div>`,box=>{sugAttach(box);box.querySelector(".box").classList.add("wide");
   const draw=()=>{$("#irows",box).innerHTML=rows.map((r,i)=>{const x=I.find(y=>y.id===r.item);return `<div class="mzr i">
     <span class="muted nn">${i+1}.</span><input class="it" data-ii="${i}" list="ildl" value="${x?esc(mzItemLabel(x)):""}" placeholder="🔎 начните писать: арматура d12, щит, электроды…">
     <input class="q" data-iq="${i}" inputmode="decimal" value="${esc(r.qty)}" placeholder="кол-во"><span class="muted u">${x?esc(x.unit||""):""}</span>
     <input class="n" data-in="${i}" data-sug="mz_lnote" value="${esc(r.note)}" placeholder="примечание"><button class="btn sm x" data-ix="${i}" aria-label="Убрать строку">✕</button>
     ${x&&num(r.qty)>num(x.qty)?`<div class="pill r w">На складе только ${fmtQ(x.qty)} ${esc(x.unit||"")}</div>`:""}</div>`}).join("");
     sugAttach($("#irows",box));
     box.querySelectorAll("[data-ii]").forEach(inp=>inp.onchange=()=>{const x=byL.get(inp.value);rows[+inp.dataset.ii].item=x?x.id:"";setTimeout(()=>{draw();const q=box.querySelector(`[data-iq="${inp.dataset.ii}"]`);if(q&&x)q.focus()})});   // перерисовка — после blur, иначе «node … no longer a child»
     box.querySelectorAll("[data-iq]").forEach(inp=>inp.onchange=()=>{rows[+inp.dataset.iq].qty=inp.value.replace(",",".");setTimeout(draw)});
     box.querySelectorAll("[data-in]").forEach(inp=>inp.oninput=()=>{rows[+inp.dataset.in].note=inp.value});
     box.querySelectorAll("[data-ix]").forEach(b=>b.onclick=()=>{rows.splice(+b.dataset.ix,1);if(!rows.length)rows=[{}];draw()})};
   draw();$("#iadd",box).onclick=()=>{rows.push({});draw();const l=box.querySelectorAll("[data-ii]");l[l.length-1].focus()};
   $("#mok",box).onclick=e=>act(e.target,async()=>{box.querySelectorAll("[data-iq]").forEach(inp=>rows[+inp.dataset.iq].qty=inp.value.replace(",","."));
     const L=rows.filter(r=>r.item&&num(r.qty)>0);if(!L.length)throw new Error("Выберите позицию из подсказки и укажите количество.");
     {const ow=await mzNormWarn($("#iwho",box).value.trim(),L,I);if(ow.length&&!confirm("СВЕРХ НОРМЫ ВЫДАЧИ:\n"+ow.map(o=>`${o.it.name}${o.it.size?" "+o.it.size:""}: за ${o.D} дн. уже выдано ${fmtQ(o.got)} + сейчас ${fmtQ(o.add)} при норме ${fmtQ(o.n.qty)} ${o.n.unit||""}`).join("\n")+"\n\nВыдать всё равно?"))throw new Error("Выдача отменена — сверх нормы.")}
     const r=await api("POST","/api/vs/mz/issue",{who:$("#iwho",box).value.trim(),basis:$("#ibas",box).value.trim(),note:$("#inote",box).value.trim(),lines:L});
     closeModal();location.hash="#/mzdoc/"+r.id;mzNtf()},"Выдано, накладная оформлена")})}
async function mzPurchaseForm(pre,basis){const I=(await mzItems("")).filter(mzBuy);await sugFresh(["mz_pbasis","mz_org","mz_unit"]);const byL=new Map(I.map(x=>[mzItemLabel(x),x]));let rows=pre&&pre.length?pre.map(x=>Object.assign({},x)):[{}];   // 1.9.37: строки из расчёта по нормам
  const d5=new Date(Date.now()+180*60000+5*864e5).toISOString().slice(0,10);
  modal(`<h3>🛒 Заявка на закупку</h3><div class="muted">Впишите, что нужно купить. Позицию со склада выберите из подсказки — подставятся размер, единица и остаток; новое — пишите как есть. После сохранения — Excel и PDF на подпись.</div>
   <div class="banner yellow" style="margin-top:8px">Закупаются только <b>расходники, инструмент и непроектный материал</b>. Арматура, проектный материал, СИЗ, леса и опалубка приходят по заявкам со склада Велесстроя — их остаток в МПЗ и что выдано видно в карточке позиции.</div>
   <div class="g2x"><div><label class="f">Для чего / основание</label><input id="pbas" data-sug="mz_pbasis" placeholder="Пополнение до минимума, секция 3" value="${esc(basis||"")}"></div><div><label class="f">Нужно к дате</label><input id="pneed" type="date" value="${d5}"></div></div>
   <label class="f">Организация (в шапку документа)</label><input id="porg" data-sug="mz_org" placeholder="ООО «ВелесстройМонтаж»">
   <datalist id="pldl">${I.map(x=>`<option value="${esc(mzItemLabel(x))}">`).join("")}</datalist>
   <div class="row" style="gap:6px;margin-top:10px;flex-wrap:wrap"><button class="btn sm acc" id="plow">⚠ Добавить всё, что ниже минимума</button><button class="btn sm" id="padd">＋ Строка</button></div>
   <div id="prows" style="margin-top:8px"></div>
   <label class="f">Примечание</label><input id="pnote">
   <div class="row" style="margin-top:12px"><button class="btn p grow" id="mok">СОХРАНИТЬ ЗАЯВКУ</button><button class="btn" data-close>Отмена</button></div>`,box=>{sugAttach(box);box.querySelector(".box").classList.add("wide");
   const draw=()=>{$("#prows",box).innerHTML=rows.map((r,i)=>`<div class="mzr p">
     <span class="muted nn">${i+1}.</span><input class="it" data-pn="${i}" list="pldl" value="${esc(r.name||"")}" placeholder="наименование">
     <input class="sz" data-ps="${i}" value="${esc(r.size||"")}" placeholder="размер / марка"><input class="un" data-pu="${i}" data-sug="mz_unit" value="${esc(r.unit||"")}" placeholder="ед.">
     <input class="q" data-pq="${i}" inputmode="decimal" value="${esc(r.qty||"")}" placeholder="кол-во">
     <input class="n" data-pt="${i}" value="${esc(r.note||"")}" placeholder="для чего"><button class="btn sm x" data-px="${i}" aria-label="Убрать строку">✕</button>
     ${r.stock!==undefined&&r.stock!==""&&r.stock!==null?`<div class="muted w" style="font-size:12px">на складе сейчас: ${fmtQ(r.stock)} ${esc(r.unit||"")}</div>`:""}</div>`).join("");
     sugAttach($("#prows",box));
     const sync=()=>box.querySelectorAll("[data-pn]").forEach(inp=>{const i=+inp.dataset.pn;const g=s=>box.querySelector(`[data-${s}="${i}"]`).value.trim();rows[i]=Object.assign(rows[i],{size:g("ps"),unit:g("pu"),qty:g("pq").replace(",","."),note:g("pt")})});
     box.querySelectorAll("[data-pn]").forEach(inp=>inp.onchange=()=>{sync();const i=+inp.dataset.pn,x=byL.get(inp.value);if(x)rows[i]={item:x.id,name:x.name,size:x.size,unit:x.unit,stock:x.qty,qty:rows[i].qty,note:rows[i].note};else rows[i].name=inp.value.trim();setTimeout(draw)});
     box.querySelectorAll("[data-px]").forEach(b=>b.onclick=()=>{sync();rows.splice(+b.dataset.px,1);if(!rows.length)rows=[{}];draw()});
     box.__sync=sync};
   draw();
   $("#padd",box).onclick=()=>{box.__sync();rows.push({});draw()};
   $("#plow",box).onclick=()=>{box.__sync();rows=rows.filter(r=>r.name);I.filter(mzLow).forEach(x=>{if(!rows.some(r=>r.item===x.id))rows.push({item:x.id,name:x.name,size:x.size,unit:x.unit,stock:x.qty,qty:String(Math.ceil((num(x.min_qty)*2-num(x.qty))*10)/10),note:"ниже минимума"})});if(!rows.length)rows=[{}];draw()};
   $("#mok",box).onclick=e=>act(e.target,async()=>{box.__sync();const L=rows.filter(r=>r.name&&num(r.qty)>0);if(!L.length)throw new Error("Добавьте хотя бы одну строку: наименование и количество.");
     const r=await api("POST","/api/vs/mz/purchase",{basis:$("#pbas",box).value.trim(),need_by:$("#pneed",box).value,org:$("#porg",box).value.trim(),note:$("#pnote",box).value.trim(),lines:L});
     closeModal();location.hash="#/mzdoc/"+r.id},"Заявка сохранена")})}
const MZST={draft:["Черновик","gr"],sent:["Отправлена","y"],signed:["Подписана","g"],done:["Выдано","g"]};
async function vMzDocs(){if(!can.mz())return;const L=await all("mz_docs",`kind="${MZD.kind}"`,"-created").catch(()=>[]);if(S.route!=="mzdocs")return;const W=mzW();
  const R=L.filter(d=>!MZD.q||wmatch(MZD.q,d.search_lc||""));
  $("#main").innerHTML=`<div class="row" style="align-items:center;gap:8px;flex-wrap:wrap"><h1 class="grow" style="margin:0">Документы</h1>${W?`<button class="btn acc" id="dni">📤 Выдача по накладной</button><button class="btn" id="dnp">🛒 Заявка на закупку</button>`:""}</div>
   <div class="row noprint" style="gap:6px;margin:10px 0"><button class="btn ${MZD.kind==="issue"?"p":""}" data-dk="issue">📤 Накладные на выдачу</button><button class="btn ${MZD.kind==="purchase"?"p":""}" data-dk="purchase">🛒 Заявки на закупку</button></div>
   <input id="dq" value="${esc(MZD.q)}" placeholder="🔎 номер, кому, материал, основание">
   <div id="dl">${R.map(d=>{const ln=jarr(d.lines);return `<a class="card" href="#/mzdoc/${d.id}" style="display:block;padding:12px;margin-top:8px;color:inherit;text-decoration:none">
     <b>${esc(mzDocNum(d))}</b> <span class="muted">от ${dmy(d.doc_date)}</span> <span class="pill ${MZST[d.status||"draft"][1]}">${MZST[d.status||"draft"][0].toUpperCase()}</span>${d.demo?' <span class="pill y">ПРИМЕР</span>':""}
     <div>${d.kind==="issue"?"👷 "+esc(d.who):"🎯 "+esc(d.basis||"—")}${d.need_by?` · нужно к ${dmy(d.need_by)}`:""}</div>
     <div class="muted">${ln.length} поз.: ${ln.slice(0,4).map(l=>esc(l.name+(l.size?" "+l.size:"")+" — "+fmtQ(l.qty)+" "+(l.unit||""))).join("; ")}${ln.length>4?"…":""}</div></a>`}).join("")||'<div class="card empty" style="margin-top:8px">Документов пока нет</div>'}</div>`;
  document.querySelectorAll("[data-dk]").forEach(b=>b.onclick=()=>{MZD.kind=b.dataset.dk;vMzDocs()});
  let t=0;$("#dq").oninput=e=>{clearTimeout(t);t=setTimeout(()=>{MZD.q=e.target.value.trim();vMzDocs().then(()=>{const q=$("#dq");if(q){q.focus();q.setSelectionRange(q.value.length,q.value.length)}})},400)};
  const a=$("#dni");if(a)a.onclick=()=>mzIssueForm();const b=$("#dnp");if(b)b.onclick=()=>mzPurchaseForm()}
function mzDocHtml(d){const ln=jarr(d.lines);const iss=d.kind==="issue";const org=d.org||"ООО «ВелесстройМонтаж»";
  return `<div class="mzdoc"><div style="display:flex;justify-content:space-between;align-items:flex-start;gap:20px"><div><b>${esc(org)}</b><div class="sm">Склад площадки</div></div><div class="sm" style="text-align:right">${iss?"Форма: накладная на внутреннее перемещение / выдачу":"Форма: заявка на закупку ТМЦ"}</div></div>
   <h1>${iss?"НАКЛАДНАЯ НА ВЫДАЧУ":"ЗАЯВКА НА ЗАКУПКУ"} № ${esc(d.number)}</h1><div class="c">от ${dmy(d.doc_date)}</div>
   <table class="hd"><tr><td>${iss?"Отправитель":"Заказчик"}:</td><td><b>Склад ${esc(org)}</b></td></tr>
    ${iss?`<tr><td>Получатель:</td><td><b>${esc(d.who)}</b></td></tr>`:""}<tr><td>${iss?"Основание":"Для чего"}:</td><td>${esc(d.basis||"—")}</td></tr>${!iss&&d.need_by?`<tr><td>Нужно к:</td><td><b>${dmy(d.need_by)}</b></td></tr>`:""}</table>
   <table class="t"><tr><th style="width:6%">№</th><th>Наименование</th><th style="width:16%">Размер / марка</th><th style="width:8%">Ед.</th><th style="width:11%">Кол-во</th>${iss?`<th style="width:13%">Инв. № / код</th>`:`<th style="width:11%">На складе</th>`}<th style="width:18%">${iss?"Примечание":"Для чего"}</th></tr>
    ${ln.map((l,i)=>`<tr><td class="c">${i+1}</td><td>${esc(l.name)}</td><td>${esc(l.size||"")}</td><td class="c">${esc(l.unit||"")}</td><td class="r"><b>${fmtQ(l.qty)}</b></td><td class="c">${iss?esc(l.code||""):l.stock===""||l.stock==null?"—":fmtQ(l.stock)}</td><td>${esc(l.note||"")}</td></tr>`).join("")}
    <tr><td colspan="4" class="r"><b>Итого позиций: ${ln.length}</b></td><td></td><td></td><td></td></tr></table>
   ${d.note?`<p>Примечание: ${esc(d.note)}</p>`:""}
   <div class="sg">${iss?`<div>Отпустил (кладовщик)<br><br>________________ / ________________</div><div>Получил<br><br>________________ / ________________</div>`
     :`<div>Составил (начальник склада)<br><br>________________ / ________________</div><div>Согласовал (руководитель проекта)<br><br>________________ / ________________</div><div>Утвердил<br><br>________________ / ________________</div>`}</div></div>`}
const MZDOC_CSS=`.mzdoc{font-family:Arial,sans-serif;font-size:11pt;color:#000}.mzdoc h1{text-align:center;font-size:15pt;margin:8mm 0 1mm;border:0;color:#000}.mzdoc .c{text-align:center}.mzdoc .r{text-align:right}.mzdoc .sm{font-size:9pt;color:#333}
 .mzdoc table.hd{margin:5mm 0}.mzdoc table.hd td{padding:1mm 3mm 1mm 0;border:0;font-size:11pt}.mzdoc table.t{width:100%;border-collapse:collapse;margin-top:3mm}.mzdoc table.t th,.mzdoc table.t td{border:1px solid #000;padding:1.5mm;font-size:10pt;color:#000;background:#fff}.mzdoc table.t th{background:#eee;text-transform:none;letter-spacing:0}
 .mzdoc .sg{display:flex;justify-content:space-between;gap:10mm;margin-top:14mm;font-size:10pt}`;
function mzDocPrint(d){let box=$("#prt");if(box)box.remove();box=document.createElement("div");box.id="prt";
  box.innerHTML=`<div class="pfbar noprint"><button class="btn acc" id="pfGo">🖨 Печать / сохранить в PDF</button><button class="btn" id="pfX">Закрыть</button></div><div class="pfpage">${mzDocHtml(d)}</div>`;
  document.body.appendChild(box);let st=$("#prtcss");if(!st){st=document.createElement("style");st.id="prtcss";document.head.appendChild(st)}
  st.textContent=`@page{size:A4 portrait;margin:12mm}#prt{position:fixed;inset:0;z-index:95;background:#4b5563;overflow:auto;padding:8px}.pfbar{position:sticky;top:0;display:flex;gap:8px;padding:6px 0 10px;z-index:2}
   .pfpage{background:#fff;width:210mm;min-height:297mm;margin:0 auto;padding:12mm;box-shadow:0 4px 20px rgba(0,0,0,.4)}${MZDOC_CSS}
   @media print{body.printing>*:not(#prt){display:none!important}#prt{position:static;background:#fff;padding:0;overflow:visible}.pfbar{display:none!important}.pfpage{width:auto;min-height:0;margin:0;padding:0;box-shadow:none}}`;
  document.body.classList.add("printing");$("#pfX").onclick=()=>{box.remove();document.body.classList.remove("printing")};$("#pfGo").onclick=()=>window.print()}
function mzDocExcel(d){const ln=jarr(d.lines);const iss=d.kind==="issue";const T=XS.cC;const org=d.org||"ООО «ВелесстройМонтаж»";
  const r=[[{v:`${iss?"НАКЛАДНАЯ НА ВЫДАЧУ":"ЗАЯВКА НА ЗАКУПКУ"} № ${d.number} от ${dmy(d.doc_date)}`,s:XS.title}],[{v:org+(iss?" · получатель: "+d.who:"")+(d.basis?" · "+(iss?"основание: ":"для чего: ")+d.basis:"")+(d.need_by?" · нужно к "+dmy(d.need_by):""),s:T}],[],
    ["№","Наименование","Размер / марка","Ед.","Кол-во",iss?"Инв. № / код":"На складе",iss?"Примечание":"Для чего"].map(v=>({v,s:XS.head}))];
  ln.forEach((l,i)=>r.push([{v:i+1,s:XS.cN},{v:l.name,s:T},{v:l.size||"",s:T},{v:l.unit||"",s:T},{v:num(l.qty),s:XS.cN},{v:iss?(l.code||""):(l.stock===""||l.stock==null?"":num(l.stock)),s:iss?T:(l.stock!==""&&l.stock!=null?XS.cN:T)},{v:l.note||"",s:T}]));
  r.push([]);r.push([{v:iss?"Отпустил: ________________":"Составил: ________________",s:T},{v:"",s:T},{v:iss?"Получил: ________________":"Согласовал: ________________",s:T}]);if(!iss)r.push([{v:"Утвердил: ________________",s:T}]);
  saveBlob(xlsxBlob([{name:iss?"Накладная":"Заявка на закупку",cols:[6,44,18,8,10,14,26],rows:r,merges:["A1:G1","A2:G2"],freeze:4}]),`${iss?"Nakladnaya":"Zayavka_zakupka"}_${d.number}.xlsx`)}
async function vMzDoc(id){if(!can.mz())return;const d=await api("GET","/api/collections/mz_docs/records/"+id);const ft=d.files&&d.files.length?await fileToken():"";if(!S.route.startsWith("mzdoc"))return;const W=mzW();
  $("#main").innerHTML=`<div class="row noprint"><a class="btn sm" href="#/mzdocs">← Документы</a></div>
   <div class="row" style="align-items:center;gap:8px;flex-wrap:wrap;margin:8px 0"><h1 class="grow" style="margin:0">${esc(mzDocNum(d))}</h1>${d.demo?'<span class="pill y">ПРИМЕР</span>':""}<span class="pill ${MZST[d.status||"draft"][1]}">${MZST[d.status||"draft"][0].toUpperCase()}</span></div>
   <div class="row noprint" style="gap:6px;flex-wrap:wrap"><button class="btn p" id="dpr">🖨 PDF / печать</button><button class="btn" id="dxl">⬇ Excel</button>
    ${W&&d.kind==="purchase"?`<select id="dst">${["draft","sent","signed"].map(s=>`<option value="${s}" ${d.status===s?"selected":""}>${MZST[s][0]}</option>`).join("")}</select>`:""}
    ${W?`<label class="btn">📎 Приложить подписанный скан<input type="file" id="dfl" accept="image/*,application/pdf" multiple hidden></label>`:""}</div>
   ${d.files&&d.files.length?`<div style="margin-top:8px"><b>Подписанные сканы:</b> ${mzFiles("mz_docs",d,"files",ft)}</div>`:""}
   <div class="card" style="margin-top:10px;overflow:auto"><style>${MZDOC_CSS}</style>${mzDocHtml(d)}</div>`;
  $("#dpr").onclick=()=>mzDocPrint(d);$("#dxl").onclick=()=>mzDocExcel(d);
  const s=$("#dst");if(s)s.onchange=()=>act(s,async()=>{await api("PATCH","/api/collections/mz_docs/records/"+id,{status:s.value});vMzDoc(id)},"Статус изменён");
  const f=$("#dfl");if(f)f.onchange=e=>{const fs=[...e.target.files];e.target.value="";if(!fs.length)return;act(null,async()=>{const fd=new FormData();for(const x of fs)fd.append("files+",/pdf/i.test(x.type)?x:await shrinkImg(x,2600).catch(()=>x));
    if(d.kind==="purchase"&&d.status!=="signed")fd.append("status","signed");await api("PATCH","/api/collections/mz_docs/records/"+id,fd,true);vMzDoc(id)},"Скан приложен")}}
async function vMzJournal(){if(!can.mz())return;const now=new Date(Date.now()+180*60000);const iso=x=>x.toISOString().slice(0,10);if(!MZJ.from){MZJ.to=iso(now);MZJ.from=iso(new Date(now.getTime()-30*864e5))}
  const f=[`created>="${MZJ.from} 00:00:00"`,`created<="${MZJ.to} 23:59:59"`];if(MZJ.kind)f.push(`kind="${MZJ.kind}"`);if(MZJ.sec)f.push(`item.section="${MZJ.sec}"`);
  const Mv=MZJ.tab==="moves"?await all("mz_moves",f.join("&&"),"-created","item,doc").catch(()=>[]):[];
  const H=MZJ.tab==="hold"?await all("mz_moves",`(kind="out"||kind="ret")&&who!=""`,"created","item").catch(()=>[]):[];
  if(S.route!=="mzjournal")return;
  const flt=m=>{const x=(m.expand||{}).item||{};return (!MZJ.who||wmatch(MZJ.who,m.who||""))&&(!MZJ.q||wmatch(MZJ.q,[x.name,x.size,x.code,m.who,m.doc_no,m.note,(m.expand&&m.expand.doc||{}).number].join(" ")))};
  const R=Mv.filter(flt);const sum={};R.forEach(m=>sum[m.kind]=(sum[m.kind]||0)+1);
  const hold={};H.forEach(m=>{const x=(m.expand||{}).item;if(!x)return;const k=m.who+"|"+x.id;const o=hold[k]=hold[k]||{who:m.who,x,q:0,last:m.created};o.q+=m.kind==="out"?num(m.qty):-num(m.qty);o.last=m.created});
  const HL=Object.values(hold).filter(o=>o.q>1e-9&&(!MZJ.who||wmatch(MZJ.who,o.who))&&(!MZJ.q||wmatch(MZJ.q,o.x.name+" "+o.x.size))).sort((a,b)=>a.who.localeCompare(b.who,"ru")||a.x.name.localeCompare(b.x.name,"ru"));
  $("#main").innerHTML=`<h1>Журнал прихода и расхода</h1>
   <div class="row noprint" style="gap:6px;margin-bottom:8px"><button class="btn ${MZJ.tab==="moves"?"p":""}" data-jt="moves">🔁 Движение</button><button class="btn ${MZJ.tab==="hold"?"p":""}" data-jt="hold">👷 Числится за получателями</button></div>
   <div class="card noprint"><div class="row" style="gap:6px;flex-wrap:wrap;align-items:flex-end">
    ${MZJ.tab==="moves"?`<div><label class="f">С</label><input id="jf" type="date" value="${MZJ.from}"></div><div><label class="f">По</label><input id="jt" type="date" value="${MZJ.to}"></div>
    <div><label class="f">Раздел</label><select id="js"><option value="">все</option>${Object.keys(MZS).map(k=>`<option value="${k}" ${MZJ.sec===k?"selected":""}>${MZS[k][0]}</option>`).join("")}</select></div>
    <div><label class="f">Операция</label><select id="jk"><option value="">все</option>${Object.keys(MZK).map(k=>`<option value="${k}" ${MZJ.kind===k?"selected":""}>${MZK[k][0]}</option>`).join("")}</select></div>`:""}
    <div style="flex:1;min-width:160px"><label class="f">Кому / от кого</label><input id="jw" data-sug="mz_who" value="${esc(MZJ.who)}"></div>
    <div style="flex:2;min-width:200px"><label class="f">Поиск</label><input id="jq" value="${esc(MZJ.q)}" placeholder="🔎 позиция, размер, № накладной, документ"></div>
    <button class="btn p" id="jgo">ПОКАЗАТЬ</button><button class="btn" id="jx">⬇ Excel</button></div></div>
   ${MZJ.tab==="moves"?`<div class="row" style="gap:6px;flex-wrap:wrap;margin:8px 0">${Object.keys(MZK).map(k=>`<span class="pill ${MZK[k][1]}">${MZK[k][0]}: ${sum[k]||0}</span>`).join("")}</div>
   <div class="tw"><table><tr><th>Дата</th><th>Операция</th><th>Позиция</th><th>Кол-во</th><th>Остаток</th><th>Кому / кто</th><th>Документ</th><th>Записал</th></tr>
    ${R.map(m=>{const x=(m.expand||{}).item||{};const dc=(m.expand||{}).doc;return `<tr><td style="white-space:nowrap">${dt(m.created)}</td><td><span class="pill ${MZK[m.kind][1]}">${MZK[m.kind][0]}</span></td>
     <td><a href="#/mzitem/${x.id}">${esc(x.name||"")}${x.size?" "+esc(x.size):""}</a><div class="muted">${MZS[x.section]?MZS[x.section][0]:""}</div></td><td style="white-space:nowrap"><b>${m.kind==="count"?"= ":m.kind==="in"||m.kind==="ret"?"+":"−"}${fmtQ(m.qty)}</b> ${esc(x.unit||"")}</td><td>${fmtQ(m.balance)}</td>
     <td>${esc(m.who||"")}</td><td>${dc?`<a href="#/mzdoc/${dc.id}">${esc(dc.number)}</a>`:m.doc_no?"ТН "+esc(m.doc_no):""}${(m.photos||[]).length?" 📷":""}</td><td class="muted">${esc(uname(m.created_by))}</td></tr>`}).join("")||'<tr><td colspan="8" class="muted">За выбранный период движения нет</td></tr>'}</table></div>`
   :`<div class="muted" style="margin:8px 0">Выдано минус возвращено — что сейчас числится за каждым получателем (леса, опалубка, инструмент и т.д.).</div>
   <div class="tw"><table><tr><th>Получатель</th><th>Позиция</th><th>Числится</th><th>Последняя операция</th></tr>${HL.map(o=>`<tr><td><b>${esc(o.who)}</b></td><td><a href="#/mzitem/${o.x.id}">${esc(o.x.name)}${o.x.size?" "+esc(o.x.size):""}</a> <span class="muted">${MZS[o.x.section][0]}</span></td><td><b>${fmtQ(o.q)}</b> ${esc(o.x.unit||"")}</td><td class="muted">${dt(o.last)}</td></tr>`).join("")||'<tr><td colspan="4" class="muted">Ничего не числится</td></tr>'}</table></div>`}`;
  sugAttach($("#main"));
  document.querySelectorAll("[data-jt]").forEach(b=>b.onclick=()=>{MZJ.tab=b.dataset.jt;vMzJournal()});
  const go=()=>{const g=id=>{const e=$(id);return e?e.value.trim():""};if($("#jf")){MZJ.from=g("#jf")||MZJ.from;MZJ.to=g("#jt")||MZJ.to;MZJ.sec=g("#js");MZJ.kind=g("#jk")}MZJ.who=g("#jw");MZJ.q=g("#jq");vMzJournal()};
  $("#jgo").onclick=go;$("#jq").onkeydown=e=>{if(e.key==="Enter")go()};
  $("#jx").onclick=e=>act(e.target,async()=>{const T=XS.cC;if(MZJ.tab==="moves"){const KS={in:XS.cG,out:XS.sY,ret:XS.cC,wo:XS.cR,count:T};
      const r=[[{v:`Журнал прихода и расхода ${dmy(MZJ.from)} – ${dmy(MZJ.to)}`,s:XS.title}],[{v:Object.keys(MZK).map(k=>MZK[k][0]+": "+(sum[k]||0)).join(" · "),s:T}],[],["Дата","Операция","Раздел","Наименование","Размер","Кол-во","Ед.","Остаток после","Кому / кто","Документ","Примечание","Записал"].map(v=>({v,s:XS.head}))];
      R.forEach(m=>{const x=(m.expand||{}).item||{};const dc=(m.expand||{}).doc;r.push([{v:dt(m.created),s:T},{v:MZK[m.kind][0],s:KS[m.kind]},{v:MZS[x.section]?MZS[x.section][0]:"",s:T},{v:x.name,s:T},{v:x.size,s:T},{v:num(m.qty),s:XS.cN},{v:x.unit,s:T},{v:num(m.balance),s:XS.cN},{v:m.who,s:T},{v:dc?dc.number:(m.doc_no?"ТН "+m.doc_no:""),s:T},{v:m.note,s:T},{v:uname(m.created_by),s:T}])});
      saveBlob(xlsxBlob([{name:"Журнал",cols:[16,11,14,38,14,9,6,11,26,12,30,16],rows:r,merges:["A1:L1","A2:L2"],freeze:4}]),`Zhurnal_${MZJ.from}_${MZJ.to}.xlsx`)}
    else{const r=[[{v:"Числится за получателями (выдано − возвращено)",s:XS.title}],[{v:"На "+dt(new Date().toISOString()),s:T}],[],["Получатель","Раздел","Наименование","Размер","Числится","Ед.","Последняя операция"].map(v=>({v,s:XS.head}))];
      HL.forEach(o=>r.push([{v:o.who,s:T},{v:MZS[o.x.section][0],s:T},{v:o.x.name,s:T},{v:o.x.size,s:T},{v:o.q,s:XS.cN},{v:o.x.unit,s:T},{v:dt(o.last),s:T}]));
      saveBlob(xlsxBlob([{name:"За получателями",cols:[34,16,38,14,10,6,18],rows:r,merges:["A1:G1"],freeze:4}]),`Chislitsya_za_poluchatelyami.xlsx`)}})}
async function vMzLang(id,changed){if(!can.mz())return;if(changed&&$("#langbox"))return;await modNeed("lang");$("#main").innerHTML=`<h1>🗣 Переводчик</h1><div class="card" id="langbox">${langHtml()}</div>`;langBind($("#langbox"))}
const MZN={tab:"work",q:"",work:"",vol:"",days:30};
const nKey=(n,s)=>lcq(n).replace(/\s+/g," ").trim()+"|"+lcq(s).replace(/\s+/g," ").trim();
async function mzNormsAll(){return all("mz_norms","","kind,work,name").catch(()=>[])}
function mzNormItem(n,I){return I.find(x=>x.id===n.item)||I.find(x=>nKey(x.name,x.size)===nKey(n.name,n.size))||null}
async function vMzNorms(id,changed){if(!can.mz())return;if(changed&&$("#mznb"))return;const W=mzW();
  if(W&&!MZN.ens){MZN.ens=1;try{await api("POST","/api/vs/mz/norms/ensure",{})}catch(_){}}
  const [N,I]=await Promise.all([mzNormsAll(),mzItems("")]);if(S.route!=="mznorms")return;
  const WN=N.filter(n=>n.kind==="work"),IN=N.filter(n=>n.kind==="issue");const works=[...new Set(WN.map(n=>n.work))];const demo=N.some(n=>n.demo);
  if(MZN.tab==="work"&&!MZN.work&&works.length)MZN.work=works[0];
  const hit=n=>!MZN.q||wmatch(MZN.q,n.search_lc||n.name);
  let body="";
  if(MZN.tab==="work"){const L=WN.filter(n=>n.work===MZN.work),vol=num(MZN.vol);const wu=(L[0]||{}).work_unit||"";
    const R=L.map(n=>{const it=mzNormItem(n,I),need=num(n.qty)*vol;return {n,it,need,stock:it?num(it.qty):null,def:it?Math.max(0,need-num(it.qty)):need}});MZN.calc={R,work:MZN.work,vol,wu};
    body=`<div class="card" style="background:#f0f9ff"><b>🧮 Сколько нужно материала на работы</b>
      <div class="row" style="gap:8px;flex-wrap:wrap;margin-top:8px;align-items:flex-end"><div style="flex:2;min-width:220px"><label class="f">Вид работ</label><select id="nwk">${works.map(w=>`<option ${w===MZN.work?"selected":""}>${esc(w)}</option>`).join("")||"<option>— нет нормативов —</option>"}</select></div>
       <div><label class="f">Объём${wu?", "+esc(wu):""}</label><input id="nvol" inputmode="decimal" value="${esc(MZN.vol)}" style="width:120px" placeholder="0"></div></div>
      ${vol>0&&R.length?`<div class="tw" style="margin-top:10px"><table><tr><th>Материал</th><th>Норма на ${esc(wu||"ед.")}</th><th>Нужно</th><th>На складе</th><th>Не хватает</th></tr>${R.map(x=>`<tr><td>${x.it?`<a href="#/mzitem/${x.it.id}">${esc(x.n.name)}${x.n.size?" "+esc(x.n.size):""}</a>`:esc(x.n.name+(x.n.size?" "+x.n.size:""))}</td><td>${fmtQ(x.n.qty)} ${esc(x.n.unit||"")}</td><td><b>${fmtQ(x.need)}</b> ${esc(x.n.unit||"")}</td>
        <td>${x.stock==null?'<span class="muted">нет в списке</span>':fmtQ(x.stock)}</td><td>${x.def>0?`<b style="color:var(--r)">${fmtQ(x.def)}</b>${x.it&&!mzBuy(x.it)?' <span class="muted">по заявке Велесстроя</span>':""}`:'<span style="color:var(--g)">✔ хватает</span>'}</td></tr>`).join("")}</table></div>
       <div class="row" style="gap:6px;margin-top:8px;flex-wrap:wrap"><button class="btn sm" id="ncx">⬇ Excel расчёта</button>${W&&R.some(x=>x.def>0&&(!x.it||mzBuy(x.it)))?`<button class="btn sm acc" id="ncp">🛒 Нехватку — в заявку на закупку</button>`:""}</div>`:`<div class="muted" style="margin-top:8px">Введите объём — посчитаю материал и сравню с остатком.</div>`}</div>
     <div class="card" style="margin-top:10px"><b>Нормы расхода</b>${works.filter(w=>WN.some(n=>n.work===w&&hit(n))).map(w=>`<h3 style="margin:12px 0 4px">${esc(w)} <span class="muted" style="font-weight:400">на 1 ${esc((WN.find(n=>n.work===w)||{}).work_unit||"ед.")}</span></h3>
       ${WN.filter(n=>n.work===w&&hit(n)).map(n=>`<div class="row" style="gap:8px;padding:5px 0;border-bottom:1px dashed var(--line);align-items:center"><span class="grow">${esc(n.name)}${n.size?" "+esc(n.size):""}${n.demo?' <span class="pill y" style="font-size:10px">ПРИМЕР</span>':""}</span><b>${fmtQ(n.qty)} ${esc(n.unit||"")}</b>${W?`<button class="btn sm" data-ned="${n.id}" aria-label="Изменить">✎</button>`:""}</div>`).join("")}`).join("")||'<div class="muted">Нормативов нет.</div>'}</div>`}
  else{const D=num(MZN.days)||30;const since=new Date(Date.now()-D*864e5).toISOString().replace("T"," ");
    const mv=await all("mz_moves",`(kind="out"||kind="ret")&&created>="${since}"&&who!=""`,"created").catch(()=>[]);if(S.route!=="mznorms")return;
    const per=n=>num(n.qty)*D/(num(n.period_days)||30);
    const rows=[];IN.filter(hit).forEach(n=>{const it=mzNormItem(n,I);if(!it){rows.push({n,it:null,who:"",got:0,lim:per(n)});return}
      const by={};mv.filter(m=>m.item===it.id).forEach(m=>{by[m.who]=(by[m.who]||0)+(m.kind==="out"?num(m.qty):-num(m.qty))});
      const ws=Object.keys(by);if(!ws.length)rows.push({n,it,who:"",got:0,lim:per(n)});ws.forEach(w=>rows.push({n,it,who:w,got:by[w],lim:per(n)}))});
    MZN.iss={rows,D};
    body=`<div class="card"><div class="row" style="gap:8px;align-items:flex-end;flex-wrap:wrap"><b class="grow">Выдано за период и норма</b><div><label class="f">Период, дней</label><input id="ndays" inputmode="numeric" value="${D}" style="width:90px"></div><button class="btn sm" id="nix">⬇ Excel</button></div>
      <div class="tw" style="margin-top:8px"><table><tr><th>Позиция</th><th>Норма</th><th>Получатель</th><th>Выдано за ${D} дн.</th><th>Норма за ${D} дн.</th><th></th></tr>${rows.map(x=>{const over=x.who&&x.got>x.lim+1e-9;return `<tr><td>${x.it?`<a href="#/mzitem/${x.it.id}">${esc(x.n.name)}${x.n.size?" "+esc(x.n.size):""}</a>`:esc(x.n.name+(x.n.size?" "+x.n.size:""))}${x.n.demo?' <span class="pill y" style="font-size:10px">ПРИМЕР</span>':""}</td>
        <td>${fmtQ(x.n.qty)} ${esc(x.n.unit||"")} / ${fmtQ(x.n.period_days||30)} дн.${x.n.per?" на "+esc(x.n.per):""}</td><td>${esc(x.who||"—")}</td><td><b style="color:${over?"var(--r)":"inherit"}">${x.who?fmtQ(x.got):"—"}</b></td><td>${fmtQ(Math.round(x.lim*10)/10)}</td>
        <td>${over?'<span class="pill r">СВЕРХ НОРМЫ</span>':x.who?'<span class="pill g">в норме</span>':""}${W?` <button class="btn sm" data-ned="${x.n.id}" aria-label="Изменить норму">✎</button>`:""}</td></tr>`}).join("")||'<tr><td colspan="6" class="muted">Норм выдачи нет.</td></tr>'}</table></div>
      <div class="muted" style="margin-top:6px">Выдано минус возвращено по накладным и выдачам. При выдаче сверх нормы форма «📤 Выдача по накладной» предупредит.</div></div>`}
  $("#main").innerHTML=`<div class="row" style="align-items:center;gap:8px;flex-wrap:wrap"><h1 class="grow" style="margin:0">📐 Нормативы</h1>${W?`<button class="btn acc" id="nadd">＋ Норма</button><button class="btn" id="nimp">⬆ Загрузить таблицу</button>`:""}<button class="btn" id="ntpl">⬇ Шаблоны Excel</button></div>
   ${demo?`<div class="banner yellow" style="margin-top:8px">👀 Показан <b>ПРИМЕР</b> нормативов — исчезнет при загрузке вашей таблицы нормативов (или вместе с примером склада).</div>`:""}
   <div class="tabs" style="margin:10px 0"><button class="${MZN.tab==="work"?"on":""}" data-nt="work">🧱 Расход на работы (${WN.length})</button><button class="${MZN.tab==="issue"?"on":""}" data-nt="issue">🧤 Нормы выдачи (${IN.length})</button></div>
   <input id="nq" value="${esc(MZN.q)}" placeholder="🔎 материал, вид работ" style="margin-bottom:8px"><div id="mznb">${body}</div>`;
  document.querySelectorAll("[data-nt]").forEach(b=>b.onclick=()=>{MZN.tab=b.dataset.nt;vMzNorms()});
  let t=0;$("#nq").oninput=e=>{clearTimeout(t);t=setTimeout(()=>{MZN.q=e.target.value.trim();vMzNorms().then(()=>{const q=$("#nq");if(q){q.focus();q.setSelectionRange(q.value.length,q.value.length)}})},350)};
  const wk=$("#nwk");if(wk)wk.onchange=()=>{MZN.work=wk.value;vMzNorms()};
  const vl=$("#nvol");if(vl){let t2=0;vl.oninput=()=>{clearTimeout(t2);t2=setTimeout(()=>{MZN.vol=vl.value;vMzNorms().then(()=>{const v=$("#nvol");if(v){v.focus();v.setSelectionRange(v.value.length,v.value.length)}})},400)}}
  const dy=$("#ndays");if(dy)dy.onchange=()=>{MZN.days=dy.value;vMzNorms()};
  document.querySelectorAll("[data-ned]").forEach(b=>b.onclick=()=>mzNormForm(N.find(n=>n.id===b.dataset.ned)));
  const ad=$("#nadd");if(ad)ad.onclick=()=>mzNormForm(null);
  const im=$("#nimp");if(im)im.onclick=()=>mzNormImport();
  $("#ntpl").onclick=()=>mzNormTpl();
  const cx=$("#ncx");if(cx)cx.onclick=()=>{const C=MZN.calc,T=XS.cC;const r=[[{v:`Расход материала: ${C.work} — ${fmtQ(C.vol)} ${C.wu}`,s:XS.title}],[{v:"По нормативам «Склад Велесстрой Монтаж» · "+dt(new Date().toISOString()),s:T}],[],["Материал","Размер","Ед.","Норма на 1 "+(C.wu||"ед."),"Нужно","На складе","Не хватает"].map(v=>({v,s:XS.head}))];
    C.R.forEach(x=>r.push([{v:x.n.name,s:T},{v:x.n.size,s:T},{v:x.n.unit,s:T},{v:num(x.n.qty),s:XS.cN},{v:Math.round(x.need*1000)/1000,s:XS.cN},{v:x.stock==null?"":x.stock,s:x.stock==null?T:XS.cN},{v:Math.round(x.def*1000)/1000,s:x.def>0?XS.cR:XS.cG}]));
    saveBlob(xlsxBlob([{name:"Расход",cols:[36,16,7,14,12,12,12],rows:r,merges:["A1:G1","A2:G2"],freeze:4}]),"Raskhod_po_normam.xlsx")};
  const cp=$("#ncp");if(cp)cp.onclick=()=>{const C=MZN.calc;mzPurchaseForm(C.R.filter(x=>x.def>0&&(!x.it||mzBuy(x.it))).map(x=>({item:x.it?x.it.id:"",name:x.n.name,size:x.n.size,unit:x.n.unit,stock:x.it?x.it.qty:"",qty:String(Math.ceil(x.def*100)/100),note:`${C.work}: ${fmtQ(C.vol)} ${C.wu}`})),`${C.work} — ${fmtQ(C.vol)} ${C.wu}`)};
  const ix=$("#nix");if(ix)ix.onclick=()=>{const Z=MZN.iss,T=XS.cC;const r=[[{v:`Выдача по нормам за ${Z.D} дн.`,s:XS.title}],[{v:dt(new Date().toISOString()),s:T}],[],["Позиция","Размер","Ед.","Норма","на дней","на кого","Получатель","Выдано","Норма за период","Итог"].map(v=>({v,s:XS.head}))];
    Z.rows.forEach(x=>{const over=x.who&&x.got>x.lim+1e-9;r.push([{v:x.n.name,s:T},{v:x.n.size,s:T},{v:x.n.unit,s:T},{v:num(x.n.qty),s:XS.cN},{v:num(x.n.period_days)||30,s:XS.cN},{v:x.n.per,s:T},{v:x.who||"—",s:T},{v:x.who?x.got:"",s:XS.cN},{v:Math.round(x.lim*10)/10,s:XS.cN},{v:over?"СВЕРХ НОРМЫ":x.who?"в норме":"",s:over?XS.cR:x.who?XS.cG:T}])});
    saveBlob(xlsxBlob([{name:"Нормы выдачи",cols:[32,14,7,9,9,12,34,10,14,14],rows:r,merges:["A1:J1"],freeze:4}]),"Vydacha_po_normam.xlsx")}}
async function mzNormForm(n){const I=await mzItems("");await sugFresh(["mz_work","mz_wunit","mz_unit","mz_who"]);const kind=n?n.kind:MZN.tab;const byL=new Map(I.map(x=>[x.name+(x.size?" "+x.size:""),x]));
  modal(`<h3>${n?"✎ Норма":"＋ Новая норма"} — ${kind==="work"?"расход на работы":"норма выдачи"}</h3>
   ${kind==="work"?`<div class="g2x"><div><label class="f">Вид работ *</label><input id="nfw" data-sug="mz_work" value="${esc(n?n.work:MZN.work)}"></div><div><label class="f">Единица работ</label><input id="nfwu" data-sug="mz_wunit" value="${esc(n?n.work_unit:"")}" placeholder="м3, м2, т, шт"></div></div>`:""}
   <datalist id="nfdl">${I.map(x=>`<option value="${esc(x.name+(x.size?" "+x.size:""))}">`).join("")}</datalist>
   <label class="f">${kind==="work"?"Материал":"Инструмент / расходник"} * <span class="muted">(из списка склада или своё)</span></label><input id="nfn" list="nfdl" value="${esc(n?n.name+(n.size?" "+n.size:""):"")}">
   <div class="g2x"><div><label class="f">${kind==="work"?"Расход на 1 ед. работ *":"Сколько *"}</label><input id="nfq" inputmode="decimal" value="${n?fmtQ(n.qty):""}"></div><div><label class="f">Ед.</label><input id="nfu" data-sug="mz_unit" value="${esc(n?n.unit:"")}"></div></div>
   ${kind==="issue"?`<div class="g2x"><div><label class="f">За сколько дней</label><input id="nfd" inputmode="numeric" value="${n?fmtQ(n.period_days||30):"30"}"></div><div><label class="f">На кого</label><input id="nfp" value="${esc(n?n.per:"бригада")}" placeholder="бригада / человек"></div></div>`:""}
   <label class="f">Примечание</label><input id="nfo" value="${esc(n?n.note:"")}">
   <div class="row" style="margin-top:12px;gap:6px"><button class="btn p grow" id="mok">СОХРАНИТЬ</button>${n?`<button class="btn r" id="nfdel">Удалить</button>`:""}<button class="btn" data-close>Отмена</button></div>`,box=>{sugAttach(box);
   $("#nfn",box).onchange=()=>{const x=byL.get($("#nfn",box).value);if(x&&!$("#nfu",box).value)$("#nfu",box).value=x.unit||""};
   $("#mok",box).onclick=e=>act(e.target,async()=>{const v=$("#nfn",box).value.trim();const x=byL.get(v);if(!v)throw new Error("Укажите наименование.");if($("#nfq",box).value.trim()==="")throw new Error("Укажите норму.");
     const d={kind,name:x?x.name:v,size:x?x.size||"":"",item:x?x.id:"",qty:num($("#nfq",box).value),unit:$("#nfu",box).value.trim(),note:$("#nfo",box).value.trim()};
     if(kind==="work"){d.work=$("#nfw",box).value.trim();d.work_unit=$("#nfwu",box).value.trim();if(!d.work)throw new Error("Укажите вид работ.")}else{d.period_days=num($("#nfd",box).value)||30;d.per=$("#nfp",box).value.trim()}
     if(n)await api("PATCH","/api/collections/mz_norms/records/"+n.id,d);else{d.created_by=S.user.id;await api("POST","/api/collections/mz_norms/records",d)}
     if(kind==="work")MZN.work=d.work;closeModal();vMzNorms()},"Норма сохранена");
   const dl=$("#nfdel",box);if(dl)dl.onclick=()=>{if(!confirm("Удалить норму?"))return;act(dl,async()=>{await api("DELETE","/api/collections/mz_norms/records/"+n.id);closeModal();vMzNorms()},"Удалено")}})}
async function mzNormParse(f){const x=await readXlsx(f);const out={work:[],issue:[]};const H=s=>lcq(xlStr(s)).replace(/\s+/g," ").trim();
  for(const sh of x.sheets){const rows=await x.rows(sh);let hi=-1,C={};
    for(let i=0;i<Math.min(rows.length,25);i++){const r=[...(rows[i]||[])].map(H);const nm=r.findIndex(v=>/наимен|материал|инструмент|позиция/.test(v)),q=r.findIndex(v=>/норм|расход|кол-?во|количество/.test(v));
      if(nm>=0&&q>=0){hi=i;C={name:nm,qty:q,work:r.findIndex(v=>/вид работ|работ[аы]?$|^работы/.test(v)),wu:r.findIndex(v=>/ед\.? ?работ|единица работ/.test(v)),size:r.findIndex(v=>/размер|марка|диаметр/.test(v)),
        unit:r.findIndex((v,k)=>/^ед\.?( изм\.?)?$|единица/.test(v)&&!/работ/.test(v)&&k!==nm),days:r.findIndex(v=>/период|срок|дн/.test(v)),per:r.findIndex(v=>/на кого|кому|на бригад|на человек/.test(v)),note:r.findIndex(v=>/примеч/.test(v))};break}}
    if(hi<0)continue;let lastW="",lastWU="";
    for(const r of rows.slice(hi+1)){if(!r)continue;const g=k=>k>=0?xlStr(r[k]).trim():"";const name=g(C.name);const q=num(g(C.qty));if(!name||!g(C.qty))continue;
      const w=g(C.work)||(C.work>=0?lastW:"");if(C.work>=0&&g(C.work))lastW=g(C.work);const wu=g(C.wu)||(C.wu>=0?lastWU:"");if(C.wu>=0&&g(C.wu))lastWU=g(C.wu);
      const o={name,size:g(C.size),unit:g(C.unit),qty:q,note:g(C.note)};
      if(C.work>=0&&w)out.work.push(Object.assign(o,{work:w,work_unit:wu}));else out.issue.push(Object.assign(o,{period_days:num(g(C.days))||30,per:g(C.per)}))}}
  return out}
function mzNormImport(){modal(`<h3>⬆ Таблица нормативов</h3><div class="muted">Excel: если есть столбец «Вид работ» — это расход на работы, иначе — нормы выдачи. Шаблоны — кнопкой «⬇ Шаблоны Excel». Нормы с тем же наименованием обновятся. <b>Загрузка убирает пример.</b></div>
   <label class="btn acc big" style="margin-top:10px">📄 Выбрать файл<input type="file" id="nff" accept=".xlsx,.xlsm" hidden></label><div id="nfr" style="margin-top:8px"></div><div class="row" style="margin-top:10px"><button class="btn" data-close>Закрыть</button></div>`,box=>{
   $("#nff",box).onchange=e=>{const f=e.target.files[0];e.target.value="";if(!f)return;act(null,async()=>{const P=await mzNormParse(f);if(!P.work.length&&!P.issue.length)throw new Error("Не нашёл шапку: нужны столбцы «Наименование» и «Норма» (или «Расход»).");
     let s={created:0,updated:0,skipped:0,demo:false};for(const k of ["work","issue"])if(P[k].length){const j=await api("POST","/api/vs/mz/norms/import",{kind:k,rows:P[k]});s.created+=j.created;s.updated+=j.updated;s.skipped+=j.skipped;if(j.demo_cleared)s.demo=true}
     $("#nfr",box).innerHTML=`<div class="banner green" style="margin:0">Расход на работы: ${P.work.length} строк, нормы выдачи: ${P.issue.length}<small>Новых: ${s.created}, обновлено: ${s.updated}${s.skipped?", пропущено: "+s.skipped:""}${s.demo?". Пример убран.":""}</small></div>`;MZN.work="";if(P.work.length)MZN.tab="work";else MZN.tab="issue";vMzNorms()})}})}
function mzNormTpl(){const T=XS.cC;
  const a=[[{v:"Нормы расхода материала на работы",s:XS.title}],[],["Вид работ","Ед. работ","Наименование","Размер / марка","Ед.","Расход на 1 ед. работ","Примечание"].map(v=>({v,s:XS.head})),
    ...[["Армирование стен и колонн","т","Проволока вязальная","1,2 мм","кг",10,""],["","","Фиксатор «стульчик»","30 мм","шт",120,""],["Кладка перегородок","м2","Кирпич М150","","шт",52,"1/2 кирпича"]].map(r=>r.map((v,k)=>({v,s:k===5?XS.cN:T})))];
  const b=[[{v:"Нормы выдачи инструмента и расходников",s:XS.title}],[],["Наименование","Размер / марка","Ед.","Норма","Период, дней","На кого","Примечание"].map(v=>({v,s:XS.head})),
    ...[["Круг отрезной","125×1,2","шт",40,30,"бригада",""],["Перчатки х/б","","пара",4,30,"человек",""]].map(r=>r.map((v,k)=>({v,s:k===3||k===4?XS.cN:T})))];
  saveBlob(xlsxBlob([{name:"Расход на работы",cols:[30,10,32,16,7,18,20],rows:a,merges:["A1:G1"],freeze:3},{name:"Нормы выдачи",cols:[32,16,7,10,12,12,20],rows:b,merges:["A1:G1"],freeze:3}]),"Shablon_normativov.xlsx")}
async function mzNormWarn(who,lines,I){if(!who||!lines.length)return [];let N=[];try{N=(await mzNormsAll()).filter(n=>n.kind==="issue")}catch(_){return []}if(!N.length)return [];
  const out=[];for(const l of lines){const it=I.find(x=>x.id===l.item);if(!it)continue;const n=N.find(n=>n.item===it.id||nKey(n.name,n.size)===nKey(it.name,it.size));if(!n)continue;
    const D=num(n.period_days)||30;const since=new Date(Date.now()-D*864e5).toISOString().replace("T"," ");
    const mv=await all("mz_moves",`item="${it.id}"&&(kind="out"||kind="ret")&&created>="${since}"&&who="${who.replace(/"/g,"")}"`,"created").catch(()=>[]);
    const got=mv.reduce((a,m)=>a+(m.kind==="out"?num(m.qty):-num(m.qty)),0);if(got+num(l.qty)>num(n.qty)+1e-9)out.push({it,n,got,add:num(l.qty),D})}
  return out}
const MZZ={res:null};
const mzzCfg=()=>{try{return JSON.parse(localStorage.getItem("vs_mzzay")||"{}")||{}}catch(_){return {}}};
const mzzSave=o=>{try{localStorage.setItem("vs_mzzay",JSON.stringify(Object.assign(mzzCfg(),o)))}catch(_){}};
const mzzPrint=d=>printRequest(d.r,(d.items||[]).map(it=>Object.assign({},it,{supplier:"",supply_doc:""})));
async function vMzZay(){if(!can.mz())return;const W=mzW();const cfg=mzzCfg();
  let L=[];try{L=(await api("GET","/api/vs/mz/zay/list")).items}catch(_){}
  if(S.route!=="mzzay")return;
  const st=x=>x.status==="cancelled"?"отменена":x.status==="closed"?"закрыта":x.handed?"в работе у склада":"📬 на почте (склад ждёт бумагу)";
  $("#main").innerHTML=`<h1>📝 Заявка на проектный материал</h1>
   <div class="card"><div class="muted">Напишите свободно, что нужно — каждая позиция с новой строки — и раздел. Найду в оперативке Велесстрой <b>свободные позиции</b>: с PID и № УПД, статус «поставлено», «законтрактовано» или «отгружено», и сколько по ним ещё не заявлено. Вы выбираете, сколько из какой — получится обычная заявка (форма для печати), и она сразу появится у склада Велесстрой «на почте».</div>
    ${W?`<label class="f" for="mzzt">Что нужно</label><textarea id="mzzt" rows="4" placeholder="гипсокартон белый 150 м2&#10;профиль ПП 60х27 300 шт">${esc(cfg.text||"")}</textarea>
    <div class="row" style="gap:8px;flex-wrap:wrap;align-items:flex-end"><div class="grow"><label class="f" for="mzzr">Раздел / шифр</label><input id="mzzr" placeholder="В2-АР1" value="${esc(cfg.razdel||"")}"></div><button class="btn p" id="mzzf">🔎 Найти в оперативке</button></div>`:'<div class="banner">Ссылка только для просмотра.</div>'}
    <div id="mzzs" class="muted" style="margin-top:6px"></div></div>
   <div id="mzzres"></div>
   <h3 style="margin-top:16px">Мои заявки</h3><div id="mzzl">${L.length?L.map(x=>`<div class="card" style="padding:8px 10px;margin-top:6px"><div class="row" style="gap:8px;align-items:center;flex-wrap:wrap"><div class="grow"><b>№ ${esc(x.number)}</b> от ${dmy(x.date)} · ${x.n} поз. · ${st(x)}${x.pct?` · выдано ${x.pct}%`:""}</div><button class="btn sm" data-mzzp="${x.id}">🖨 Форма</button></div></div>`).join(""):'<div class="muted">Пока нет</div>'}</div>`;
  document.querySelectorAll("[data-mzzp]").forEach(b=>b.onclick=()=>act(b,async()=>{const d=await api("GET","/api/vs/mz/zay/print/"+b.dataset.mzzp);mzzPrint(d)}));
  const f=$("#mzzf");if(f)f.onclick=()=>act(f,async()=>{const text=$("#mzzt").value,razdel=$("#mzzr").value.trim();mzzSave({text,razdel});$("#mzzs").textContent="⏳ Ищу в оперативке…";
    MZZ.res=await api("POST","/api/vs/mz/zay/find",{text,razdel});$("#mzzs").innerHTML=`${MZZ.res.ai==="yandex"?"🤖 Текст переписан помощником. ":""}Раздел: <b>${esc(MZZ.res.razdel||"любой")}</b> · строк: ${MZZ.res.lines.length}`;mzzPaint()});
  if(MZZ.res)mzzPaint()}
function mzzPaint(){const box=$("#mzzres");if(!box||!MZZ.res)return;const R=MZZ.res,cfg=mzzCfg();
  const plus7=()=>{const d=new Date(Date.now()+7*864e5);return dmy(dkey(d))};
  box.innerHTML=R.lines.map((ln,li)=>`<div class="card" data-zl="${li}" style="margin-top:10px"><div><b>${esc(ln.name)}</b>${ln.orig&&ln.orig!==ln.name?` <span class="muted" style="font-size:12px">(искал и по вашим словам: «${esc(ln.orig)}»)</span>`:""}${ln.qty!=null?` — нужно <b>${fmtQ(ln.qty)} ${esc(ln.unit||"")}</b>`:' <span style="color:#b45309">— количество не понял, впишите у позиций</span>'}</div>
    <div class="muted" style="font-size:13px">${ln.cands.length?`свободных позиций: ${ln.cands.length}${ln.qty!=null?` · свободно всего ${fmtQ(ln.free_total)} ${esc(ln.unit||"")}${ln.enough?" ✓":' — <span style="color:#dc2626">не хватает</span>'}`:""}`:'<span style="color:#dc2626">свободных позиций нет (нет PID / № УПД, другой статус или раздел, или всё уже заявлено)</span>'}</div>
    ${ln.cands.map(c=>`<div class="row" style="gap:8px;align-items:center;border-top:1px solid #e2e8f0;margin-top:6px;padding-top:6px;flex-wrap:wrap">
      <div class="grow" style="min-width:200px"><b>PID ${esc(c.pid)}</b> · <b>${esc(c.name_proj||c.name)}</b>${!c.unit_ok?` <span class="pill y">ед. ${esc(c.unit)}</span>`:""}${c.no_upd?` <span class="pill y">⏳ нет УПД — ожидается отгрузка</span>`:""}${c.no_qty?` <span class="pill y">в оперативке нет количества</span>`:""}
       ${c.name_supp&&c.name_supp!==(c.name_proj||c.name)?`<div style="font-size:13px">${esc(c.name_supp)}</div>`:""}${c.name_1c&&c.name_1c!==(c.name_proj||c.name)?`<div class="muted" style="font-size:11px">1С: ${esc(c.name_1c)}</div>`:""}
       <div class="muted" style="font-size:12px">свободно <b>${fmtQ(c.free)} ${esc(c.unit)}</b> (по оперативке ${fmtQ(c.max)}${c.by==="c"?" по контрактации":""}, заявлено ${fmtQ(c.used)})${c.alt?` <span title="второе количество в оперативке">· ${c.by==="c"?"по РД":"по контрактации"} ${fmtQ(c.alt.max)} ${esc(c.alt.unit)}</span>`:""} · ${esc(c.stage)} · ${esc(c.sups.join(", "))} · ${esc(c.code)}</div>
       <div style="font-size:12px">${c.no_upd?"":"УПД: "}${c.docs.length>1?`<select data-zd="${li}:${esc(c.pid)}">${c.docs.map(d=>`<option>${esc(d)}</option>`).join("")}</select>`:esc(c.docs[0]||"")}</div></div>
      ${c.no_upd||c.no_qty?`<span class="muted" style="font-size:12px">${c.no_upd?"выбрать можно, когда будет УПД":"сначала впишите количество в оперативку"}</span></div>`:`<input data-zq="${li}:${esc(c.pid)}" data-free="${c.free}" inputmode="decimal" placeholder="0" style="width:90px" aria-label="Сколько взять"><span class="muted">${esc(c.unit)}</span><button class="btn sm" type="button" data-zall="${li}:${esc(c.pid)}">все</button></div>`}`).join("")}
    <div data-zsum="${li}" style="margin-top:6px;font-weight:600"></div></div>`).join("")+
   (R.lines.some(l=>l.cands.length)?`<div class="card" style="margin-top:12px"><b>Шапка заявки</b> <span class="muted">— запоминается на этом телефоне</span>
    <div class="row" style="gap:8px;flex-wrap:wrap"><div class="grow" style="min-width:130px"><label class="f" for="zno">№ заявки</label><input id="zno" value="${esc(mzzNext(cfg.last_no))}" placeholder="например 456-АР"></div><div class="grow" style="min-width:130px"><label class="f" for="zdt">Дата</label><input id="zdt" type="date" value="${tday()}"></div><div class="grow" style="min-width:130px"><label class="f" for="zpl">Планируемая дата получения</label><input id="zpl" value="${esc(cfg.planned&&cfg.planned_on===tday()?cfg.planned:plus7())}"></div></div>
    <label class="f" for="zob">Обособленное подразделение, проект</label><input id="zob" value="${esc(cfg.object||'ОП "Геленджик Марина"')}">
    <div class="row" style="gap:8px;flex-wrap:wrap"><div class="grow" style="min-width:130px"><label class="f" for="zfw">Со склада</label><input id="zfw" value="${esc(cfg.from_wh||'Основной склад ООО "Велесстрой"')}"></div><div class="grow" style="min-width:130px"><label class="f" for="zto">для (организация)</label><input id="zto" value="${esc(cfg.to_org||'ООО "ВелесстройМонтаж"')}"></div></div>
    <label class="f" for="zmol">МОЛ — должность, ФИО получателя</label><input id="zmol" value="${esc(cfg.recipient||S.user.name||"")}">
    <div class="row" style="gap:8px;flex-wrap:wrap"><div class="grow" style="min-width:130px"><label class="f" for="zcn">Договор №</label><input id="zcn" value="${esc(cfg.contract_no||"")}"></div><div class="grow" style="min-width:130px"><label class="f" for="zcd">от</label><input id="zcd" value="${esc(cfg.contract_date||"")}"></div><div class="grow" style="min-width:130px"><label class="f" for="zpn">Доверенность №</label><input id="zpn" value="${esc(cfg.poa_no||"")}"></div><div class="grow" style="min-width:130px"><label class="f" for="zpd">от</label><input id="zpd" value="${esc(cfg.poa_date||"")}"></div></div>
    <div class="row" style="margin-top:12px"><button class="btn p grow" id="zok">✅ Проверить и создать заявку</button></div></div>`:"");
  const sumUp=()=>R.lines.forEach((ln,li)=>{let t=0;box.querySelectorAll(`[data-zq^="${li}:"]`).forEach(i=>{const v=num(i.value);if(v>0)t+=v;const fr=+i.dataset.free;i.style.borderColor=v>fr+1e-9?"#dc2626":""});
    const el=box.querySelector(`[data-zsum="${li}"]`);if(el)el.innerHTML=t?`Набрано: ${fmtQ(t)}${ln.qty!=null?` из ${fmtQ(ln.qty)} ${esc(ln.unit||"")} ${t>=ln.qty-1e-9?"✓":'<span style="color:#b45309">— не хватает '+fmtQ(ln.qty-t)+"</span>"}`:""}`:""});
  box.querySelectorAll("[data-zq]").forEach(i=>i.oninput=sumUp);
  box.querySelectorAll("[data-zall]").forEach(b=>b.onclick=()=>{const i=box.querySelector(`[data-zq="${b.dataset.zall}"]`);const [li]=b.dataset.zall.split(":");const ln=R.lines[+li];
    let other=0;box.querySelectorAll(`[data-zq^="${li}:"]`).forEach(x=>{if(x!==i)other+=num(x.value)||0});const need=ln.qty!=null?Math.max(0,ln.qty-other):+i.dataset.free;i.value=String(Math.min(+i.dataset.free,need)).replace(".",",");sumUp()});
  const ok=$("#zok");if(ok)ok.onclick=()=>{const items=[];let bad="";
    box.querySelectorAll("[data-zq]").forEach(i=>{const v=num(i.value);if(!(v>0))return;const [li,pid]=[i.dataset.zq.split(":")[0],i.dataset.zq.slice(i.dataset.zq.indexOf(":")+1)];if(v>+i.dataset.free+1e-9)bad=`PID ${pid}: свободно только ${i.dataset.free}`;
      const d=box.querySelector(`[data-zd="${i.dataset.zq}"]`);const cc=(R.lines[+li].cands||[]).find(c=>c.pid===pid)||{};items.push({pid,qty:v,unit:cc.unit||"",doc:d?d.value:"",line:R.lines[+li].text})});
    if(bad)return toast(bad,"err");if(!items.length)return toast("Впишите, сколько взять из позиций","err");
    const h={number:$("#zno").value.trim(),req_date:$("#zdt").value,planned_date:$("#zpl").value.trim(),object:$("#zob").value.trim(),from_wh:$("#zfw").value.trim(),to_org:$("#zto").value.trim(),recipient:$("#zmol").value.trim(),contract_no:$("#zcn").value.trim(),contract_date:$("#zcd").value.trim(),poa_no:$("#zpn").value.trim(),poa_date:$("#zpd").value.trim()};
    if(!h.number)return toast("Впишите № заявки","err");
    mzzSave({object:h.object,from_wh:h.from_wh,to_org:h.to_org,recipient:h.recipient,contract_no:h.contract_no,contract_date:h.contract_date,poa_no:h.poa_no,poa_date:h.poa_date});
    modal(`<h3>Заявка № ${esc(h.number)} — проверьте</h3><div class="muted">${esc(h.to_org)} · МОЛ ${esc(h.recipient)} · раздел ${esc(R.razdel||"—")}</div>
      ${items.map((x,k)=>{const c=R.lines.flatMap(l=>l.cands).find(c=>c.pid===x.pid)||{};return `<div style="border-top:1px solid #e2e8f0;padding:6px 0">${k+1}. <b>PID ${esc(x.pid)}</b> ${esc(c.name||"")} — <b>${fmtQ(x.qty)} ${esc(c.unit||"")}</b><div class="muted" style="font-size:12px">${esc((c.sups||[]).join(", "))} · УПД ${esc(x.doc||(c.docs||[])[0]||"")}</div></div>`}).join("")}
      <div class="row" style="margin-top:12px"><button class="btn p grow" id="zgo">✅ Создать заявку</button><button class="btn" data-close>Назад</button></div>`,
     mb=>{$("#zgo",mb).onclick=e=>act(e.target,async()=>{const j=await api("POST","/api/vs/mz/zay/create",Object.assign({},h,{razdel:R.razdel,items}));
       closeModal();MZZ.res=null;mzzSave({text:"",last_no:j.number||h.number});toast(`Заявка № ${j.number} создана — у склада Велесстрой «на почте». Распечатайте форму и подпишите.`,"ok");
       const d=await api("GET","/api/vs/mz/zay/print/"+j.request);mzzPrint(d);vMzZay()})})};
  sumUp();
  // 1.9.69: шапка запоминается сразу при вводе (а не только после создания заявки)
  const HF={zob:"object",zfw:"from_wh",zto:"to_org",zmol:"recipient",zcn:"contract_no",zcd:"contract_date",zpn:"poa_no",zpd:"poa_date"};
  Object.keys(HF).forEach(id=>{const el=$("#"+id);if(el)el.addEventListener("input",()=>mzzSave({[HF[id]]:el.value.trim()}))});
  {const pl=$("#zpl");if(pl)pl.addEventListener("input",()=>mzzSave({planned:pl.value.trim(),planned_on:tday()}))}}
function mzzNext(n){n=String(n||"").trim();if(!n)return "";const m=n.match(/^(\D*)(\d+)(.*)$/);if(!m)return "";const v=String(+m[2]+1);return m[1]+(v.length<m[2].length?"0".repeat(m[2].length-v.length)+v:v)+m[3]}
