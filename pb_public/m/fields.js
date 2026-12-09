/* VELESSTROY — часть программы «Поля форм» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
const XFF={form:"request"};
async function vFields(){const j=await xfLoad(true);if(S.route!=="fields")return;const f=XFF.form,D=j.defs[f]||[];
  const B=XB[f].map(b=>{const d=D.find(x=>x.builtin&&x.key===b[0]);return {b,d}});const C=D.filter(d=>!d.builtin);
  $("#main").innerHTML=`<div class="row noprint"><a class="btn sm" href="#/users">← Пользователи</a></div><h1>Поля форм</h1>
   <div class="muted" style="margin-bottom:8px">Добавляйте свои поля, переименовывайте и скрывайте встроенные. Изменения видны всем сразу. Скрытое или удалённое поле не стирает уже введённые данные.</div>
   <div class="tabs" style="flex-wrap:wrap;margin-bottom:10px">${["request","request_item","act_row","upd","subtopic","board"].filter(k=>j.forms[k]).map(k=>`<button class="${k===f?"on":""}" data-xff2="${k}">${esc(j.forms[k])}</button>`).join("")}</div>
   <h2>Свои поля (${C.length})</h2><div class="card">${C.length?`<div class="tw"><table><tr><th>Название</th><th>Тип</th><th>Обяз.</th><th>Видно</th><th></th></tr>${C.map((d,i)=>`<tr${d.hidden?' class="muted"':""}><td><b>${esc(d.label)}</b>${d.type==="select"?`<div class="muted">${esc((d.options||[]).join(" · "))}</div>`:""}${d.hint?`<div class="muted">${esc(d.hint)}</div>`:""}</td><td>${esc(j.types[d.type]||d.type)}</td><td>${d.required?"✔":""}</td><td>${d.hidden?"скрыто":"✔"}</td>
     <td style="white-space:nowrap"><button class="btn sm" data-up="${d.id}" ${i?"":"disabled"} aria-label="Выше">▲</button><button class="btn sm" data-dn="${d.id}" ${i<C.length-1?"":"disabled"} aria-label="Ниже">▼</button><button class="btn sm" data-xe="${d.id}">✏</button><button class="btn sm" data-xh="${d.id}">${d.hidden?"Показать":"Скрыть"}</button><button class="btn sm" data-xdel="${d.id}">🗑</button></td></tr>`).join("")}</table></div>`:'<div class="empty">Своих полей нет</div>'}
    <div class="row" style="margin-top:8px"><button class="btn p" id="xfadd">＋ Добавить поле</button></div></div>
   <h2>Встроенные поля</h2><div class="card tw"><table><tr><th>Поле</th><th>Название в форме</th><th>Обяз.</th><th>Видно</th><th></th></tr>${B.map(({b,d})=>`<tr><td class="muted">${esc(b[1])}${b[3]?' <span class="pill gr">нужно программе</span>':""}</td><td><b>${esc(d&&d.label||b[1])}</b></td><td>${b[3]||d&&d.required?"✔":""}</td><td>${d&&d.hidden?"скрыто":"✔"}</td>
     <td style="white-space:nowrap"><button class="btn sm" data-be="${b[0]}">✏ Изменить</button>${d?`<button class="btn sm" data-br="${d.id}">↺ Как было</button>`:""}</td></tr>`).join("")}</table></div>`;
  document.querySelectorAll("[data-xff2]").forEach(b=>b.onclick=()=>{XFF.form=b.dataset.xff2;vFields()});
  const again=async()=>{await xfLoad(true);vFields()};
  $("#xfadd").onclick=()=>xfEdit(f,null,again);
  document.querySelectorAll("[data-xe]").forEach(b=>b.onclick=()=>xfEdit(f,C.find(d=>d.id===b.dataset.xe),again));
  document.querySelectorAll("[data-xh]").forEach(b=>b.onclick=()=>{const d=C.find(x=>x.id===b.dataset.xh);act(b,async()=>{await api("POST","/api/vs/fields/save",Object.assign({},d,{hidden:!d.hidden}));await again()})});
  document.querySelectorAll("[data-xdel]").forEach(b=>b.onclick=()=>{const d=C.find(x=>x.id===b.dataset.xdel);if(!confirm("Удалить поле «"+d.label+"»? Оно исчезнет из форм. Уже введённые значения останутся в записях, но видны не будут."))return;act(b,async()=>{await api("POST","/api/vs/fields/delete",{id:d.id});await again()},"Поле удалено")});
  const mv=(id,dir)=>{const ids=C.map(d=>d.id);const i=ids.indexOf(id);const j2=i+dir;if(j2<0||j2>=ids.length)return;[ids[i],ids[j2]]=[ids[j2],ids[i]];act(null,async()=>{await api("POST","/api/vs/fields/order",{ids:B.filter(x=>x.d).map(x=>x.d.id).concat(ids)});await again()})};
  document.querySelectorAll("[data-up]").forEach(b=>b.onclick=()=>mv(b.dataset.up,-1));document.querySelectorAll("[data-dn]").forEach(b=>b.onclick=()=>mv(b.dataset.dn,1));
  document.querySelectorAll("[data-be]").forEach(b=>b.onclick=()=>{const x=B.find(y=>y.b[0]===b.dataset.be);xfEditB(f,x.b,x.d,again)});
  document.querySelectorAll("[data-br]").forEach(b=>b.onclick=()=>act(b,async()=>{await api("POST","/api/vs/fields/delete",{id:b.dataset.br});await again()},"Вернули как было"));
}
function xfEdit(f,d,done){const j=XF.j;const T=Object.keys(j.types).filter(t=>t!=="photo"||j.photo_ok[f]);
  modal(`<h3>${d?"Изменить поле":"Новое поле"} — ${esc(j.forms[f])}</h3>
   <label class="f">Название *</label><input id="xl" value="${esc(d?d.label:"")}" placeholder="например: Номер машины">
   <label class="f">Тип</label><select id="xt" ${d?"disabled":""}>${T.map(t=>`<option value="${t}" ${d&&d.type===t?"selected":""}>${esc(j.types[t])}</option>`).join("")}</select>${d?'<div class="muted">тип после создания не меняется</div>':""}
   <div id="xob"><label class="f">Варианты списка (каждый с новой строки)</label><textarea id="xo" rows="4">${esc(d?(d.options||[]).join("\n"):"")}</textarea></div>
   <label class="f">Подсказка (необязательно)</label><input id="xhn" value="${esc(d?d.hint:"")}">
   <label class="row" style="margin-top:10px;font-weight:600;gap:8px"><input type="checkbox" id="xr" ${d&&d.required?"checked":""} style="width:22px;height:22px"> Обязательное</label>
   <div class="row" style="margin-top:14px"><button class="btn p grow" id="mok">СОХРАНИТЬ</button><button class="btn" data-close>Отмена</button></div>`,box=>{
   const sw=()=>$("#xob",box).style.display=$("#xt",box).value==="select"?"":"none";sw();$("#xt",box).onchange=sw;
   $("#mok",box).onclick=e=>act(e.target,async()=>{await api("POST","/api/vs/fields/save",{id:d?d.id:"",form:f,label:$("#xl",box).value,type:$("#xt",box).value,options:$("#xo",box).value.split("\n"),hint:$("#xhn",box).value,required:$("#xr",box).checked,hidden:d?d.hidden:false});closeModal();await done()},"Сохранено")})}
function xfEditB(f,b,d,done){
  modal(`<h3>Встроенное поле «${esc(b[1])}»</h3><label class="f">Название в форме</label><input id="xl" value="${esc(d&&d.label||"")}" placeholder="${esc(b[1])}">
   ${b[3]?`<div class="muted" style="margin-top:8px">Это поле нужно программе — его можно переименовать, но не скрыть.</div>`:`<label class="row" style="margin-top:10px;font-weight:600;gap:8px"><input type="checkbox" id="xh" ${d&&d.hidden?"checked":""} style="width:22px;height:22px"> Скрыть из формы</label>
   <label class="row" style="margin-top:6px;font-weight:600;gap:8px"><input type="checkbox" id="xr" ${d&&d.required?"checked":""} style="width:22px;height:22px"> Обязательное</label>`}
   <div class="row" style="margin-top:14px"><button class="btn p grow" id="mok">СОХРАНИТЬ</button><button class="btn" data-close>Отмена</button></div>`,box=>{
   $("#mok",box).onclick=e=>act(e.target,async()=>{const h=$("#xh",box),r=$("#xr",box);await api("POST","/api/vs/fields/save",{form:f,builtin:true,key:b[0],core:!!b[3],label:$("#xl",box).value,hidden:h?h.checked:false,required:r?r.checked:false});closeModal();await done()},"Сохранено")})}
