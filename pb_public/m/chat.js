/* VELESSTROY — часть программы «💬 Чат склада» (1.9.110). Грузится из index.html, только когда раздел открывают.
   Своё сообщение или вставленная переписка (WhatsApp / Telegram) → разбор: выдачи «7401 1 20 ПЛ 8» → 📥 журнал «Чужие», задачи → 📌 дневник, файлы → в нужную папку. */
const CHT={q:"",who:"",days:30,kind:"",pv:0,busy:0,again:0,files:[],rows:[]};
const chOk=()=>!!S.user&&!S.user.scope&&role()!=="coord";
const CH_K={issue:"📥",task:"📌",pass:"🎫",media:"📎",ref:"🔗",msg:"💬"};
const chIs=o=>o.st==="ok"?(o.warn&&o.warn.some(w=>/больше/.test(w))?"🟡":"🟢"):o.st==="wait"?"🔴":o.st==="dup"?"⚪":o.st==="own"?"🔵":o.st==="skip"?"—":"❌";
const chDay=at=>at?at.slice(8,10)+"."+at.slice(5,7)+"."+at.slice(0,4):"";
function chLinks(t){return esc(t).replace(/(заявк[а-яё]*\s*№?\s*|З-\s*|Z-\s*|№\s*)(\d{4,6})/gi,(m,a,n)=>`<a href="#/find/${n}">${m}</a>`).replace(/\n/g,"<br>")}
async function vChat(id,changed){if(!chOk()){location.hash="#/home";return}if(changed&&$("#chl"))return;const W=can.write();
  $("#main").innerHTML=`<h1>💬 Чат склада</h1><div class="muted" style="margin:-6px 0 10px">Пишите сюда или <b>вставьте переписку</b> из WhatsApp / Telegram (выделить → копировать). Программа сама разберёт: строки выдачи «7401 1 20 ПЛ 8» → журнал «🤝 Чужие заявки» (кто выдал = автор сообщения), «пропуск 7401 7383» → черновик пропуска (ждёт на компьютере), задачи («сделать», «проверить», «завтра»…) → 📌 в дневник, файлы — в нужную папку кнопкой. Повторная вставка не задваивает.</div>
   <div class="card" id="chcard"><textarea id="cht" rows="4" placeholder="Сообщение — или вставьте переписку из WhatsApp / Telegram"></textarea>
    <div class="row" style="gap:8px;flex-wrap:wrap;align-items:center;margin-top:6px"><label class="btn sm">📎 Файлы<input type="file" id="chf" multiple hidden accept="application/pdf,image/*,.xlsx,.xls,.docx,.doc"></label><span id="chfn" class="muted" style="font-size:13px"></span>
     ${W?`<label style="display:flex;gap:6px;align-items:center;font-size:14px"><input type="checkbox" id="chap" checked> сразу разнести: выдачи и задачи</label>`:""}</div>
    <div id="chpv" style="margin-top:6px"></div><button class="btn p big" id="chsend" style="width:100%;margin-top:8px">➤ ОТПРАВИТЬ</button><div id="chres" style="margin-top:6px"></div></div>
   <div class="row noprint" style="gap:6px;flex-wrap:wrap;align-items:center;margin:10px 0"><input id="chq" placeholder="Поиск: текст, автор, № заявки" value="${esc(CHT.q)}" style="max-width:240px">
    <select id="chw" style="max-width:180px"><option value="">Все авторы</option></select>
    <select id="chd" style="max-width:120px">${[[7,"7 дней"],[30,"30 дней"],[90,"90 дней"],[365,"год"]].map(([v,t])=>`<option value="${v}" ${CHT.days===v?"selected":""}>${t}</option>`).join("")}</select>
    ${[["","Все"],["issue","📥 выдачи"],["task","📌 задачи"],["pass","🎫 пропуска"],["media","📎 файлы"]].map(([k,t])=>`<button class="btn sm ${CHT.kind===k?"p":""}" data-chk="${k}">${t}</button>`).join("")}
    <button class="btn sm" id="chx">📊 Excel</button><button class="btn sm" id="chcl">📤 Для Claude</button>${can.admin()||role()==="manager"?`<button class="btn sm" id="chcfg">⚙ Слова-задачи</button>`:""}</div>
   <div id="chl">⏳ …</div>`;
  const ta=$("#cht");ta.oninput=()=>{clearTimeout(CHT.t);CHT.t=setTimeout(chPreview,600)};
  $("#chf").onchange=e=>{CHT.files=[...e.target.files];e.target.value="";$("#chfn").textContent=CHT.files.length?"📎 "+CHT.files.map(f=>f.name).join(", ")+" ✕":"";};
  $("#chfn").onclick=()=>{CHT.files=[];$("#chfn").textContent=""};
  $("#chsend").onclick=e=>act(e.target,chSend);
  let t=0;$("#chq").oninput=e=>{clearTimeout(t);t=setTimeout(()=>{CHT.q=e.target.value.trim();chList()},400)};
  $("#chw").onchange=e=>{CHT.who=e.target.value;chList()};$("#chd").onchange=e=>{CHT.days=+e.target.value;chList()};
  document.querySelectorAll("[data-chk]").forEach(b=>b.onclick=()=>{CHT.kind=b.dataset.chk;document.querySelectorAll("[data-chk]").forEach(x=>x.classList.toggle("p",x===b));chList()});
  $("#chx").onclick=e=>act(e.target,chXlsx);$("#chcl").onclick=()=>chClaude();const cf=$("#chcfg");if(cf)cf.onclick=()=>act(cf,chCfg);
  await chList()}
async function chPreview(){if(CHT.busy){CHT.again=1;return}CHT.busy=1;try{await chPreview0()}finally{CHT.busy=0;if(CHT.again){CHT.again=0;chPreview()}}}
async function chPreview0(){const ta=$("#cht"),box=$("#chpv");if(!ta||!box)return;const t=ta.value.trim();if(!t){box.innerHTML="";return}
  let j;try{j=await api("POST","/api/vs/chat/preview",{text:t})}catch(e){box.innerHTML=`<div class="banner red">${esc(e.message)}</div>`;return}
  if(!$("#cht")||$("#cht").value.trim()!==t)return;const S2=j.sum,M=j.msgs;
  box.innerHTML=`<div style="font-size:14px">Сообщений: <b>${S2.msgs}</b>${S2.dup?` · ⚪ уже в чате: ${S2.dup}`:""} · 📥 с выдачей: <b>${S2.issue}</b> (🟢 ${S2.ok} · 🔴 ждут заявки ${S2.wait}) · 📌 задач: <b>${S2.task}</b>${S2.pass?` · 🎫 пропусков: <b>${S2.pass}</b>`:""}</div>
   ${M.length>1||M.some(o=>o.kind!=="msg")?`<div class="tw" style="max-height:340px;overflow:auto;margin-top:4px"><table>${M.slice(0,300).map(o=>`<tr${o.dup?' style="opacity:.5"':""}><td>${o.dup?"⚪":CH_K[o.kind]}</td><td style="white-space:nowrap"><b>${esc(o.author)}</b><br><small class="muted">${chDay(o.at)} ${o.at.slice(11)}</small></td>
     <td>${esc(o.text.slice(0,300)).replace(/\n/g,"<br>")}${o.media?" <i>(файл не скопирован)</i>":""}${o.pass?`<br><small>🎫 пропуск: № ${o.pass.nos.map(esc).join(", ")}${o.pass.pos&&o.pass.pos.length?" · поз. "+o.pass.pos.join(", "):o.pass.ex&&o.pass.ex.length?" · без поз. "+o.pass.ex.join(", "):" · все позиции"}</small>`:""}${(o.issues||[]).map(r=>`<br><small>${chIs(r)} № ${esc(r.no)} поз. ${r.pos} — <b>${r.qty!=null?fmtQ(r.qty):"?"}</b> ${esc(r.unit||"")}${r.src?" · откуда "+esc(r.src):""}${r.name?" · "+esc(r.name):""}${r.why?" · "+esc(r.why):""}${(r.warn||[]).map(w=>" ⚠ "+esc(w)).join("")}</small>`).join("")}</td></tr>`).join("")}</table></div>`:""}`}
async function chSend(){const t=$("#cht").value.trim();if(!t&&!CHT.files.length)throw new Error("Пусто — напишите сообщение, вставьте переписку или добавьте файл.");
  const fd=new FormData();fd.append("text",t);fd.append("mode",t.split("\n").length>2?"paste":"typed");const ap=$("#chap");fd.append("apply",ap&&ap.checked?"1":"0");
  for(const f of CHT.files)fd.append("f",/^image\//.test(f.type)?await shrinkImg(f,2400):f);
  const j=await api("POST","/api/vs/chat/save",fd,true);
  $("#chres").innerHTML=`<div class="banner" style="border-left:4px solid #22c55e">✅ В чате: ${j.saved}${j.dup?` · ⚪ уже было: ${j.dup}`:""}${j.wrote?` · 📥 выдач записано: ${j.wrote}`:""}${j.waited?` · ⏳ ждут заявки: ${j.waited} (<a href="#/foreign">открыть</a>)`:""}${j.tasks?` · 📌 задач в дневник: ${j.tasks}`:""}${j.passes?` · 🎫 пропусков (черновик — ждёт на компьютере): ${j.passes}`:""}${j.files?` · 📎 файлов: ${j.files}`:""}</div>`;
  $("#cht").value="";$("#chpv").innerHTML="";CHT.files=[];$("#chfn").textContent="";toast("💬 Отправлено","ok");await chList()}
async function chList(){const box=$("#chl");if(!box)return;let j;
  try{j=await api("GET","/api/vs/chat/list?"+new URLSearchParams({q:CHT.q,who:CHT.who,days:CHT.days,kind:CHT.kind}))}catch(e){box.innerHTML=`<div class="banner red">${esc(e.message)}</div>`;return}
  if(!$("#chl"))return;CHT.rows=j.rows;const sw=$("#chw");if(sw){const v=CHT.who;sw.innerHTML=`<option value="">Все авторы</option>`+j.authors.map(a=>`<option ${a===v?"selected":""}>${esc(a)}</option>`).join("")}
  if(!j.rows.length){box.innerHTML=`<div class="muted">Сообщений нет${CHT.q||CHT.who||CHT.kind?" по этому фильтру":""}.</div>`;return}
  const W=can.write();let day="",h="";
  [...j.rows].reverse().forEach(r=>{const d=chDay(r.at);if(d!==day){day=d;h+=`<div class="muted" style="text-align:center;margin:12px 0 6px;font-size:13px">— ${d} —</div>`}
    const me=r.author===(S.user.name||S.user.username),R=r.result||{};
    const chip=r.kind==="issue"?(r.status==="done"?`<span class="pill ${R.waited?"y":"g"}">📥 записано ${R.wrote||0}${R.waited?` · ⏳ ждут ${R.waited}`:""}${R.dup?` · ⚪ ${R.dup}`:""}</span> <a href="#/foreign" style="font-size:12px">журнал</a>`:W?`<button class="btn sm" data-cha="${r.id}">📥 Разнести</button>`:"")
      :r.kind==="pass"?(r.status==="done"?`<span class="pill g">🎫 ${esc(R.title||"пропуск")} · строк ${R.rows||0}</span> <button class="btn sm" data-chpass="${esc(R.pass||"")}">Открыть</button>`:W?`<button class="btn sm" data-cha="${r.id}">🎫 Сделать пропуск</button>${R.err?` <small style="color:var(--r)">${esc(R.err)}</small>`:""}`:"")
      :r.kind==="task"?(r.status==="done"?`<span class="pill">📌 в дневнике</span> <a href="#/diary" style="font-size:12px">открыть</a>`:W?`<button class="btn sm" data-cha="${r.id}">📌 В задачи</button>`:"")
      :W&&r.text?`<button class="btn sm" data-cha="${r.id}" title="Записать в дневник как «📌 сделать»">📌</button>`:"";
    h+=`<div style="display:flex;${me?"justify-content:flex-end":""};margin:6px 0"><div class="card" style="max-width:92%;margin:0;padding:8px 10px;${me?"background:rgba(59,130,246,.1)":""}">
      <div style="font-size:12px" class="muted"><b style="color:var(--fg)">${esc(r.author)}</b> · ${r.at.slice(11)}${r.by_name&&r.by_name!==r.author?` · вставил ${esc(r.by_name)}`:""}</div>
      ${r.text?`<div style="margin-top:2px">${chLinks(r.text)}</div>`:""}
      ${r.files.map(f=>`<div class="row" style="gap:4px;flex-wrap:wrap;align-items:center;margin-top:4px"><span>📎 ${esc(f.replace(/_[a-z0-9]{10}(\.\w+)$/i,"$1"))}</span><button class="btn sm" data-cho="${r.id}|${esc(f)}">👁</button>${W?`${/\.(pdf|jpe?g|png|webp|heic|tiff?|bmp)$/i.test(f)&&!/^чисто_/.test(f)?`<button class="btn sm" data-chcl="${r.id}|${esc(f)}" title="Очистить: обрезать лист, убрать тень, контраст, повернуть — копия рядом">✨</button>`:""}<button class="btn sm" data-chr="fg|${r.id}|${esc(f)}" title="Прочитать заявки из PDF — «Чужие заявки»">➜ 🤝 Чужие</button><button class="btn sm" data-chr="zay|${r.id}|${esc(f)}">➜ 📁 Заявки</button><button class="btn sm" data-chr="upd|${r.id}|${esc(f)}">➜ 📁 УПД</button>`:""}</div>`).join("")}
      <div class="row" style="gap:6px;align-items:center;margin-top:4px;flex-wrap:wrap">${chip}${W?`<button class="btn sm" data-chdel="${r.id}" title="Удалить сообщение" aria-label="Удалить" style="margin-left:auto">✕</button>`:""}</div></div></div>`});
  box.innerHTML=h;
  box.querySelectorAll("[data-cha]").forEach(b=>b.onclick=()=>act(b,async()=>{const r=await api("POST","/api/vs/chat/apply",{id:b.dataset.cha});const R=r.result||{};toast(R.wrote!=null?`📥 Записано ${R.wrote}, ждут ${R.waited}`:"📌 В дневнике","ok");await chList()}));
  box.querySelectorAll("[data-chdel]").forEach(b=>b.onclick=()=>{const r=CHT.rows.find(x=>x.id===b.dataset.chdel);if(!confirm(`Удалить сообщение «${(r.text||"файл").slice(0,80)}»?${r.status==="done"?"\nЗаписанное по нему (выдача, задача) останется.":""}`))return;act(b,async()=>{await api("POST","/api/vs/chat/del",{id:r.id});await chList()},"Удалено")});
  box.querySelectorAll("[data-cho]").forEach(b=>b.onclick=()=>act(b,async()=>{const [id,f]=b.dataset.cho.split("|");const ft=await fileToken();window.open(`/api/files/chat_msgs/${id}/${encodeURIComponent(f)}?token=${ft}`,"_blank")}));
  box.querySelectorAll("[data-chr]").forEach(b=>b.onclick=()=>act(b,()=>chRoute(...b.dataset.chr.split("|"))));
  box.querySelectorAll("[data-chpass]").forEach(b=>b.onclick=()=>act(b,async()=>{if(!b.dataset.chpass)throw new Error("Пропуск не найден");passEdit(await api("GET","/api/collections/passes/records/"+b.dataset.chpass))}));
  box.querySelectorAll("[data-chcl]").forEach(b=>b.onclick=()=>chClean(...b.dataset.chcl.split("|")))}
/* 1.9.111: ✨ очистить фото / PDF — копия рядом в том же сообщении, оригинал не трогаем */
function chClean(id,f){modal(`<h3>✨ Очистить файл</h3><div class="muted">Обрежу лист по краям, уберу тень, подниму контраст. Получится копия «чисто_…» рядом — оригинал останется. Если лист на фото лежит боком или вверх ногами — выберите поворот.</div>
   <div class="row" style="gap:6px;flex-wrap:wrap;margin-top:10px">${[[0,"✨ Как есть"],[90,"⟳ 90° вправо"],[180,"↕ Вверх ногами"],[270,"⟲ 90° влево"]].map(([v,t])=>`<button class="btn ${v?"":"p"}" data-rot="${v}">${t}</button>`).join("")}<button class="btn" data-close>Отмена</button></div><div id="chclr" class="muted" style="margin-top:8px"></div>`,
  mb=>mb.querySelectorAll("[data-rot]").forEach(b=>b.onclick=()=>act(b,async()=>{$("#chclr",mb).textContent="⏳ Чищу… фото — секунды, PDF — до минуты";const r=await api("POST","/api/vs/chat/clean",{id,file:f,rot:+b.dataset.rot});closeModal();toast(`✨ Готово: ${r.name.replace(/_[a-z0-9]{10}(\.\w+)$/i,"$1")}`,"ok");await chList()})))}
/* 1.9.111: «📤 Для Claude» — всё за день одним текстом: что пришло, что записано, что ждёт, что программа не поняла */
async function chClaude(){modal(`<h3>📤 Для Claude — за день</h3><div class="muted">Скопируйте и вставьте в чат с Claude: он проверит, что разнесено неверно или пропущено, и подскажет, чему научить программу.</div>
   <div class="row" style="gap:6px;align-items:center;margin-top:8px"><input type="date" id="chcd" value="${tday()}" style="max-width:170px"><button class="btn sm" id="chcgo">Собрать</button></div>
   <textarea id="chct" rows="12" readonly style="width:100%;margin-top:8px;font-family:monospace;font-size:12px"></textarea>
   <div class="row" style="gap:6px;margin-top:8px"><button class="btn p grow" id="chccp">📋 Копировать</button><button class="btn" data-close>Закрыть</button></div>`,
  mb=>{const go=async()=>{const d=$("#chcd",mb).value;const [j,pn]=await Promise.all([api("GET","/api/vs/chat/list?"+new URLSearchParams({day:d})),api("GET","/api/vs/foreign/pending").catch(()=>({rows:[],need:[]}))]);$("#chct",mb).value=chClaudeText(d,j.rows,pn)};
    $("#chcgo",mb).onclick=e=>act(e.target,go);$("#chcd",mb).onchange=()=>act($("#chcgo",mb),go);
    $("#chccp",mb).onclick=async()=>{const t=$("#chct",mb);try{await navigator.clipboard.writeText(t.value)}catch(_){t.select();document.execCommand("copy")}toast("📋 Скопировано — вставьте Claude","ok")};go().catch(e=>toast(e.message,"err"))})}
function chClaudeText(d,R,pn){const T={issue:"ВЫДАЧА",task:"ЗАДАЧА",pass:"ПРОПУСК",media:"ФАЙЛ",ref:"ЗАЯВКА",msg:"сообщение"};const L=[];
  L.push(`### Чат склада за ${dmy(d)} — проверка для Claude`);
  L.push(`Задача: проверь разбор. Скажи (1) какие сообщения разнесены неверно, (2) что программа пропустила (выдача, задача, пропуск записаны как «сообщение»), (3) какие слова/форматы добавить в правила. Сообщений: ${R.length}.`);
  L.push("");L.push("--- Сообщения (время · автор · тип · что записано) ---");
  [...R].reverse().forEach(r=>{const X=r.result||{};let w="";
    if(r.kind==="issue")w=r.status==="done"?`записано ${X.wrote||0}${X.waited?`, ждут заявки ${X.waited}${X.need&&X.need.length?" (№ "+X.need.join(", ")+")":""}`:""}${X.dup?`, уже было ${X.dup}`:""}`:"НЕ РАЗНЕСЕНО";
    else if(r.kind==="task")w=r.status==="done"?"в дневнике":"НЕ РАЗНЕСЕНО";else if(r.kind==="pass")w=r.status==="done"?`черновик «${X.title||""}», строк ${X.rows||0}`:"НЕ СДЕЛАН"+(X.err?" — "+X.err:"");
    L.push(`[${r.at.slice(11)}] ${r.author} · ${T[r.kind]||r.kind}${w?" · "+w:""}`);if(r.text)L.push("  "+r.text.replace(/\n/g,"\n  "));if(r.files&&r.files.length)L.push("  файлы: "+r.files.map(f=>f.replace(/_[a-z0-9]{10}(\.\w+)$/i,"$1")).join(", "))});
  const P=pn.rows||[];L.push("");L.push(`--- ⏳ Ждут заявки сейчас: ${P.length} стр. ---`);
  (pn.need||[]).forEach(n=>L.push(`№ ${n.no}: ${n.lines} стр.${n.has?" (заявка есть, не хватает позиций)":" (заявки нет — завести)"}`));
  return L.join("\n")}
async function chFile(id,f){const ft=await fileToken();const r=await fetch(`/api/files/chat_msgs/${id}/${encodeURIComponent(f)}?token=${ft}`);if(!r.ok)throw new Error("Файл не открылся");
  const bl=await r.blob();return new File([bl],f.replace(/_[a-z0-9]{10}(\.\w+)$/i,"$1"),{type:bl.type||"application/pdf"})}
async function chRoute(to,id,f){const file=await chFile(id,f);
  if(to==="fg"){if(!/pdf/i.test(file.type)&&!/\.pdf$/i.test(file.name))throw new Error("«Из PDF» читает только PDF. Фото заявки — в «📁 Заявки».");
    location.hash="#/foreign";for(let k=0;k<50&&!$("#fqpdf");k++)await new Promise(r=>setTimeout(r,200));if(!$("#fqpdf"))throw new Error("Не открылась карточка «Быстрый ввод»");
    $("#fqpdf").scrollIntoView({block:"center"});return fqPdf(file)}
  const fd=new FormData();fd.append("kind",to);fd.append("name",file.name);fd.append("uploaded_by",S.user.id);fd.append("file",file);
  await api("POST","/api/collections/inbox_files/records",fd,true);toast("📁 Положено в папку «"+(to==="upd"?"Поставки (УПД)":"Заявки")+"»","ok");location.hash="#/inbox/"+to}
async function chXlsx(){const R=CHT.rows;if(!R.length)throw new Error("Нечего выгружать — по фильтру нет сообщений.");
  const H=["Дата","Время","Автор","Сообщение","Тип","Что записано","Файлы"],T={issue:"📥 выдача",task:"📌 задача",pass:"🎫 пропуск",media:"📎 файл",ref:"🔗 заявка",msg:"сообщение"};
  const rows=[{h:26,c:H.map(v=>({v,s:XS.head}))}].concat([...R].reverse().map(r=>{const X=r.result||{},st=r.kind==="issue"?(r.status==="done"?(X.waited?XS.sY:XS.sG):XS.txt):r.kind==="task"?XS.sB:XS.txt;
    const what=r.kind==="issue"?(r.status==="done"?`записано ${X.wrote||0}${X.waited?", ждут заявки "+X.waited+(X.need&&X.need.length?" (№ "+X.need.join(", ")+")":""):""}`:"не разнесено"):r.kind==="task"?(r.status==="done"?"в дневнике":""):r.kind==="pass"?(r.status==="done"?"пропуск «"+(X.title||"")+"»":"не сделан"):"";
    return {c:[{v:chDay(r.at),s:XS.txt},{v:r.at.slice(11),s:XS.txt},{v:r.author,s:XS.txt},{v:r.text,s:XS.txt},{v:T[r.kind]||"",s:st},{v:what,s:st},{v:r.files.map(f=>f.replace(/_[a-z0-9]{10}(\.\w+)$/i,"$1")).join(", "),s:XS.txt}]}}));
  saveBlob(xlsxBlob([{name:"Чат склада",cols:[11,7,18,70,13,30,24],rows,freeze:1,filter:"A1:G"+rows.length}]),"Chat_sklada_"+tday()+".xlsx")}
async function chCfg(){const c=await api("GET","/api/vs/chat/cfg");
  modal(`<h3>⚙ Слова-задачи</h3><div class="muted">Если в сообщении есть одно из этих слов — оно идёт как «📌 сделать» в дневник. Через запятую или с новой строки. Можно по-сербски.</div>
   <textarea id="chcw" rows="7" style="width:100%;margin-top:6px">${esc(c.task.join(", "))}</textarea>
   <div class="row" style="gap:6px;margin-top:8px"><button class="btn p grow" id="mok">💾 Сохранить</button><button class="btn" id="chcr">↩ Как было</button><button class="btn" data-close>Отмена</button></div>`,
   mb=>{$("#mok",mb).onclick=e=>act(e.target,async()=>{await api("POST","/api/vs/chat/cfg",{task:$("#chcw",mb).value});closeModal()},"Сохранено");
     $("#chcr",mb).onclick=e=>act(e.target,async()=>{const r=await api("POST","/api/vs/chat/cfg",{reset:1});$("#chcw",mb).value=r.task.join(", ")},"Вернули исходные")})}
