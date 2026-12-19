/* VELESSTROY — часть программы 1.9.120: «📝 Заявка по ПИД», «📓 Дневник Арсения», «🔄 Обновить программу».
   Грузится из index.html, только когда раздел открывают. S, api, $, esc, modal, act, toast, fileToken, shrink, printRequest — из index.html. */
const PZ={head:null,def:null,rows:null,cand:{}};
const PZ_LS="vs_pidzay_v1";
const pzToday=()=>{const d=new Date();return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0")};
const pzDmy=s=>{const m=String(s||"").match(/^(\d{4})-(\d{2})-(\d{2})/);return m?m[3]+"."+m[2]+"."+m[1]:String(s||"")};
function pzLoad(){let o={};try{o=JSON.parse(localStorage.getItem(PZ_LS)||"{}")||{}}catch(_){o={}}return o}
function pzSave(){try{localStorage.setItem(PZ_LS,JSON.stringify({rows:PZ.rows,date:PZ.date,kind:PZ.kind,headLocal:PZ.headLocal||null}))}catch(_){}}
const PZ_HF=[["object","Обособленное подразделение, проект"],["planned_date","Планируемая дата получения ТМЦ"],["from_wh","Со склада (склад отправителя)"],["to_org","Для (организация / склад получателя)"],["recipient","МОЛ (должность, ФИО получателя)"],["contract_no","По договору №"],["contract_date","Договор от"],["poa_no","Доверенность №"],["poa_date","Доверенность от"]];
const pzHead=()=>Object.assign({},PZ.head||{},PZ.headLocal||{});
// ПИД → строки оперативки (все поставки: контрагент, № и дата УПД)
async function pzFind(pid){pid=String(pid||"").replace(/\s+/g,"");if(!pid)return [];if(PZ.cand[pid])return PZ.cand[pid];
  const f=encodeURIComponent(`pid="${pid.replace(/"/g,"")}"`);
  const j=await api("GET",`/api/collections/oper_rows/records?perPage=100&skipTotal=1&sort=line_no&filter=${f}`);
  const seen=new Set(),out=[];(j.items||[]).forEach(o=>{const k=[o.supplier,o.torg,o.torg_date,o.name_supp,o.unit].join("|");if(seen.has(k))return;seen.add(k);out.push(o)});
  PZ.cand[pid]=out;return out}
// 1.9.122: ед. изм. — как в остальной программе: unit_c, потом unit (не «0»); несколько УПД в одной ячейке — каждый с новой строки
const pzUnit=c=>[c&&c.unit_c,c&&c.unit].map(x=>String(x||"").trim()).find(x=>x&&!/^[\d.,\s]+$/.test(x))||"";
const pzDoc=c=>{let t=String(c.torg||"").trim().replace(/\s*[;,]\s*/g," ");const d=c.torg_date?pzDmy(c.torg_date):"";if(d&&t&&t.indexOf(d)<0)t+=" "+d;
  return t.replace(/(\d{1,2}\.\d{1,2}\.\d{2,4})\s+(?=\S)/g,"$1\n").trim()};
function pzItem(r){const c=(PZ.cand[String(r.pid||"").replace(/\s+/g,"")]||[])[r.sel||0];
  if(!c)return {rd:r.pid,project_name:r.mname||"",name1c:"",objcode:r.obj||"",unit:r.unit||"",fact_unit:r.unit||"",qty_ordered:r.qty,supplier:"",supply_doc:""};
  const u=pzUnit(c);
  return {rd:r.pid,project_name:c.name_proj||c.name_1c||c.name_supp||"",name1c:c.name_1c||c.name_supp||"",objcode:c.code||c.subobject||"",unit:u,fact_unit:u,qty_ordered:r.qty,
    supplier:c.supplier||"",supply_doc:pzDoc(c)}}
async function vPidZay(){
  if(!S.user)return;
  if(!PZ.rows){const o=pzLoad();PZ.rows=Array.isArray(o.rows)&&o.rows.length?o.rows:[{pid:"",qty:"",sel:0}];PZ.date=o.date||pzToday();PZ.kind=o.kind||"непроектные";PZ.headLocal=o.headLocal||null}
  if(!PZ.head){try{const j=await api("GET","/api/vs/pidzay/head");PZ.head=j.head;PZ.def=j.def}catch(e){PZ.head={};toast(e.message,"err")}}
  await Promise.all(PZ.rows.filter(r=>r.pid).map(r=>pzFind(r.pid).catch(()=>[])));
  const H=pzHead();
  const rowHtml=(r,i)=>{const pid=String(r.pid||"").replace(/\s+/g,""),C=PZ.cand[pid]||[],c=C[r.sel||0];
    const info=!pid?`<div class="muted">Введите ПИД — название, ед. изм., поставщик и УПД подставятся из оперативки.</div>`
      :!C.length?`<div class="banner yellow" style="margin-top:6px;font-size:14px">ПИД ${esc(pid)} не найден в оперативке — можно вписать вручную.</div>
        <div class="g2x" style="margin-top:6px"><div><label class="f">Наименование МТР</label><input data-pzm="${i}" value="${esc(r.mname||"")}"></div><div><label class="f">Ед. изм.</label><input data-pzu="${i}" value="${esc(r.unit||"")}"></div></div>`
      :`<div style="margin-top:6px;line-height:1.5"><span class="pill g">найдено в оперативке</span>
        <div><span class="muted">Проектное наименование:</span> ${esc(c.name_proj||c.name_1c||c.name_supp||"")}</div>
        <div><span class="muted">В 1С (складское):</span> ${esc(c.name_1c||c.name_supp||"")}</div>
        <div><span class="muted">Ед. изм.:</span> ${esc(pzUnit(c))} · <span class="muted">Объект / код подобъекта:</span> ${esc(c.code||c.subobject||"—")}</div></div>
        ${C.length>1?`<div style="margin-top:6px"><b>Поставок по этому ПИД: ${C.length}</b> — выберите УПД:</div>${C.map((x,k)=>`<label class="row" style="gap:6px;align-items:center;margin-top:4px"><input type="radio" name="pzs${i}" data-pzs="${i}" value="${k}" ${k===(r.sel||0)?"checked":""}> ${esc(x.supplier||"—")} · ${x.torg?"№ "+esc(pzDoc(x)).replace(/\n/g,"; "):"<span class='pill y'>нет УПД</span>"}${x.name_supp&&x.name_supp!==(c.name_supp||"")?` · <span class="muted">${esc(x.name_supp)}</span>`:""}</label>`).join("")}`
          :`<div><span class="muted">Поставщик / УПД:</span> ${esc(c.supplier||"—")} · ${c.torg?"№ "+esc(pzDoc(c)).replace(/\n/g,"; "):"<span class='pill y'>нет УПД</span>"}</div>`}`;
    return `<div class="card" style="padding:10px;margin-top:8px"><div class="row" style="gap:8px;align-items:flex-end">
      <div style="width:130px"><label class="f">ПИД</label><input data-pzp="${i}" value="${esc(r.pid||"")}" inputmode="numeric" placeholder="109635" enterkeyhint="next"></div>
      <div style="width:100px"><label class="f">Количество</label><input data-pzq="${i}" value="${esc(r.qty||"")}" inputmode="decimal"></div>
      <div class="grow"></div>${PZ.rows.length>1?`<button class="btn sm" data-pzx="${i}" aria-label="Убрать строку">✕</button>`:""}</div>${info}</div>`};
  $("#main").innerHTML=`<h1>📝 Заявка по ПИД</h1>
   <div class="card"><div class="muted" style="line-height:1.5">${esc(H.from_wh||"")} → ${esc(H.to_org||"")}<br>${esc(H.recipient||"")}<br>Договор ${esc(H.contract_no||"")} · дов. ${esc(H.poa_no||"")}${H.poa_date?" от "+esc(H.poa_date):""}</div>
    <div class="row" style="gap:6px;margin-top:6px"><button class="btn sm" id="pzh">✎ Изменить шапку</button>${PZ.headLocal?`<button class="btn sm" id="pzhr">↺ Шапка по умолчанию</button>`:""}</div>
    <div class="g2x" style="margin-top:8px"><div><label class="f" for="pzd">Дата</label><input type="date" id="pzd" value="${esc(PZ.date)}"></div>
     <div><label class="f" for="pzk">Вид ТМЦ</label><select id="pzk"><option value="непроектные" ${PZ.kind==="непроектные"?"selected":""}>Не проектные</option><option value="проектные" ${PZ.kind==="проектные"?"selected":""}>Проектные</option></select></div></div></div>
   <div id="pzrows">${PZ.rows.map(rowHtml).join("")}</div>
   <div class="row" style="gap:8px;margin-top:10px"><button class="btn grow" id="pzadd">＋ Строка</button><button class="btn p grow" id="pzpdf">🖨 Сохранить PDF</button></div>
   <div class="muted" style="margin-top:6px">PDF — в форме бумажной заявки (Приложение №1 к приказу №П-897), без номера; строки подписей внизу — пустые. В окне печати выберите «Сохранить как PDF».</div>
   <div class="row" style="margin-top:8px"><button class="btn sm" id="pzclr">Очистить заявку</button></div>`;
  const keep=()=>{pzSave()};
  $("#pzd").onchange=e=>{PZ.date=e.target.value;keep()};$("#pzk").onchange=e=>{PZ.kind=e.target.value;keep()};
  document.querySelectorAll("[data-pzq]").forEach(x=>x.oninput=()=>{PZ.rows[+x.dataset.pzq].qty=x.value;keep()});
  document.querySelectorAll("[data-pzm]").forEach(x=>x.oninput=()=>{PZ.rows[+x.dataset.pzm].mname=x.value;keep()});
  document.querySelectorAll("[data-pzu]").forEach(x=>x.oninput=()=>{PZ.rows[+x.dataset.pzu].unit=x.value;keep()});
  document.querySelectorAll("[data-pzs]").forEach(x=>x.onchange=()=>{PZ.rows[+x.dataset.pzs].sel=+x.value;keep();vPidZay()});
  document.querySelectorAll("[data-pzx]").forEach(x=>x.onclick=()=>{PZ.rows.splice(+x.dataset.pzx,1);keep();vPidZay()});
  document.querySelectorAll("[data-pzp]").forEach(x=>{const go=()=>{const i=+x.dataset.pzp,v=x.value.trim();if(v===PZ.rows[i].pid)return;PZ.rows[i].pid=v;PZ.rows[i].sel=0;keep();
      act(null,async()=>{await pzFind(v);await vPidZay();const q=document.querySelector(`[data-pzq="${i}"]`);if(q&&!q.value)q.focus()})};
    x.onchange=go;x.onkeydown=e=>{if(e.key==="Enter"){e.preventDefault();go()}}});
  $("#pzadd").onclick=()=>{PZ.rows.push({pid:"",qty:"",sel:0});keep();vPidZay().then(()=>{const l=document.querySelectorAll("[data-pzp]");if(l.length)l[l.length-1].focus()})};
  $("#pzclr").onclick=()=>{if(!confirm("Очистить строки заявки?"))return;PZ.rows=[{pid:"",qty:"",sel:0}];keep();vPidZay()};
  {const r=$("#pzhr");if(r)r.onclick=()=>{PZ.headLocal=null;keep();vPidZay()}}
  $("#pzh").onclick=()=>pzHeadModal();
  $("#pzpdf").onclick=()=>{const R=PZ.rows.filter(r=>String(r.pid||"").trim()||r.mname);
    if(!R.length){toast("Добавьте хотя бы одну строку с ПИД","err");return}
    const noq=R.filter(r=>!String(r.qty||"").trim()).length;if(noq&&!confirm(`В ${noq} строк(ах) не указано количество. Всё равно сохранить PDF?`))return;
    const h=pzHead();const r={number:"",req_date:PZ.date,tmc_kind:PZ.kind,object:h.object,planned_date:h.planned_date,from_wh:h.from_wh,to_org:h.to_org,recipient:h.recipient,contract_no:h.contract_no,contract_date:h.contract_date,poa_no:h.poa_no,poa_date:h.poa_date};
    const items=R.map(x=>Object.assign(pzItem(x),{qty_ordered:String(x.qty||"").replace(",",".")}));
    printRequest(r,items,null,{noSrc:true,noTopDate:true})/* 1.9.122: подписи внизу — пустые строки, как на бумаге */}}
function pzHeadModal(){const h=pzHead(),adm=!S.user.scope&&["admin","manager"].includes(S.user.role);
  modal(`<h3>✎ Шапка заявки</h3><div class="muted">Меняется только в этой заявке на этом устройстве.${adm?" Кнопка «Сохранить по умолчанию» — для всех.":""}</div>
   ${PZ_HF.map(f=>`<label class="f" for="pzf_${f[0]}">${esc(f[1])}</label><input id="pzf_${f[0]}" value="${esc(h[f[0]]||"")}">`).join("")}
   <div class="row" style="margin-top:12px;gap:6px;flex-wrap:wrap"><button class="btn p grow" id="pzfok">Применить</button>${adm?`<button class="btn" id="pzfdef">💾 Сохранить по умолчанию</button>`:""}<button class="btn" data-close>Отмена</button></div>`,
  box=>{const read=()=>{const o={};PZ_HF.forEach(f=>{o[f[0]]=$("#pzf_"+f[0],box).value.trim()});return o};
    $("#pzfok",box).onclick=()=>{PZ.headLocal=read();pzSave();closeModal();vPidZay()};
    const d=$("#pzfdef",box);if(d)d.onclick=()=>act(d,async()=>{const j=await api("POST","/api/vs/pidzay/head",{head:read()});PZ.head=j.head;PZ.headLocal=null;pzSave();closeModal();vPidZay()},"Шапка по умолчанию сохранена")})}

/* ----- 📓 Дневник работы: пишет админ / руководитель, видят сотрудники в программе (по ссылкам — нет, 1.9.122) ----- */
const WL={days:14};
const wlCan=()=>!!S.user&&!S.user.scope&&["admin","manager"].includes(S.user.role);
async function vWlog(){
  const since=new Date(Date.now()-WL.days*864e5).toISOString().replace("T"," ").slice(0,19);
  let L=[];try{const j=await api("GET",`/api/collections/work_log/records?perPage=300&skipTotal=1&sort=-created&filter=${encodeURIComponent(`created>="${since}"`)}&expand=by`);L=j.items||[]}catch(e){toast(e.message,"err")}
  const ft=L.some(x=>(x.photos||[]).length)?await fileToken().catch(()=>""):"";
  const by={};L.forEach(x=>{const d=dt(x.created).slice(0,10);(by[d]=by[d]||[]).push(x)});
  const ph=x=>(x.photos||[]).map(f=>{const u=`/api/files/work_log/${x.id}/${encodeURIComponent(f)}?token=${ft}`;return `<a href="${u}" target="_blank" rel="noopener" class="wlph"><img src="${u}&thumb=200x200" alt="фото" loading="lazy" style="width:84px;height:84px;object-fit:cover;border-radius:8px;margin:4px 4px 0 0"></a>`}).join("");
  $("#main").innerHTML=`<h1>📓 Дневник работы</h1>
   ${wlCan()?`<div class="card"><label class="f" for="wlt">Что сейчас делаю</label><textarea id="wlt" rows="3" placeholder="Принимаю УПД Куб Капитал, 2 машины"></textarea>
    <div class="row" style="gap:8px;margin-top:6px;align-items:center"><label class="btn">📷 Фото<input type="file" id="wlf" accept="image/*" multiple hidden></label><span class="muted grow" id="wlfn"></span><button class="btn p" id="wls">Записать</button></div>
    <div class="muted" style="margin-top:6px">Видят только сотрудники в программе (не по ссылкам).</div></div>`
    :`<div class="muted" style="margin-bottom:8px">Что сейчас делает склад. Только чтение — фото открываются по нажатию.</div>`}
   <div id="wll">${Object.keys(by).map(d=>`<h2 style="margin-top:14px">${esc(d)}</h2>${by[d].map(x=>`<div class="card" style="padding:10px;margin-top:6px"><div class="row" style="gap:8px"><b>${esc(dt(x.created).slice(12,17))}</b><span class="grow" style="white-space:pre-wrap">${esc(x.text||"")}</span>${wlCan()?`<button class="btn sm" data-wld="${x.id}" aria-label="Удалить запись">🗑</button>`:""}</div>${ph(x)?`<div>${ph(x)}</div>`:""}</div>`).join("")}`).join("")||`<div class="card empty">За ${WL.days} дней записей нет.</div>`}</div>
   ${L.length>=300||WL.days<365?`<div class="row" style="margin-top:10px"><button class="btn grow" id="wlm">Показать раньше</button></div>`:""}`;
  {const m=$("#wlm");if(m)m.onclick=()=>{WL.days=Math.min(365,WL.days*2);vWlog()}}
  if(!wlCan())return;
  const f=$("#wlf");f.onchange=()=>{$("#wlfn").textContent=f.files.length?"Фото: "+f.files.length:""};
  $("#wls").onclick=e=>act(e.target,async()=>{const t=$("#wlt").value.trim();if(!t&&!f.files.length)throw new Error("Напишите текст или добавьте фото");
    const fd=new FormData();fd.append("text",t);fd.append("by",S.user.id);for(const x of [...f.files].slice(0,10))fd.append("photos",await shrink(x));
    await api("POST","/api/collections/work_log/records",fd,true);vWlog()},"Записано");
  document.querySelectorAll("[data-wld]").forEach(b=>b.onclick=()=>{if(!confirm("Удалить запись из дневника?"))return;act(b,async()=>{await api("DELETE","/api/collections/work_log/records/"+b.dataset.wld);vWlog()},"Удалено")})}

/* ----- 🔄 Обновить программу (только админ): программа кладёт запрос, сервер сам делает git pull + install.sh ----- */
async function updModal(){
  const draw=st=>`<h3>🔄 Обновление программы</h3>
   <div class="kv"><b>Сейчас</b><span>${esc(st.version||"неизвестно")}</span><b>Последнее обновление</b><span>${st.done&&st.done.at?esc(dt(st.done.at))+" — "+(st.done.ok?'<span class="pill g">успешно</span>':'<span class="pill r">ошибка</span>')+(st.done.commit?" · "+esc(st.done.commit):""):"ещё не было"}</span></div>
   ${st.ready?"":`<div class="banner yellow" style="margin-top:8px;font-size:14px">Кнопка заработает после следующего обновления через Termius (один раз): там ставится служба, которая выполняет обновление на сервере.</div>`}
   ${st.running?`<div class="banner" style="margin-top:8px">⏳ Обновление идёт… программа перезапустится (~30 с), окно обновится само.</div>`:""}
   ${st.log?`<details style="margin-top:8px"${st.running?" open":""}><summary>Журнал</summary><pre style="white-space:pre-wrap;font-size:12px;max-height:260px;overflow:auto">${esc(st.log)}</pre></details>`:""}
   <div class="row" style="margin-top:12px;gap:6px"><button class="btn p grow" id="upgo" ${st.running?"disabled":""}>🔄 Обновить программу</button><button class="btn" data-close>Закрыть</button></div>
   <div class="muted" style="margin-top:6px">Делает то же, что команда в Termius: git pull + bash install.sh. Данные сохраняются.</div>`;
  let st;try{st=await api("GET","/api/vs/admin/update")}catch(e){toast(e.message,"err");return}
  let tm=0;const poll=(box,startAt)=>{clearTimeout(tm);tm=setTimeout(async()=>{if(!document.body.contains(box))return;let s=null;try{s=await api("GET","/api/vs/admin/update")}catch(_){}
      if(s){box.querySelector(".box").innerHTML=draw(s);bind(box);if(!s.running&&s.done&&s.done.at&&s.done.at>=startAt){toast(s.done.ok?"Программа обновлена: "+(s.version||""):"Обновление не прошло — см. журнал",s.done.ok?"ok":"err");return}}
      poll(box,startAt)},3000)};
  const bind=box=>{const g=$("#upgo",box);if(g)g.onclick=()=>{if(!confirm("Обновить программу сейчас? Она перезапустится примерно на 30 секунд. Данные сохраняются."))return;
      act(g,async()=>{const startAt=new Date(Date.now()-60000).toISOString().slice(0,19).replace("T"," ");const s=await api("POST","/api/vs/admin/update");box.querySelector(".box").innerHTML=draw(s);bind(box);poll(box,startAt)})}};
  modal(draw(st),bind);if(st.running)poll($("#modal"),"")}
