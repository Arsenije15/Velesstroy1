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
// 1.9.123: по ПИД в оперативке бывает несколько строк (план без поставщика + поставки). Наименования / ед. / код — первые непустые из всех строк;
// поставки (поставщик / УПД) — отдельно, по умолчанию «все поставки» в одной ячейке, как на бумажной заявке (можно выбрать одну).
async function pzFind(pid){pid=String(pid||"").replace(/\s+/g,"");if(!pid)return null;if(PZ.cand[pid])return PZ.cand[pid];
  const f=encodeURIComponent(`pid="${pid.replace(/"/g,"")}"`);
  const j=await api("GET",`/api/collections/oper_rows/records?perPage=200&skipTotal=1&sort=line_no&filter=${f}`);const all=j.items||[];
  if(!all.length){PZ.cand[pid]={n:0,M:null,D:[]};return PZ.cand[pid]}
  const M={};["name_proj","name_1c","name_supp","unit_c","unit","code","subobject","stage"].forEach(k=>{const x=all.find(o=>String(o[k]||"").trim()&&!(k.startsWith("unit")&&/^[\d.,\s]+$/.test(String(o[k])))&&!(k==="name_1c"&&/выберите|^дата|^\d{4}-\d\d-\d\d/i.test(String(o[k]))));M[k]=x?x[k]:""});   // 1.9.123: «шт - ВЫБЕРИТЕ КОРРЕКТНУЮ ЦН» — не наименование
  const seen=new Set(),D=[];all.filter(o=>String(o.torg||"").trim()||String(o.supplier||"").trim()).sort((a,b)=>(String(b.torg||"").trim()?1:0)-(String(a.torg||"").trim()?1:0))
    .forEach(o=>{const k=[o.supplier,o.torg,o.torg_date].join("|");if(seen.has(k))return;seen.add(k);D.push(o)});
  PZ.cand[pid]={n:all.length,M,D};return PZ.cand[pid]}
const pzUniq=a=>[...new Set(a.map(x=>String(x||"").trim()).filter(Boolean))];
function pzSup(D,sel){const ch=sel>=0&&D[sel]?[D[sel]]:D;return {supplier:pzUniq(ch.map(x=>x.supplier)).join("\n"),doc:pzUniq(ch.flatMap(x=>pzDoc(x).split("\n"))).join("\n")}}
// 1.9.122: ед. изм. — как в остальной программе: unit_c, потом unit (не «0»); несколько УПД в одной ячейке — каждый с новой строки
const pzUnit=c=>[c&&c.unit_c,c&&c.unit].map(x=>String(x||"").trim()).find(x=>x&&!/^[\d.,\s]+$/.test(x))||"";
const pzDoc=c=>{let t=String(c.torg||"").trim().replace(/[ \t]*[;,][ \t]*/g," ");const d=c.torg_date?pzDmy(c.torg_date):"";
  if(d&&t&&t.indexOf(d)<0)t=t.split(/\n+/).map(x=>x.trim()).filter(Boolean).map(x=>/\d{1,2}\.\d{1,2}\.\d{2,4}/.test(x)?x:x+" "+d).join("\n");   // 1.9.123: «2749↵2751» + одна дата — дата к каждому
  return t.replace(/(\d{1,2}\.\d{1,2}\.\d{2,4})[ \t]+(?=\S)/g,"$1\n").replace(/[ \t]+/g," ").trim()};
// 1.9.123: «Не проектные» — материал ищется по названию в «Отчёте по заявкам на закупку», лист «НЕ ПРОЕКТ» (загружен в «Оперативку», без ПИД)
const PZN={cand:{},loaded:null};
const pzNP=()=>PZ.kind==="непроектные";
async function pzNpLoaded(){if(PZN.loaded!==null)return PZN.loaded;try{const j=await api("GET",`/api/collections/oper_rows/records?perPage=1&skipTotal=1&filter=${encodeURIComponent('sheet~"НЕ ПРОЕКТ"')}`);PZN.loaded=!!(j.items||[]).length}catch(_){PZN.loaded=true}return PZN.loaded}
async function pzNpFind(q){q=String(q||"").trim();const W=q.toLowerCase().replace(/ё/g,"е").split(/\s+/).map(w=>w.replace(/["\\]/g,"")).filter(w=>w.length>1||/\d/.test(w));if(!W.length)return [];
  const k=W.join(" ");if(PZN.cand[k])return PZN.cand[k];
  const f=['pid=""','sheet~"НЕ ПРОЕКТ"'].concat(W.map(w=>`search_lc~"${w}"`)).join("&&");
  const j=await api("GET",`/api/collections/oper_rows/records?perPage=40&skipTotal=1&sort=-torg_date,line_no&filter=${encodeURIComponent(f)}`);
  const seen=new Set(),out=[];(j.items||[]).forEach(o=>{const kk=[o.order_no,o.name_proj,o.name_supp,o.supplier,o.torg,o.unit].join("|");if(seen.has(kk))return;seen.add(kk);
    out.push({id:o.id,order_no:o.order_no||"",name_proj:o.name_proj||"",name_1c:o.name_1c||"",name_supp:o.name_supp||"",unit:o.unit||"",unit_c:o.unit_c||"",code:o.code||"",subobject:o.subobject||"",supplier:o.supplier||"",torg:o.torg||"",torg_date:o.torg_date||"",stage:o.stage||""})});
  PZN.cand[k]=out;return out}
function pzItem(r){if(pzNP()&&r.np){const c=r.np,u=pzUnit(c);return {rd:c.order_no||"",project_name:c.name_proj||c.name_supp||"",name1c:c.name_1c||c.name_supp||"",objcode:c.code||c.subobject||"",unit:u,fact_unit:u,qty_ordered:r.qty,supplier:c.supplier||"",supply_doc:pzDoc(c)}}const F=PZ.cand[String(r.pid||"").replace(/\s+/g,"")],c=F&&F.M;
  if(!c)return {rd:r.pid,project_name:r.mname||"",name1c:"",objcode:r.obj||"",unit:r.unit||"",fact_unit:r.unit||"",qty_ordered:r.qty,supplier:"",supply_doc:""};
  const u=pzUnit(c);
  const sp=pzSup(F.D,r.sel==null?-1:r.sel);
  return {rd:r.pid,project_name:c.name_proj||c.name_1c||c.name_supp||"",name1c:c.name_1c||c.name_supp||"",objcode:c.code||c.subobject||"",unit:u,fact_unit:u,qty_ordered:r.qty,
    supplier:sp.supplier,supply_doc:sp.doc}}
async function vPidZay(){
  if(!S.user)return;
  if(!PZ.rows){const o=pzLoad();PZ.rows=Array.isArray(o.rows)&&o.rows.length?o.rows:[{pid:"",qty:"",sel:-1}];PZ.date=o.date||pzToday();PZ.kind=o.kind||"проектные";PZ.headLocal=o.headLocal||null}
  if(!PZ.head){try{const j=await api("GET","/api/vs/pidzay/head");PZ.head=j.head;PZ.def=j.def}catch(e){PZ.head={};toast(e.message,"err")}}
  if(pzNP()){await pzNpLoaded();await Promise.all(PZ.rows.filter(r=>r.nq&&!r.np).map(r=>pzNpFind(r.nq).catch(()=>[])))}
  else await Promise.all(PZ.rows.filter(r=>r.pid).map(r=>pzFind(r.pid).catch(()=>null)));
  const H=pzHead();
  const npRow=(r,i)=>{const C=r.np?[]:(PZN.cand[String(r.nq||"").toLowerCase().replace(/ё/g,"е").split(/\s+/).map(w=>w.replace(/["\\]/g,"")).filter(w=>w.length>1||/\d/.test(w)).join(" ")]||[]),c=r.np;
    const info=c?`<div style="margin-top:6px;line-height:1.5"><span class="pill g">выбрано из «НЕ ПРОЕКТ»</span> <button class="btn sm" data-pznx="${i}">✎ Другой</button>
        <div><span class="muted">Наименование по заявке:</span> ${esc(c.name_proj||"")}</div><div><span class="muted">Наименование поставщика:</span> ${esc(c.name_supp||c.name_1c||"")}</div>
        <div><span class="muted">Ед. изм.:</span> ${esc(pzUnit(c))} · <span class="muted">Заявка на закупку №</span> ${esc(c.order_no||"—")}</div>
        <div><span class="muted">Поставщик / ТН:</span> ${esc(c.supplier||"—")} · ${c.torg?esc(pzDoc(c)).replace(/\n/g,"; "):"<span class='pill y'>нет ТН</span>"}</div></div>`
      :!String(r.nq||"").trim()?`<div class="muted">Введите название (слова в любом порядке) — найдётся в «Отчёте по заявкам на закупку», лист «НЕ ПРОЕКТ».</div>`
      :!C.length?`<div class="banner yellow" style="margin-top:6px;font-size:14px">По «${esc(r.nq)}» в «НЕ ПРОЕКТ» ничего не найдено — уберите лишние слова или впишите вручную.</div>
        <div class="g2x" style="margin-top:6px"><div><label class="f">Наименование МТР</label><input data-pzm="${i}" value="${esc(r.mname||"")}"></div><div><label class="f">Ед. изм.</label><input data-pzu="${i}" value="${esc(r.unit||"")}"></div></div>`
      :`<div style="margin-top:6px"><b>Найдено: ${C.length}${C.length>=40?"+":""}</b> — выберите:</div>${C.map((x,k)=>`<label class="row" style="gap:6px;align-items:flex-start;margin-top:6px;border-top:1px solid var(--line);padding-top:6px"><input type="radio" name="pzc${i}" data-pzc="${i}" value="${k}" style="margin-top:4px">
         <span>${esc(x.name_proj||x.name_supp)}${x.name_supp&&x.name_supp!==x.name_proj?` <span class="muted">· ${esc(x.name_supp)}</span>`:""}<br><span class="muted" style="font-size:13px">${esc(pzUnit(x)||"—")} · ${esc(x.supplier||"—")} · ${x.torg?"ТН "+esc(pzDoc(x)).replace(/\n/g,"; "):"нет ТН"} · заявка № ${esc(x.order_no||"—")}${x.stage?" · "+esc(x.stage):""}</span></span></label>`).join("")}`;
    return `<div class="card" style="padding:10px;margin-top:8px"><div class="row" style="gap:8px;align-items:flex-end">
      <div class="grow"><label class="f">Материал (название)</label><input data-pzn="${i}" value="${esc(r.nq||"")}" placeholder="провод СИП 4х120" enterkeyhint="search"></div>
      <div style="width:100px"><label class="f">Количество</label><input data-pzq="${i}" value="${esc(r.qty||"")}" inputmode="decimal"></div>
      ${PZ.rows.length>1?`<button class="btn sm" data-pzx="${i}" aria-label="Убрать строку">✕</button>`:""}</div>${info}</div>`};
  const rowHtml=(r,i)=>{if(pzNP())return npRow(r,i);const pid=String(r.pid||"").replace(/\s+/g,""),F=PZ.cand[pid]||{n:0,M:null,D:[]},c=F.M,D=F.D,sel=r.sel==null?-1:r.sel,C=F.n?[1]:[];
    const info=!pid?`<div class="muted">Введите ПИД — название, ед. изм., поставщик и УПД подставятся из оперативки.</div>`
      :!C.length?`<div class="banner yellow" style="margin-top:6px;font-size:14px">ПИД ${esc(pid)} не найден в оперативке — можно вписать вручную.</div>
        <div class="g2x" style="margin-top:6px"><div><label class="f">Наименование МТР</label><input data-pzm="${i}" value="${esc(r.mname||"")}"></div><div><label class="f">Ед. изм.</label><input data-pzu="${i}" value="${esc(r.unit||"")}"></div></div>`
      :`<div style="margin-top:6px;line-height:1.5"><span class="pill g">найдено в оперативке</span>
        <div><span class="muted">Проектное наименование:</span> ${esc(c.name_proj||c.name_1c||c.name_supp||"")}</div>
        <div><span class="muted">В 1С (складское):</span> ${esc(c.name_1c||c.name_supp||"")}</div>
        <div><span class="muted">Ед. изм.:</span> ${esc(pzUnit(c))} · <span class="muted">Объект / код подобъекта:</span> ${esc(c.code||c.subobject||"—")}${c.stage?` · <span class="muted">Стадия:</span> ${esc(c.stage)}`:""}</div></div>
        ${!D.length?`<div class="banner yellow" style="margin-top:6px;font-size:14px">В оперативке у этого ПИД нет поставщика и УПД${c.stage?` (стадия: «${esc(c.stage)}»)`:""} — в заявке эти колонки будут пустые.</div>`
          :D.length>1?`<div style="margin-top:6px"><b>Поставок по этому ПИД: ${D.length}</b> — в заявку:</div><label class="row" style="gap:6px;align-items:center;margin-top:4px"><input type="radio" name="pzs${i}" data-pzs="${i}" value="-1" ${sel<0?"checked":""}> <b>все поставки</b> (как на бумажной заявке — все УПД в одной ячейке)</label>${D.map((x,k)=>`<label class="row" style="gap:6px;align-items:center;margin-top:4px"><input type="radio" name="pzs${i}" data-pzs="${i}" value="${k}" ${k===sel?"checked":""}> ${esc(x.supplier||"—")} · ${x.torg?"№ "+esc(pzDoc(x)).replace(/\n/g,"; "):"<span class='pill y'>нет УПД</span>"}</label>`).join("")}`
          :`<div><span class="muted">Поставщик / УПД:</span> ${esc(D[0].supplier||"—")} · ${D[0].torg?"№ "+esc(pzDoc(D[0])).replace(/\n/g,"; "):"<span class='pill y'>нет УПД</span>"}</div>`}`;
    return `<div class="card" style="padding:10px;margin-top:8px"><div class="row" style="gap:8px;align-items:flex-end">
      <div style="width:130px"><label class="f">ПИД</label><input data-pzp="${i}" value="${esc(r.pid||"")}" inputmode="numeric" placeholder="109635" enterkeyhint="next"></div>
      <div style="width:100px"><label class="f">Количество</label><input data-pzq="${i}" value="${esc(r.qty||"")}" inputmode="decimal"></div>
      <div class="grow"></div>${PZ.rows.length>1?`<button class="btn sm" data-pzx="${i}" aria-label="Убрать строку">✕</button>`:""}</div>${info}</div>`};
  $("#main").innerHTML=`<h1>📝 Заявка по ПИД</h1><div class="muted" style="margin:-6px 0 8px">Проектные — по ПИД из оперативки; не проектные — по названию из «Отчёта по заявкам на закупку» (лист «НЕ ПРОЕКТ»).</div>
   <div class="card"><div class="muted" style="line-height:1.5">${esc(H.from_wh||"")} → ${esc(H.to_org||"")}<br>${esc(H.recipient||"")}<br>Договор ${esc(H.contract_no||"")} · дов. ${esc(H.poa_no||"")}${H.poa_date?" от "+esc(H.poa_date):""}</div>
    <div class="row" style="gap:6px;margin-top:6px"><button class="btn sm" id="pzh">✎ Изменить шапку</button>${PZ.headLocal?`<button class="btn sm" id="pzhr">↺ Шапка по умолчанию</button>`:""}</div>
    <div class="g2x" style="margin-top:8px"><div><label class="f" for="pzd">Дата</label><input type="date" id="pzd" value="${esc(PZ.date)}"></div>
     <div><label class="f" for="pzk">Вид ТМЦ</label><select id="pzk"><option value="непроектные" ${PZ.kind==="непроектные"?"selected":""}>Не проектные</option><option value="проектные" ${PZ.kind==="проектные"?"selected":""}>Проектные</option></select></div></div></div>
   ${pzNP()&&PZN.loaded===false?`<div class="banner yellow" style="margin-top:8px;font-size:14px">«Отчёт по заявкам на закупку» (лист «НЕ ПРОЕКТ») не загружен — загрузите его в «Оперативку», тогда материал найдётся по названию.</div>`:""}
   <div id="pzrows">${PZ.rows.map(rowHtml).join("")}</div>
   <div class="row" style="gap:8px;margin-top:10px"><button class="btn grow" id="pzadd">＋ Строка</button><button class="btn p grow" id="pzpdf">🖨 Сохранить PDF</button></div>
   <div class="muted" style="margin-top:6px">PDF — в форме бумажной заявки (Приложение №1 к приказу №П-897), без номера; строки подписей внизу — пустые. В окне печати выберите «Сохранить как PDF».</div>
   <div class="row" style="margin-top:8px"><button class="btn sm" id="pzclr">Очистить заявку</button></div>`;
  const keep=()=>{pzSave()};
  $("#pzd").onchange=e=>{PZ.date=e.target.value;keep()};$("#pzk").onchange=e=>{PZ.kind=e.target.value;keep();vPidZay()};
  document.querySelectorAll("[data-pzq]").forEach(x=>x.oninput=()=>{PZ.rows[+x.dataset.pzq].qty=x.value;keep()});
  document.querySelectorAll("[data-pzm]").forEach(x=>x.oninput=()=>{PZ.rows[+x.dataset.pzm].mname=x.value;keep()});
  document.querySelectorAll("[data-pzu]").forEach(x=>x.oninput=()=>{PZ.rows[+x.dataset.pzu].unit=x.value;keep()});
  document.querySelectorAll("[data-pzs]").forEach(x=>x.onchange=()=>{PZ.rows[+x.dataset.pzs].sel=+x.value;keep();vPidZay()});
  document.querySelectorAll("[data-pzn]").forEach(x=>{const go=()=>{const i=+x.dataset.pzn,v=x.value.trim();if(v===String(PZ.rows[i].nq||"")&&!PZ.rows[i].np)return;PZ.rows[i].nq=v;PZ.rows[i].np=null;keep();
      act(null,async()=>{await pzNpFind(v);await vPidZay()})};x.onchange=go;x.onkeydown=e=>{if(e.key==="Enter"){e.preventDefault();go()}}});
  document.querySelectorAll("[data-pzc]").forEach(x=>x.onchange=()=>{const i=+x.dataset.pzc,r=PZ.rows[i],k=String(r.nq||"").toLowerCase().replace(/ё/g,"е").split(/\s+/).map(w=>w.replace(/["\\]/g,"")).filter(w=>w.length>1||/\d/.test(w)).join(" ");
    r.np=(PZN.cand[k]||[])[+x.value]||null;keep();vPidZay().then(()=>{const q=document.querySelector(`[data-pzq="${i}"]`);if(q&&!q.value)q.focus()})});
  document.querySelectorAll("[data-pznx]").forEach(x=>x.onclick=()=>{PZ.rows[+x.dataset.pznx].np=null;keep();vPidZay()});
  document.querySelectorAll("[data-pzx]").forEach(x=>x.onclick=()=>{PZ.rows.splice(+x.dataset.pzx,1);keep();vPidZay()});
  document.querySelectorAll("[data-pzp]").forEach(x=>{const go=()=>{const i=+x.dataset.pzp,v=x.value.trim();if(v===PZ.rows[i].pid)return;PZ.rows[i].pid=v;PZ.rows[i].sel=-1;keep();
      act(null,async()=>{await pzFind(v);await vPidZay();const q=document.querySelector(`[data-pzq="${i}"]`);if(q&&!q.value)q.focus()})};
    x.onchange=go;x.onkeydown=e=>{if(e.key==="Enter"){e.preventDefault();go()}}});
  $("#pzadd").onclick=()=>{PZ.rows.push({pid:"",qty:"",sel:-1});keep();vPidZay().then(()=>{const l=document.querySelectorAll("[data-pzp],[data-pzn]");if(l.length)l[l.length-1].focus()})};
  $("#pzclr").onclick=()=>{if(!confirm("Очистить строки заявки?"))return;PZ.rows=[{pid:"",qty:"",sel:-1}];keep();vPidZay()};
  {const r=$("#pzhr");if(r)r.onclick=()=>{PZ.headLocal=null;keep();vPidZay()}}
  $("#pzh").onclick=()=>pzHeadModal();
  $("#pzpdf").onclick=()=>{const R=PZ.rows.filter(r=>pzNP()?(r.np||r.mname):(String(r.pid||"").trim()||r.mname));
    if(!R.length){toast(pzNP()?"Найдите и выберите хотя бы один материал":"Добавьте хотя бы одну строку с ПИД","err");return}
    if(pzNP()){const nos=PZ.rows.filter(r=>String(r.nq||"").trim()&&!r.np&&!r.mname).length;if(nos&&!confirm(`В ${nos} строк(ах) материал не выбран из списка — они не попадут в PDF. Продолжить?`))return}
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
   ${can.write()&&!S.user.scope?`<div class="card" id="wlchkc"><div class="row" style="gap:8px;align-items:center;flex-wrap:wrap"><b>🔍 Сверка дня</b><span class="muted grow">дневник ↔ программа: что отправлено, но не заведено</span><input type="date" id="wlcd" value="${tday()}" style="width:auto"><button class="btn p" id="wlcb">Сверить</button></div><div id="wlchk"></div></div>`:""}
   <div id="wll">${Object.keys(by).map(d=>`<h2 style="margin-top:14px">${esc(d)}</h2>${by[d].map(x=>`<div class="card" style="padding:10px;margin-top:6px"><div class="row" style="gap:8px"><b>${esc(dt(x.created).slice(12,17))}</b><span class="grow" style="white-space:pre-wrap">${esc(x.text||"")}</span>${wlCan()?`<button class="btn sm" data-wld="${x.id}" aria-label="Удалить запись">🗑</button>`:""}</div>${ph(x)?`<div>${ph(x)}</div>`:""}</div>`).join("")}`).join("")||`<div class="card empty">За ${WL.days} дней записей нет.</div>`}</div>
   ${L.length>=300||WL.days<365?`<div class="row" style="margin-top:10px"><button class="btn grow" id="wlm">Показать раньше</button></div>`:""}`;
  {const m=$("#wlm");if(m)m.onclick=()=>{WL.days=Math.min(365,WL.days*2);vWlog()}}
  {const b=$("#wlcb");if(b)b.onclick=e=>act(e.target,()=>wlCheck($("#wlcd").value));if(b&&/^#\/wlog\/check/.test(location.hash))wlCheck(tday())}
  if(!wlCan())return;
  const f=$("#wlf");f.onchange=()=>{$("#wlfn").textContent=f.files.length?"Фото: "+f.files.length:""};
  $("#wls").onclick=e=>act(e.target,async()=>{const t=$("#wlt").value.trim();if(!t&&!f.files.length)throw new Error("Напишите текст или добавьте фото");
    const fd=new FormData();fd.append("text",t);fd.append("by",S.user.id);for(const x of [...f.files].slice(0,10))fd.append("photos",await shrink(x));
    await api("POST","/api/collections/work_log/records",fd,true);vWlog()},"Записано");
  document.querySelectorAll("[data-wld]").forEach(b=>b.onclick=()=>{if(!confirm("Удалить запись из дневника?"))return;act(b,async()=>{await api("DELETE","/api/collections/work_log/records/"+b.dataset.wld);vWlog()},"Удалено")})}

/* ----- 1.9.129: 🔍 Сверка дня — дневник ↔ программа (сервер ищет номера заявок и УПД в записях за день) ----- */
const WLC_ST={ok:["✅","всё заведено"],no_issue:["❌","в дневнике «отправил», а выдачи в программе за этот день нет"],no_pass:["⚠","выдача есть, пропуска за этот день нет"],no_photo:["⚠","выдача и пропуск есть, нет фото того, что ушло"],plan_open:["🕓","было в плане — выдачи в этот день нет"],mention:["·","упомянута, выдачи в этот день нет"],unknown:["❓","такой заявки в программе нет"],no_upd:["❌","УПД в программе не заведён"]};
async function wlCheck(d){const box=$("#wlchk");if(!box)return;box.innerHTML=`<div class="muted">⏳ Сверяю…</div>`;
  const a=new Date(d+"T00:00:00"),b=new Date(a.getTime()+864e5),iso=x=>x.toISOString().replace("T"," ").slice(0,19);
  const j=await api("GET",`/api/vs/diary/check?from=${encodeURIComponent(iso(a))}&to=${encodeURIComponent(iso(b))}`);
  const said={sent:"отправил",plan:"план",recv:"принял",mention:"упомянута"};
  const ln=x=>x.lines&&x.lines.length?`<div class="muted" style="font-size:12px">«${esc(x.lines[0].slice(0,140))}»</div>`:"";
  const R=j.reqs.slice().sort((x,y)=>"no_issue unknown no_pass no_photo plan_open mention ok".indexOf(x.status)-"no_issue unknown no_pass no_photo plan_open mention ok".indexOf(y.status));
  const btn=x=>x.status==="no_issue"?`<a class="btn sm p" href="#/request/${x.id}">✍ Выдача</a>`
    :x.status==="no_pass"?`<a class="btn sm" href="#/request/${x.id}">🎫 Пропуск</a>`:x.status==="no_photo"?`<a class="btn sm" href="#/request/${x.id}">📷 Фото</a>`
    :x.status==="unknown"?`<a class="btn sm" href="#/foreign">＋ Завести</a>`:"";
  const row=(ic,t,x,b)=>`<div class="row" style="gap:8px;align-items:flex-start;padding:6px 0;border-top:1px solid var(--line,#e5e7eb)"><span style="font-size:18px">${ic}</span><div class="grow">${t}${ln(x)}</div>${b||""}</div>`;
  box.innerHTML=`<div class="muted" style="margin:6px 0">Записей в дневнике: <b>${j.entries}</b> · заявок: <b>${j.reqs.length}</b> · УПД: <b>${j.upds.length}</b>${j.bad?` · <b style="color:#b91c1c">не заведено: ${j.bad}</b>`:""}${j.plan_open?` · в плане, не отправлено: ${j.plan_open}`:""}</div>
   ${R.map(x=>{const st=WLC_ST[x.status]||["·",""];return row(st[0],`<b>№ ${esc(x.no)}</b>${x.recipient?` · ${esc(x.recipient)}`:""}${x.foreign?` <span class="pill">чужая</span>`:""} — ${esc(said[x.said]||"")}: ${esc(st[1])}${x.status==="no_pass"&&x.pass_old?` (есть от ${esc(x.pass_old)})`:""}`,x,btn(x))}).join("")}
   ${j.upds.map(x=>{const st=WLC_ST[x.status]||["✅",""];return row(x.status==="ok"?"✅":st[0],`<b>УПД ${esc(x.no)}</b> — ${x.status==="ok"?`заведён${x.supplier?" · "+esc(x.supplier):""}`:esc(st[1])}`,x,x.status==="ok"?(x.upd?`<a class="btn sm" href="#/upd/${x.upd}">Открыть</a>`:""):`<a class="btn sm p" href="#/updday">📥 Принять</a>`)}).join("")}
   ${j.extra.length?`<details style="margin-top:8px"><summary class="muted">В программе выдано за день, в дневнике не упомянуто: ${j.extra.length}</summary>${j.extra.map(x=>`<a href="#/request/${x.id}" style="display:block;padding:3px 0">№ ${esc(x.no)}${x.recipient?" · "+esc(x.recipient):""}</a>`).join("")}</details>`:""}
   ${!j.reqs.length&&!j.upds.length?`<div class="muted">В записях за день номеров заявок и УПД не нашлось. Пишите номер цифрами: «отправил 7455», «primio UPD 1812».</div>`:""}`;
  return j}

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
