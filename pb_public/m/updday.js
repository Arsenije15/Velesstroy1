/* VELESSTROY — часть программы «📥 УПД за день» (1.9.114, 1.9.115: файл, проверка, материалы, «↻ Принять заново»). Грузится из index.html, только когда раздел открывают.
   Вечером Claude присылает один текст по всем УПД за день (#УПД ЗА ДЕНЬ …) → вставил → 📎 те же PDF (A, B… по порядку) → «✅ Принять» у каждого или «Принять всё».
   Каждый УПД — своя приёмка: материалы, место, принял, его страницы PDF. Короткая приёмка вручную — тут же: УПД, поставщик, принял, место, материалы, фото. */
const UD={rows:[],files:[],src:{},st:{},busy:0,auto:true};
const udOk=()=>!!S.user&&!S.user.scope&&can.write();
const UD_L="ABCDEFGHIJ";
/* текст → УПД. Колонки по заголовку (если есть), иначе по порядку: УПД № | Дата УПД | Поставщик | Материал | Кол-во | Ед. | Принял | Место | Файл | Заметка.
   Табуляция или «|» (таблица из DeepSeek / Алисы тоже: крайние «|», строки «---», «—» = пусто). 1.9.115 */
const UD_DEF=["upd","date","sup","name","qty","unit","acc","place","file","note"];
function udCells(l){let f;if(l.includes("\t"))f=l.split("\t");else if(l.includes("|"))f=l.trim().replace(/^\|/,"").replace(/\|$/,"").split("|");else return null;
  return f.map(x=>{x=x.trim().replace(/^\*\*(.*)\*\*$/,"$1");return /^[—–\-]$/.test(x)?"":x})}
function udHead(f){const m=[];let hit=0;f.forEach((c,i)=>{const x=c.toLowerCase();let k="";
  if(/дат/.test(x))k="date";else if(/постав|продав/.test(x))k="sup";else if(/материал|наимен|товар/.test(x))k="name";else if(/^кол|кол-во|количе/.test(x))k="qty";
  else if(/^ед/.test(x))k="unit";else if(/принял|получил/.test(x))k="acc";else if(/мест|склад/.test(x))k="place";else if(/файл|pdf|стр/.test(x))k="file";
  else if(/замет|примеч|коммент/.test(x))k="note";else if(/упд|№|номер|док/.test(x))k="upd";
  if(k&&m.indexOf(k)<0){m[i]=k;hit++}});return hit>=3&&m.indexOf("upd")>=0&&m.indexOf("name")>=0?m:null}
const udNum=v=>{const q=String(v||"").replace(/[\s ]/g,"").replace(",",".");return q===""||!isFinite(+q)?null:+q};
function udParse(t){const out=[];let cur=null,map=UD_DEF;
  String(t||"").replace(/\r/g,"").split("\n").forEach(l=>{if(!l.trim()||/^\s*#/.test(l)||/^[\s|:\-–—+]+$/.test(l))return;const f=udCells(l);if(!f)return;
    const h=udHead(f);if(h){map=h;return}
    const v={};map.forEach((k,i)=>{if(k)v[k]=f[i]||""});
    if(!v.upd||!v.name)return;
    const it={name:v.name,qty:udNum(v.qty),unit:v.unit||""};
    const k=v.upd+"|"+(v.sup||"");if(!cur||cur.k!==k){cur=out.find(x=>x.k===k);if(!cur){cur={k,upd:v.upd,date:v.date||"",sup:v.sup||"",acc:"",place:"",file:"",note:"",items:[]};out.push(cur)}}
    ["acc","place","file","note"].forEach(x=>{if(v[x]&&!cur[x])cur[x]=v[x]});
    cur.items.push(it)});
  out.forEach(g=>{const m=/PDF\s*([A-J])\b[^0-9]*([\d\s,–—\-]+)/i.exec(g.file||"");g.fl=m?m[1].toUpperCase():"";g.pg=m?m[2].trim():"";
    if(!g.fl){const p=/стр\.?\s*([\d\s,–—\-]+)$/i.exec(g.file||"");g.pg=p?p[1].trim():"";g.fname=(g.file||"").replace(/стр\.?\s*[\d\s,–—\-]+$/i,"").trim()}
    udCheck(g)});
  return out}
/* проверка: материал — не просто число, есть количество, есть поставщик (без запретов: ⚠ и не входит в «Принять всё») */
function udCheck(g){const bad=[];if(!g.sup)bad.push("нет поставщика");
  g.items.forEach((x,k)=>{x.bad="";if(!/[A-Za-zА-Яа-яЁё]{2}/.test(x.name))x.bad="материал «"+x.name+"» — похоже, сдвинулись колонки";else if(x.qty==null||x.qty<=0)x.bad="нет количества";
    if(x.bad)bad.push("поз. "+(k+1)+": "+x.bad)});
  g.bad=bad;return bad}
const udNorm=s=>String(s||"").toLowerCase().replace(/\.pdf$/,"").replace(/[^a-zа-яё0-9]+/g,"");
/* PDF к УПД: по букве (PDF A стр. …) или по имени файла из колонки «Файл» */
function udFileOf(g){if(g.fl){const i=UD_L.indexOf(g.fl);return UD.files[i]||null}
  const n=udNorm(g.fname);if(!n)return null;return UD.files.find(f=>{const m=udNorm(f.name);return m&&(m===n||m.includes(n)||n.includes(m))})||null}
function udFileName(g){const f=udFileOf(g);return f?f.name:""}
async function udSrc(f){if(!f)return null;const key=f.name+"|"+f.size;if(UD.src[key])return UD.src[key];
  const fd=new FormData();fd.append("file",f);const j=await api("POST","/api/vs/updday/src",fd,true);UD.src[key]=j.id;return j.id}
/* одна приёмка: проверка УПД → материалы → место / принял / страницы PDF → чек-лист и завершение */
async function udAccept(g,photos){
  const j=await api("POST","/api/vs/upd/check",{upd:g.upd,supplier:g.sup,steps:true});const rid=j.receipt;
  if(j.result==="red")return {rid,status:"denied",warn:["по инструкции приёмка запрещена — откройте приёмку"]};
  const M=g.items.filter(x=>x.name);
  if(M.length&&!j.existing)await api("POST","/api/vs/receipt/upd_items",{receipt:rid,upd_doc:"",date:dsDate(g.date)||"",items:M.map((x,k)=>({no:k+1,name:x.name,unit:x.unit,qty:x.qty}))});
  const pages=[],pf=udFileOf(g);photos=(photos||[]).slice();
  if(pf){if(g.pg){const s=await udSrc(pf);if(s)pages.push({src:s,pages:g.pg})}else photos.push(pf)}   /* один PDF на УПД — прикрепляем целиком */
  for(const f of photos){const fd=new FormData();fd.append("receipt",rid);fd.append("kind",/pdf/i.test(f.type)?"document":"material");fd.append("uploaded_by",S.user.id);fd.append("file",await shrink(f));
    try{await api("POST","/api/collections/attachments/records",fd,true)}catch(er){toast("Файл «"+f.name+"»: "+er.message,"err")}}
  const r=await api("POST","/api/vs/updday/fill",{receipt:rid,place:g.place,accepted:g.acc,note:g.note,qty_doc:M.length?M.length+" поз. по УПД":"",pages,autocheck:UD.auto,complete:true});
  if((g.fl||g.fname)&&!pf)r.warn=(r.warn||[]).concat(["не выбран PDF "+(g.fl||"«"+g.fname+"»")+" — не прикреплён"]);
  return Object.assign({rid},r)}
const udStTxt=s=>!s?"":s.status==="completed"||s.status==="completed_remarks"?"✅ принят":s.status==="denied"?"⛔ запрещён":s.status==="in_progress"?"🟡 в работе":s.status==="pending_approval"?"🟡 ждёт согласования":s.status==="nonconformity"?"🟠 несоответствие":s.status;
async function udStatus(){if(!UD.rows.length)return;try{UD.st=await api("POST","/api/vs/updday/status",{upds:UD.rows.map(g=>g.upd)})}catch(_){UD.st={}}}
function udPaint(){const b=$("#udlist");if(!b)return;const R=UD.rows;
  if(!R.length){b.innerHTML=`<div class="muted">Вставьте текст от Claude или выберите файл — появится список УПД.</div>`;return}
  const st=g=>g.res||UD.st[g.upd],done=g=>{const s=st(g);return s&&/^completed/.test(s.status)};
  const left=R.filter(g=>!done(g)),okl=left.filter(g=>!g.bad.length),npos=R.reduce((s,g)=>s+g.items.length,0),nbad=left.length-okl.length,mg=can.manage()&&!S.user.scope;
  b.innerHTML=`<div class="row" style="gap:8px;align-items:center;flex-wrap:wrap;margin:6px 0"><b>${R.length} УПД · ${npos} поз.</b><span class="muted grow">${left.length?"осталось принять: "+left.length:"все приняты"}${nbad?` · <span style="color:#b45309">⚠ с ошибками: ${nbad} — проверьте, в «Принять всё» не входят</span>`:""}</span>
    ${okl.length?`<button class="btn acc" id="udall">✅ Принять всё (${okl.length})</button>`:""}</div>
   ${R.map((g,i)=>{const s=st(g),dn=done(g),fn=udFileName(g),pdf=g.fl||g.fname;return `<div data-udr="${i}" style="padding:8px 0;border-top:1px solid var(--line)"><div style="display:flex;gap:8px;align-items:center${dn?";opacity:.7":""}">
     <div class="grow" style="min-width:0;cursor:pointer" data-udo="${i}"><b>№ ${esc(g.upd)}</b> · ${esc(g.sup)} · <b>${g.items.length}</b> поз. <span class="muted">${g.open?"▲":"▼ материалы"}</span>
      <div class="muted" style="font-size:13px">${esc(g.date)}${g.place?" · 📍 "+esc(g.place):""}${g.acc?" · принял "+esc(g.acc):""}${pdf?` · 📄 ${fn?esc(fn)+(g.pg?" стр. "+esc(g.pg):""):`<span style="color:#b45309">⚠ PDF ${esc(g.fl||"«"+g.fname+"»")} не выбран</span>`}`:""}</div>
      ${g.bad.length?`<div style="color:#b45309;font-size:12px">⚠ проверьте: ${esc(g.bad.slice(0,3).join("; "))}${g.bad.length>3?" …":""}</div>`:""}
      ${(g.res&&g.res.warn||[]).map(w=>`<div style="color:#b45309;font-size:12px">⚠ ${esc(w)}</div>`).join("")}</div>
     <div style="flex:none;text-align:right">${s?`<div style="font-size:13px">${s.rid||s.id?`<a href="#/receipt/${esc(s.rid||s.id)}">${udStTxt(s)}</a>`:udStTxt(s)}</div>`:""}
      ${dn?(mg&&(s.rid||s.id)?`<button class="btn sm" data-udz="${i}" title="Удалить эту приёмку и принять заново по тексту выше">↻ Принять заново</button>`:"")
        :`<button class="btn sm ${g.bad.length?"":"acc"}" data-uda="${i}">${g.bad.length?"⚠ Принять":"✅ Принять"}</button>`}</div></div>
     ${g.open?`<ol style="margin:6px 0 0 18px;padding:0;font-size:13px">${g.items.map(x=>`<li${x.bad?` style="color:#b45309"`:""}>${esc(x.name)} — <b>${x.qty==null?"?":esc(String(x.qty))}</b> ${esc(x.unit)}${x.bad?" ⚠ "+esc(x.bad):""}</li>`).join("")}</ol>`:""}</div>`}).join("")}`;
  b.querySelectorAll("[data-udo]").forEach(x=>x.onclick=()=>{const g=R[+x.dataset.udo];g.open=!g.open;udPaint()});
  b.querySelectorAll("[data-uda]").forEach(x=>x.onclick=()=>{const g=R[+x.dataset.uda];
    if(g.bad.length&&!x.dataset.sure){x.dataset.sure=1;x.textContent="⚠ Точно? С ошибками";g.open=true;return}udOne(+x.dataset.uda,x)});
  b.querySelectorAll("[data-udz]").forEach(x=>x.onclick=()=>{if(!x.dataset.sure){x.dataset.sure=1;x.textContent="↻ Точно? Старая удалится";x.classList.add("r");return}udRedo(+x.dataset.udz,x)});
  const al=$("#udall");if(al)al.onclick=()=>udAll(al)}
async function udOne(i,btn){const g=UD.rows[i];if(!g||g.busy)return;g.busy=1;if(btn){btn.disabled=true;btn.textContent="⏳"}
  try{g.res=await udAccept(g);toast("УПД № "+g.upd+": "+udStTxt(g.res)+(g.res.warn&&g.res.warn.length?" · ⚠ "+g.res.warn[0]:""),g.res.warn&&g.res.warn.length?"":"ok")}
  catch(er){g.res={status:"",warn:[er.message]};toast("УПД № "+g.upd+": "+er.message,"err")}finally{g.busy=0;udPaint()}}
/* ↻ ошибочно принятую — удалить (причина в журнал) и принять заново по текущему тексту */
async function udRedo(i,btn){const g=UD.rows[i],s=g&&(g.res||UD.st[g.upd]);if(!g||g.busy||!s)return;g.busy=1;btn.disabled=true;btn.textContent="⏳";
  try{await api("POST","/api/vs/receipt/delete",{receipt:s.rid||s.id,reason:"↻ Принять заново («УПД за день»): данные исправлены"});
    g.res=null;delete UD.st[g.upd];g.busy=0;await udOne(i,null);try{await load(["receipts"])}catch(_){}}
  catch(er){g.busy=0;toast("УПД № "+g.upd+": "+er.message,"err");udPaint()}}
async function udAll(btn){if(UD.busy)return;UD.busy=1;btn.disabled=true;const R=UD.rows.filter(g=>{const s=g.res||UD.st[g.upd];return !(s&&/^completed/.test(s.status))&&!g.bad.length});let n=0;
  try{for(const g of R){btn.textContent=`⏳ ${++n} из ${R.length}…`;try{g.res=await udAccept(g)}catch(er){g.res={status:"",warn:[er.message]}}udPaint()}
    const bad=R.filter(g=>!g.res||!/^completed/.test(g.res.status)).length;toast(`Принято: ${R.length-bad} из ${R.length}`+(bad?` · ⚠ осталось: ${bad} — см. список`:""),bad?"":"ok")}
  finally{UD.busy=0;udPaint();try{await load(["receipts"])}catch(_){}}}
function udFilesPaint(){const b=$("#udfn");if(b)b.innerHTML=UD.files.length?UD.files.map((f,i)=>`<span class="pill b" style="margin:2px">${i<10?"PDF "+UD_L[i]+" = ":""}${esc(f.name)}</span>`).join(""):`<span class="muted">PDF не выбраны (можно и без них)</span>`}
async function vUpdDay(id,changed){if(!udOk()){location.hash="#/home";return}if(changed&&$("#udt"))return;
  $("#main").innerHTML=`<h1>📥 УПД за день</h1><div class="muted" style="margin:-6px 0 10px">1 · «📂 Файлы» — файл от Claude и PDF сразу (или вставьте текст) &nbsp; 2 · «✅ Принять» — у каждого или всё сразу. Каждый УПД — своя приёмка с материалами, местом, «принял» и своими страницами PDF.</div>
   <div class="card"><textarea id="udt" rows="4" placeholder="#УПД ЗА ДЕНЬ … — вставьте сюда"></textarea>
    <div class="row" style="gap:8px;flex-wrap:wrap;align-items:center;margin-top:6px"><label class="btn">📂 Файлы: текст и PDF<input type="file" id="udf" multiple hidden accept=".txt,.tsv,.csv,text/plain,text/tab-separated-values,application/pdf"></label><label class="btn" title="Склеенный PDF со многими УПД — программа сама прочитает каждый (без Claude)">📄 Из PDF (много УПД)<input type="file" id="udxpdf" hidden accept="application/pdf,.pdf"></label><span id="udfn" class="grow"></span></div>
    <div id="udxps"></div>
    <label class="chk" style="display:flex;gap:8px;align-items:center;margin-top:8px"><input type="checkbox" id="udau" ${UD.auto?"checked":""}> Отметить чек-лист и завершить приёмку (я проверил груз)</label></div>
   <div class="card" id="udlist"></div>
   <details class="card" id="udman"><summary><b>✏ Короткая приёмка вручную</b> <span class="muted">— УПД, поставщик, принял, место, материалы, фото</span></summary>
    <div class="row" style="gap:8px;flex-wrap:wrap;margin-top:8px"><div class="grow"><label class="f">УПД №</label><input id="udmn"></div><div class="grow"><label class="f">Дата УПД</label><input id="udmd" type="date"></div></div>
    <label class="f">Поставщик</label><input id="udms" data-sug="supplier" data-chips>
    <div class="row" style="gap:8px;flex-wrap:wrap"><div class="grow"><label class="f">Принял</label><input id="udma" value="${esc(S.user.name||"")}"></div><div class="grow"><label class="f">Место</label><input id="udmp" placeholder="1 Ангар"></div></div>
    <label class="f">Материалы</label><div id="udmm">${matEdHtml([{name:"",qty:null,unit:""}],"udme")}</div>
    <div class="row" style="gap:8px;flex-wrap:wrap;align-items:center;margin-top:8px"><label class="btn">📷 Фото / PDF<input type="file" id="udmf" multiple hidden accept="image/*,application/pdf"></label><span id="udmfn" class="muted grow"></span>
     <button class="btn acc" id="udmok">✅ Принять</button></div><div id="udmr" class="muted" style="margin-top:6px"></div></details>`;
  const t=$("#udt"),take=async()=>{if(t.value===UD.text&&UD.rows.length)return;UD.text=t.value;UD.rows=udParse(t.value);await udStatus();udPaint()};
  t.addEventListener("paste",()=>setTimeout(take,50));t.addEventListener("change",take);
  $("#udf").onchange=async e=>{const all=[...e.target.files],tx=all.filter(f=>!/pdf$/i.test(f.type)&&!/\.pdf$/i.test(f.name)),pd=all.filter(f=>tx.indexOf(f)<0);
    if(pd.length){UD.files=pd.slice(0,60);UD.src={}}
    if(tx.length){let s="";for(const f of tx)s+=(await f.text())+"\n";t.value=s;await take()}else{udFilesPaint();udPaint()}udFilesPaint()};
  $("#udau").onchange=e=>{UD.auto=e.target.checked};
  /* 1.9.129: «📄 Из PDF (много УПД)» — сервер читает каждую страницу (ocr_upd.py), склеивает УПД, ищет дубли и не-УПД, сверяет суммы → текст «УПД за день» */
  $("#udxpdf").onchange=async e=>{const f=e.target.files[0];e.target.value="";if(!f)return;const box=$("#udxps");
    const say=h=>{box.innerHTML=`<div class="banner" style="margin-top:8px">${h}</div>`};
    try{say("⏳ Загружаю PDF…");const src=await udSrc(f);let st=await api("POST","/api/vs/updday/multi",{src});
      say(`⏳ Читаю страницы (${st.pages||"?"} шт.) — примерно 10–30 секунд на страницу. Можно не ждать: оставьте окно открытым.`);
      for(;;){await new Promise(r=>setTimeout(r,4000));st=await api("GET","/api/vs/updday/multi/"+src);if(st.done)break;
        if(!document.body.contains(box))return;say(`⏳ Читаю: страница ${esc(st.prog||"…")} · ${Math.floor((st.sec||0)/60)} мин ${(st.sec||0)%60} с`)}
      if(st.error){box.innerHTML=`<div class="banner red" style="margin-top:8px">${esc(st.error)}</div>`;return}
      UD.files=[f];t.value=st.text;await take();udFilesPaint();
      const W=st.upds.filter(u=>u.warn&&u.warn.length);
      box.innerHTML=`<div class="banner" style="margin-top:8px;border-left:4px solid #22c55e">📄 ${esc(st.name)}: страниц <b>${st.pages}</b> → УПД <b>${st.upds.length}</b>, позиций <b>${st.upds.reduce((a,u)=>a+u.n,0)}</b>${st.dups.length?` · дубли пропущены: стр. ${st.dups.map(d=>d.page).join(", ")}`:""}</div>
       ${W.length?`<div class="banner" style="margin-top:6px;border-left:4px solid #f59e0b">⚠ Проверьте по PDF:<br>${W.map(u=>`УПД № ${esc(u.no)} (стр. ${esc(u.pages)}): ${u.warn.map(esc).join("; ")}`).join("<br>")}</div>`:""}
       ${st.skipped.length?`<div class="banner" style="margin-top:6px;border-left:4px solid #f59e0b">👁 Не УПД или не прочитались — посмотрите глазами: стр. ${st.skipped.map(x=>x.page).join(", ")} (сертификаты, паспорта, доверенности пропускаются; перевёрнутый скан — впишите вручную ниже)</div>`:""}
       <div class="muted" style="margin-top:6px">«Принял» и «Место» — от руки, программа их не читает: впишите в тексте или в приёмке.</div>`}
    catch(er){box.innerHTML=`<div class="banner red" style="margin-top:8px">${esc(er.message)}</div>`}};
  {const mm=$("#udmm");let mats=[{name:"",qty:null,unit:""}];matEdBind(mm,()=>mats,v=>mats=v)}
  let ph=[];$("#udmf").onchange=e=>{ph=[...e.target.files];$("#udmfn").textContent=ph.length?ph.map(f=>f.name).join(", "):""};
  $("#udmok").onclick=e=>act(e.target,async()=>{const n=$("#udmn").value.trim();if(!n)throw new Error("Впишите номер УПД");
    const dd=$("#udmd").value;const g={upd:n,date:dd?dd.split("-").reverse().join("."):"",sup:$("#udms").value.trim(),acc:$("#udma").value.trim(),place:$("#udmp").value.trim(),fl:"",pg:"",note:"",items:matEdRead($("#udmm")).filter(x=>x.name)};
    const r=await udAccept(g,ph);$("#udmr").innerHTML=`УПД № ${esc(n)}: <a href="#/receipt/${esc(r.rid)}">${udStTxt(r)}</a>`+(r.warn||[]).map(w=>`<div style="color:#b45309">⚠ ${esc(w)}</div>`).join("");
    ph=[];$("#udmf").value="";$("#udmfn").textContent=""},"Приёмка записана");
  if(UD.rows.length){t.value=UD.text||"";}udFilesPaint();udPaint()}
window.vUpdDay=vUpdDay;window.udParse=udParse;window.udCheck=udCheck;
