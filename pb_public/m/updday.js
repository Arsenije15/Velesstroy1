/* VELESSTROY — часть программы «📥 УПД за день» (1.9.114). Грузится из index.html, только когда раздел открывают.
   Вечером Claude присылает один текст по всем УПД за день (#УПД ЗА ДЕНЬ …) → вставил → 📎 те же PDF (A, B… по порядку) → «✅ Принять» у каждого или «Принять всё».
   Каждый УПД — своя приёмка: материалы, место, принял, его страницы PDF. Короткая приёмка вручную — тут же: УПД, поставщик, принял, место, материалы, фото. */
const UD={rows:[],files:[],src:{},st:{},busy:0,auto:true};
const udOk=()=>!!S.user&&!S.user.scope&&can.write();
const UD_L="ABCDEFGHIJ";
/* текст → УПД: колонки УПД № | Дата УПД | Поставщик | Материал | Кол-во | Ед. | Принял | Место | Файл | Заметка (табуляция; «|» тоже можно) */
function udParse(t){const out=[];let cur=null;
  String(t||"").replace(/\r/g,"").split("\n").forEach(l=>{if(!l.trim()||/^\s*#/.test(l))return;const f=(l.includes("\t")?l.split("\t"):l.split("|")).map(x=>x.trim());
    if(/^упд/i.test(f[0])&&/постав/i.test(l))return;   /* заголовок */
    if(f.length<5||!f[0]||!f[3])return;
    const q=String(f[4]||"").replace(/\s/g,"").replace(",",".");
    const it={name:f[3],qty:q===""?null:(isFinite(+q)?+q:null),unit:f[5]||""};
    const k=f[0]+"|"+f[2];if(!cur||cur.k!==k){cur=out.find(x=>x.k===k);if(!cur){cur={k,upd:f[0],date:f[1]||"",sup:f[2]||"",acc:f[6]||"",place:f[7]||"",file:"",note:"",items:[]};out.push(cur)}}
    if(f[6]&&!cur.acc)cur.acc=f[6];if(f[7]&&!cur.place)cur.place=f[7];if(f[8]&&!cur.file)cur.file=f[8];if(f[9]&&!cur.note)cur.note=f[9];
    cur.items.push(it)});
  out.forEach(g=>{const m=/PDF\s*([A-J])\b[^0-9]*([\d\s,–—\-]+)/i.exec(g.file||"");g.fl=m?m[1].toUpperCase():"";g.pg=m?m[2].trim():""});
  return out}
function udFileName(g){const i=UD_L.indexOf(g.fl);return i>=0&&UD.files[i]?UD.files[i].name:""}
async function udSrc(letter){const i=UD_L.indexOf(letter),f=UD.files[i];if(!f)return null;if(UD.src[letter])return UD.src[letter];
  const fd=new FormData();fd.append("file",f);const j=await api("POST","/api/vs/updday/src",fd,true);UD.src[letter]=j.id;return j.id}
/* одна приёмка: проверка УПД → материалы → место / принял / страницы PDF → чек-лист и завершение */
async function udAccept(g,photos){
  const j=await api("POST","/api/vs/upd/check",{upd:g.upd,supplier:g.sup,steps:true});const rid=j.receipt;
  if(j.result==="red")return {rid,status:"denied",warn:["по инструкции приёмка запрещена — откройте приёмку"]};
  const M=g.items.filter(x=>x.name);
  if(M.length&&!j.existing)await api("POST","/api/vs/receipt/upd_items",{receipt:rid,upd_doc:"",date:dsDate(g.date)||"",items:M.map((x,k)=>({no:k+1,name:x.name,unit:x.unit,qty:x.qty}))});
  const pages=[];if(g.fl&&g.pg){const s=await udSrc(g.fl);if(s)pages.push({src:s,pages:g.pg})}
  for(const f of photos||[]){const fd=new FormData();fd.append("receipt",rid);fd.append("kind",/pdf/i.test(f.type)?"document":"material");fd.append("uploaded_by",S.user.id);fd.append("file",await shrink(f));
    try{await api("POST","/api/collections/attachments/records",fd,true)}catch(er){toast("Файл «"+f.name+"»: "+er.message,"err")}}
  const r=await api("POST","/api/vs/updday/fill",{receipt:rid,place:g.place,accepted:g.acc,note:g.note,qty_doc:M.length?M.length+" поз. по УПД":"",pages,autocheck:UD.auto,complete:true});
  if(g.fl&&g.pg&&!UD.files[UD_L.indexOf(g.fl)])r.warn=(r.warn||[]).concat(["не выбран PDF "+g.fl+" — страницы не прикреплены"]);
  return Object.assign({rid},r)}
const udStTxt=s=>!s?"":s.status==="completed"||s.status==="completed_remarks"?"✅ принят":s.status==="denied"?"⛔ запрещён":s.status==="in_progress"?"🟡 в работе":s.status==="pending_approval"?"🟡 ждёт согласования":s.status==="nonconformity"?"🟠 несоответствие":s.status;
async function udStatus(){if(!UD.rows.length)return;try{UD.st=await api("POST","/api/vs/updday/status",{upds:UD.rows.map(g=>g.upd)})}catch(_){UD.st={}}}
function udPaint(){const b=$("#udlist");if(!b)return;const R=UD.rows;
  if(!R.length){b.innerHTML=`<div class="muted">Вставьте текст от Claude — появится список УПД.</div>`;return}
  const done=g=>{const s=g.res||UD.st[g.upd];return s&&/^completed/.test(s.status)};const left=R.filter(g=>!done(g)).length,npos=R.reduce((s,g)=>s+g.items.length,0);
  b.innerHTML=`<div class="row" style="gap:8px;align-items:center;flex-wrap:wrap;margin:6px 0"><b>${R.length} УПД · ${npos} поз.</b><span class="muted grow">${left?"осталось принять: "+left:"все приняты"}</span>
    ${left?`<button class="btn acc" id="udall">✅ Принять всё (${left})</button>`:""}</div>
   ${R.map((g,i)=>{const s=g.res||UD.st[g.upd],dn=done(g),fn=udFileName(g);return `<div data-udr="${i}" style="display:flex;gap:8px;align-items:center;padding:8px 0;border-top:1px solid var(--line)${dn?";opacity:.6":""}">
     <div class="grow" style="min-width:0"><b>№ ${esc(g.upd)}</b> · ${esc(g.sup)} · <b>${g.items.length}</b> поз.
      <div class="muted" style="font-size:13px">${esc(g.date)}${g.place?" · 📍 "+esc(g.place):""}${g.acc?" · принял "+esc(g.acc):""}${g.fl?` · PDF ${esc(g.fl)} стр. ${esc(g.pg)}${fn?"":` <span style="color:#b45309">⚠ PDF ${esc(g.fl)} не выбран</span>`}`:""}</div>
      ${(g.res&&g.res.warn||[]).map(w=>`<div style="color:#b45309;font-size:12px">⚠ ${esc(w)}</div>`).join("")}</div>
     <div style="flex:none;text-align:right">${s?`<div style="font-size:13px">${s.rid||s.id?`<a href="#/receipt/${esc(s.rid||s.id)}">${udStTxt(s)}</a>`:udStTxt(s)}</div>`:""}${dn?"":`<button class="btn sm acc" data-uda="${i}">✅ Принять</button>`}</div></div>`}).join("")}`;
  b.querySelectorAll("[data-uda]").forEach(x=>x.onclick=()=>udOne(+x.dataset.uda,x));
  const al=$("#udall");if(al)al.onclick=()=>udAll(al)}
async function udOne(i,btn){const g=UD.rows[i];if(!g||g.busy)return;g.busy=1;if(btn){btn.disabled=true;btn.textContent="⏳"}
  try{g.res=await udAccept(g);toast("УПД № "+g.upd+": "+udStTxt(g.res)+(g.res.warn&&g.res.warn.length?" · ⚠ "+g.res.warn[0]:""),g.res.warn&&g.res.warn.length?"":"ok")}
  catch(er){g.res={status:"",warn:[er.message]};toast("УПД № "+g.upd+": "+er.message,"err")}finally{g.busy=0;udPaint()}}
async function udAll(btn){if(UD.busy)return;UD.busy=1;btn.disabled=true;const R=UD.rows.filter(g=>{const s=g.res||UD.st[g.upd];return !(s&&/^completed/.test(s.status))});let n=0;
  try{for(const g of R){btn.textContent=`⏳ ${++n} из ${R.length}…`;try{g.res=await udAccept(g)}catch(er){g.res={status:"",warn:[er.message]}}udPaint()}
    const bad=R.filter(g=>!g.res||!/^completed/.test(g.res.status)).length;toast(`Принято: ${R.length-bad} из ${R.length}`+(bad?` · ⚠ осталось: ${bad} — см. список`:""),bad?"":"ok")}
  finally{UD.busy=0;udPaint();try{await load(["receipts"])}catch(_){}}}
function udFilesPaint(){const b=$("#udfn");if(b)b.innerHTML=UD.files.length?UD.files.map((f,i)=>`<span class="pill b" style="margin:2px">PDF ${UD_L[i]} = ${esc(f.name)}</span>`).join(""):`<span class="muted">PDF не выбраны (можно и без них)</span>`}
async function vUpdDay(id,changed){if(!udOk()){location.hash="#/home";return}if(changed&&$("#udt"))return;
  $("#main").innerHTML=`<h1>📥 УПД за день</h1><div class="muted" style="margin:-6px 0 10px">1 · вставьте текст от Claude &nbsp; 2 · 📎 те же PDF по порядку (A, B…) &nbsp; 3 · «✅ Принять» — у каждого или всё сразу. Каждый УПД — своя приёмка с материалами, местом, «принял» и своими страницами PDF.</div>
   <div class="card"><textarea id="udt" rows="4" placeholder="#УПД ЗА ДЕНЬ … — вставьте сюда"></textarea>
    <div class="row" style="gap:8px;flex-wrap:wrap;align-items:center;margin-top:6px"><label class="btn">📎 PDF (A, B… по порядку)<input type="file" id="udf" multiple hidden accept="application/pdf"></label><span id="udfn" class="grow"></span></div>
    <label class="chk" style="display:flex;gap:8px;align-items:center;margin-top:8px"><input type="checkbox" id="udau" ${UD.auto?"checked":""}> Отметить чек-лист и завершить приёмку (я проверил груз)</label></div>
   <div class="card" id="udlist"></div>
   <details class="card" id="udman"><summary><b>✏ Короткая приёмка вручную</b> <span class="muted">— УПД, поставщик, принял, место, материалы, фото</span></summary>
    <div class="row" style="gap:8px;flex-wrap:wrap;margin-top:8px"><div class="grow"><label class="f">УПД №</label><input id="udmn"></div><div class="grow"><label class="f">Дата УПД</label><input id="udmd" type="date"></div></div>
    <label class="f">Поставщик</label><input id="udms" data-sug="supplier" data-chips>
    <div class="row" style="gap:8px;flex-wrap:wrap"><div class="grow"><label class="f">Принял</label><input id="udma" value="${esc(S.user.name||"")}"></div><div class="grow"><label class="f">Место</label><input id="udmp" placeholder="1 Ангар"></div></div>
    <label class="f">Материалы</label><div id="udmm">${matEdHtml([{name:"",qty:null,unit:""}],"udme")}</div>
    <div class="row" style="gap:8px;flex-wrap:wrap;align-items:center;margin-top:8px"><label class="btn">📷 Фото / PDF<input type="file" id="udmf" multiple hidden accept="image/*,application/pdf"></label><span id="udmfn" class="muted grow"></span>
     <button class="btn acc" id="udmok">✅ Принять</button></div><div id="udmr" class="muted" style="margin-top:6px"></div></details>`;
  const t=$("#udt"),take=async()=>{UD.text=t.value;UD.rows=udParse(t.value);await udStatus();udPaint()};
  t.addEventListener("paste",()=>setTimeout(take,50));t.addEventListener("change",take);
  $("#udf").onchange=e=>{UD.files=[...e.target.files].slice(0,10);UD.src={};udFilesPaint();udPaint()};
  $("#udau").onchange=e=>{UD.auto=e.target.checked};
  {const mm=$("#udmm");let mats=[{name:"",qty:null,unit:""}];matEdBind(mm,()=>mats,v=>mats=v)}
  let ph=[];$("#udmf").onchange=e=>{ph=[...e.target.files];$("#udmfn").textContent=ph.length?ph.map(f=>f.name).join(", "):""};
  $("#udmok").onclick=e=>act(e.target,async()=>{const n=$("#udmn").value.trim();if(!n)throw new Error("Впишите номер УПД");
    const dd=$("#udmd").value;const g={upd:n,date:dd?dd.split("-").reverse().join("."):"",sup:$("#udms").value.trim(),acc:$("#udma").value.trim(),place:$("#udmp").value.trim(),fl:"",pg:"",note:"",items:matEdRead($("#udmm")).filter(x=>x.name)};
    const r=await udAccept(g,ph);$("#udmr").innerHTML=`УПД № ${esc(n)}: <a href="#/receipt/${esc(r.rid)}">${udStTxt(r)}</a>`+(r.warn||[]).map(w=>`<div style="color:#b45309">⚠ ${esc(w)}</div>`).join("");
    ph=[];$("#udmf").value="";$("#udmfn").textContent=""},"Приёмка записана");
  if(UD.rows.length){t.value=UD.text||"";}udFilesPaint();udPaint()}
window.vUpdDay=vUpdDay;window.udParse=udParse;
