/* VELESSTROY — часть программы «Калькулятор металлопроката» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
const ARM={6:.222,8:.395,10:.617,12:.888,14:1.21,16:1.58,18:2,20:2.47,22:2.98,25:3.85,28:4.83,32:6.31,36:7.99,40:9.87};
const DVT={10:9.46,12:11.5,14:13.7,16:15.9,18:18.4,20:21,22:24,24:27.3,27:31.5,30:36.5,33:42.2,36:48.6,40:57};
const SHV={"5П":4.84,"6,5П":5.9,"8П":7.05,"10П":8.59,"12П":10.4,"14П":12.3,"16П":14.2,"18П":16.3,"20П":18.4,"22П":21,"24П":24,"27П":27.7,"30П":31.8,"33П":36.5,"36П":41.9,"40П":48.3};
const RHO={st:["Сталь",7850],ss:["Нержавейка",7900],al:["Алюминий",2700],cu:["Медь",8900],br:["Латунь",8500]};
const CK={arm:["Арматура",[["d","Диаметр",Object.keys(ARM)]]],krug:["Круг",[["d","Диаметр, мм"]]],kv:["Квадрат",[["a","Сторона, мм"]]],
  list:["Лист",[["t","Толщина, мм"],["w","Ширина, мм"],["l","Длина, мм"]]],pol:["Полоса",[["b","Ширина, мм"],["t","Толщина, мм"]]],
  tr:["Труба круглая",[["D","Наружный Ø, мм"],["s","Стенка, мм"]]],prof:["Труба профильная",[["a","Сторона A, мм"],["b","Сторона B, мм"],["s","Стенка, мм"]]],
  ug:["Уголок",[["b","Полка 1, мм"],["c","Полка 2, мм"],["t","Толщина, мм"]]],dvt:["Двутавр (ГОСТ 8239)",[["n","Номер",Object.keys(DVT)]]],shv:["Швеллер П (ГОСТ 8240)",[["n","Номер",Object.keys(SHV)]]],own:["Своя масса 1 м",[["m","Масса 1 м, кг"]]]};
const CALC={k:"arm",v:{d:"12"},rho:"st",len:"11,7",pcs:"",tons:"",mode:"pcs",list:[]};
const f3=(v,d)=>(Math.round(v*Math.pow(10,d==null?3:d))/Math.pow(10,d==null?3:d)).toLocaleString("ru-RU",{maximumFractionDigits:d==null?3:d});
function calcKgM(){const k=CALC.k,v=CALC.v,r=RHO[CALC.rho][1]/1e6;   // кг на мм² × м → r·S(мм²) кг/м
  if(k==="arm")return ARM[v.d]||0;if(k==="dvt")return DVT[v.n]||0;if(k==="shv")return SHV[v.n]||0;if(k==="own")return pn(v.m);
  if(k==="krug")return Math.PI*pn(v.d)**2/4*r;if(k==="kv")return pn(v.a)**2*r;if(k==="pol")return pn(v.b)*pn(v.t)*r;
  if(k==="tr"){const D=pn(v.D),s=pn(v.s);return s>0&&D>2*s?Math.PI*(D-s)*s*r:0}
  if(k==="prof"){const a=pn(v.a),b=pn(v.b),s=pn(v.s);return s>0&&a>2*s&&b>2*s?(2*(a+b)*s-4*s*s)*r:0}
  if(k==="ug"){const b=pn(v.b),c=pn(v.c||v.b),t=pn(v.t);return t>0?(b+c-t)*t*r:0}
  if(k==="list"){const t=pn(v.t),w=pn(v.w),l=pn(v.l);return t*w*l/1e9*RHO[CALC.rho][1]}   // лист — масса одного листа
  return 0}
function calcName(){const k=CALC.k,v=CALC.v;return {arm:`Арматура Ø${v.d}`,krug:`Круг Ø${v.d||""}`,kv:`Квадрат ${v.a||""}`,list:`Лист ${v.t||""}×${v.w||""}×${v.l||""}`,pol:`Полоса ${v.b||""}×${v.t||""}`,tr:`Труба ${v.D||""}×${v.s||""}`,prof:`Труба проф. ${v.a||""}×${v.b||""}×${v.s||""}`,ug:`Уголок ${v.b||""}×${v.c||v.b||""}×${v.t||""}`,dvt:`Двутавр ${v.n||""}`,shv:`Швеллер ${v.n||""}`,own:`Профиль ${v.m||""} кг/м`}[k]+(["arm","dvt","shv","own"].includes(k)||CALC.rho==="st"?"":" · "+RHO[CALC.rho][0])}
function calcRes(){const m=calcKgM();const sheet=CALC.k==="list";const L=pn(CALC.len);
  if(!(m>0))return null;
  if(sheet){if(CALC.mode==="pcs"){const n=pn(CALC.pcs);return {kgm:m,unit:"кг/лист",pcs:n,kg:m*n,len:null}}const kg=pn(CALC.tons)*1000;return {kgm:m,unit:"кг/лист",kg,pcs:kg/m,len:null}}
  if(CALC.mode==="pcs"){const n=pn(CALC.pcs)||0,ln=L*(n||1);return {kgm:m,unit:"кг/м",pcs:n,len:n?L*n:L,kg:m*(n?L*n:L),bar:L?m*L:0}}
  if(CALC.mode==="m"){const ln=pn(CALC.pcs);return {kgm:m,unit:"кг/м",len:ln,kg:m*ln,pcs:L?ln/L:0,bar:L?m*L:0}}
  const kg=pn(CALC.tons)*1000;return {kgm:m,unit:"кг/м",kg,len:kg/m,pcs:L?kg/m/L:0,bar:L?m*L:0}}
function calcHtml(){const k=CALC.k,sheet=k==="list",R=calcRes();
  return `<div class="row" style="gap:6px;flex-wrap:wrap">${Object.keys(CK).map(x=>`<button class="btn sm ${k===x?"p":""}" data-ck="${x}">${CK[x][0]}</button>`).join("")}</div>
   <div class="row" style="gap:8px;flex-wrap:wrap;margin-top:10px;align-items:flex-end">${CK[k][1].map(([f,l,opt])=>`<div><label class="f">${l}</label>${opt?`<select data-cv="${f}">${opt.map(o=>`<option ${String(CALC.v[f])===o?"selected":""}>${o}</option>`).join("")}</select>`:`<input data-cv="${f}" inputmode="decimal" value="${esc(CALC.v[f]||"")}" style="width:110px">`}</div>`).join("")}
    ${["arm","dvt","shv","own"].includes(k)?"":`<div><label class="f">Материал</label><select id="crho">${Object.keys(RHO).map(x=>`<option value="${x}" ${CALC.rho===x?"selected":""}>${RHO[x][0]} (${RHO[x][1]})</option>`).join("")}</select></div>`}</div>
   <div class="row" style="gap:6px;flex-wrap:wrap;margin-top:10px">${(sheet?[["pcs","Листов → вес"],["t","Тонны → листов"]]:[["pcs","Штук × длина → вес"],["m","Метры → вес"],["t","Тонны → метры и штуки"]]).map(([m,l])=>`<button class="btn sm ${CALC.mode===m?"acc":""}" data-cm="${m}">${l}</button>`).join("")}</div>
   <div class="row" style="gap:8px;flex-wrap:wrap;margin-top:8px;align-items:flex-end">
    ${!sheet&&CALC.mode!=="m"?`<div><label class="f">Длина хлыста / шт, м</label><input id="clen" inputmode="decimal" value="${esc(CALC.len)}" style="width:110px"></div>`:""}
    ${!sheet&&CALC.mode==="t"?`<div><label class="f">Тонн</label><input id="cton" inputmode="decimal" value="${esc(CALC.tons)}" style="width:110px"></div>`:""}
    ${sheet&&CALC.mode==="t"?`<div><label class="f">Тонн</label><input id="cton" inputmode="decimal" value="${esc(CALC.tons)}" style="width:110px"></div>`:""}
    ${CALC.mode==="pcs"?`<div><label class="f">${sheet?"Листов":"Штук"}</label><input id="cpcs" inputmode="decimal" value="${esc(CALC.pcs)}" style="width:110px"></div>`:""}
    ${CALC.mode==="m"?`<div><label class="f">Метров</label><input id="cpcs" inputmode="decimal" value="${esc(CALC.pcs)}" style="width:110px"></div>`:""}</div>
   <div class="card" id="cres" style="margin-top:10px;background:#f0f9ff">${R?`<div class="muted">${esc(calcName())}</div>
     <div style="font-size:15px">Масса: <b>${f3(R.kgm)}</b> ${R.unit}${R.bar?` · один хлыст ${f3(CALC.len?pn(CALC.len):0,2)} м = <b>${f3(R.bar,2)}</b> кг`:""}${!sheet&&R.kgm?` · в тонне <b>${f3(1000/R.kgm,1)}</b> м`:""}</div>
     <div style="font-size:24px;margin-top:6px"><b>${f3(R.kg,1)}</b> кг = <b>${f3(R.kg/1000,3)}</b> т</div>
     ${R.len!=null?`<div style="font-size:18px">${f3(R.len,2)} м${R.pcs?` · ${f3(R.pcs,1)} шт${CALC.mode==="t"?` (≈ ${Math.ceil(R.pcs-1e-9)} шт)`:""}`:""}</div>`:`<div style="font-size:18px">${f3(R.pcs,1)} листов</div>`}
     <div class="row" style="gap:6px;margin-top:8px"><button class="btn sm p" id="cadd">＋ В список</button></div>`:'<div class="muted">Введите размеры.</div>'}</div>
   ${CALC.list.length?`<div class="card" style="margin-top:10px"><b>Список (${CALC.list.length})</b><div class="tw"><table><tr><th>Позиция</th><th>кг/м</th><th>Кол-во</th><th>Масса, кг</th><th></th></tr>${CALC.list.map((x,i)=>`<tr><td>${esc(x.name)}</td><td>${f3(x.kgm)}</td><td>${esc(x.qty)}</td><td><b>${f3(x.kg,1)}</b></td><td><button class="btn sm" data-cdel="${i}" aria-label="Убрать">✕</button></td></tr>`).join("")}
     <tr><td colspan="3"><b>Итого</b></td><td><b>${f3(CALC.list.reduce((a,x)=>a+x.kg,0),1)} кг = ${f3(CALC.list.reduce((a,x)=>a+x.kg,0)/1000,3)} т</b></td><td></td></tr></table></div>
     <div class="row" style="gap:6px;margin-top:8px"><button class="btn sm" id="cxl">⬇ Excel</button><button class="btn sm" id="cclr">Очистить</button></div></div>`:""}
   <div class="muted" style="margin-top:8px">Арматура — ГОСТ 34028, двутавр — ГОСТ 8239, швеллер — ГОСТ 8240 (П). Трубы, уголок, лист, круг — по размерам (без скруглений), расхождение с ГОСТ обычно до 2–3 %.</div>`}
function calcBind(root){const R=()=>{const b=$("#calcbox");if(b){b.innerHTML=calcHtml();calcBind(b)}};
  root.querySelectorAll("[data-ck]").forEach(b=>b.onclick=()=>{CALC.k=b.dataset.ck;CALC.v={};const o=CK[CALC.k][1];o.forEach(([f,,opt])=>{if(opt)CALC.v[f]=opt[CALC.k==="arm"?3:4]||opt[0]});if(CALC.k==="list"&&CALC.mode==="m")CALC.mode="pcs";R()});
  root.querySelectorAll("[data-cm]").forEach(b=>b.onclick=()=>{CALC.mode=b.dataset.cm;CALC.pcs="";R()});
  const upd=()=>{const b=$("#cres");const keep=document.activeElement&&document.activeElement.id||document.activeElement&&document.activeElement.dataset.cv;R();
    const el=keep?(document.getElementById(keep)||document.querySelector(`[data-cv="${keep}"]`)):null;if(el&&el.tagName==="INPUT"){el.focus();const n=el.value.length;try{el.setSelectionRange(n,n)}catch(_){}}};
  root.querySelectorAll("[data-cv]").forEach(i=>{i[i.tagName==="SELECT"?"onchange":"oninput"]=()=>{CALC.v[i.dataset.cv]=i.value;upd()}});
  const g=(id,k)=>{const e=root.querySelector(id);if(e)e.oninput=()=>{CALC[k]=e.value;upd()}};g("#clen","len");g("#cton","tons");g("#cpcs","pcs");
  const rh=root.querySelector("#crho");if(rh)rh.onchange=()=>{CALC.rho=rh.value;R()};
  const a=root.querySelector("#cadd");if(a)a.onclick=()=>{const r=calcRes();if(!r)return;const sheet=CALC.k==="list";
    CALC.list.push({name:calcName(),kgm:r.kgm,kg:r.kg,qty:sheet?f3(r.pcs,1)+" лист.":(CALC.mode==="pcs"&&pn(CALC.pcs)?pn(CALC.pcs)+" шт × "+CALC.len+" м":f3(r.len,2)+" м")});R()};
  root.querySelectorAll("[data-cdel]").forEach(b=>b.onclick=()=>{CALC.list.splice(+b.dataset.cdel,1);R()});
  const c=root.querySelector("#cclr");if(c)c.onclick=()=>{CALC.list=[];R()};
  const x=root.querySelector("#cxl");if(x)x.onclick=()=>{const T=XS.cC;const tot=CALC.list.reduce((a,x)=>a+x.kg,0);
    const r=[[{v:"Расчёт массы металлопроката",s:XS.title}],[{v:dt(new Date().toISOString()),s:T}],[],["№","Позиция","кг/м (кг/лист)","Количество","Масса, кг","Масса, т"].map(v=>({v,s:XS.head}))];
    CALC.list.forEach((x,i)=>r.push([{v:i+1,s:XS.cN},{v:x.name,s:T},{v:Math.round(x.kgm*1000)/1000,s:XS.cN},{v:x.qty,s:T},{v:Math.round(x.kg*10)/10,s:XS.cN},{v:Math.round(x.kg)/1000,s:XS.cN}]));
    r.push([{v:"",s:XS.sY},{v:"ИТОГО",s:XS.sY},{v:"",s:XS.sY},{v:"",s:XS.sY},{v:Math.round(tot*10)/10,s:XS.sY},{v:Math.round(tot)/1000,s:XS.sY}]);
    saveBlob(xlsxBlob([{name:"Металлопрокат",cols:[5,40,14,22,12,10],rows:r,merges:["A1:F1"],freeze:4}]),"Raschet_metalloprokata.xlsx")}}
