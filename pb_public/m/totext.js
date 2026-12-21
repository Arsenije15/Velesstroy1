/* VELESSTROY — часть программы «Текст из файла» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
const txKey=id=>"vs_totext_"+id;
async function toText(){let cur=null;try{cur=(await api("GET","/api/vs/totext/last")).item}catch(_){}
  const info=x=>x?`<b>${esc(x.fname)}</b>${x.pages?" · страниц: "+x.pages:""}${x.how?" · "+esc(x.how):""}${x.warn?` · <span style="color:#b45309">⚠ ${esc(x.warn)}</span>`:""} <span class="muted">· ${dt(x.created)}</span>`:"Файл ещё не выбран.";
  const saved=x=>{try{return x?localStorage.getItem(txKey(x.id)):null}catch(_){return null}};
  modal(`<h3>📝 Текст из файла</h3>
   <div class="muted">PDF, фото, скан, Word, Excel → текст. Бесплатно, без нейросети: PDF из Excel / Word — сразу, скан и фото — распознавание на сервере (10–40 секунд на страницу, до 10 страниц).</div>
   <div class="row" style="gap:6px;margin-top:8px;flex-wrap:wrap"><label class="btn acc">📎 Выбрать файл<input type="file" id="txf" accept="application/pdf,image/*,.doc,.docx,.xls,.xlsx,.pptx,.txt,.csv,.md" hidden></label>
    <label class="btn">📷 Сфотографировать<input type="file" id="txc" accept="image/*" capture="environment" hidden></label></div>
   <div id="txi" style="margin-top:8px">${info(cur)}</div>
   <textarea id="txt" rows="12" style="width:100%;margin-top:6px;font-family:ui-monospace,Consolas,monospace;font-size:14px" placeholder="Здесь появится текст файла — его можно исправить">${esc(saved(cur)||(cur&&cur.text)||"")}</textarea>
   <div class="row" style="gap:6px;margin-top:8px;flex-wrap:wrap"><button class="btn" id="txcp">📋 Копировать</button><button class="btn" id="txdl">⬇ Скачать .txt</button>${can.zay()?"":`<button class="btn p" id="txz">→ Заявка текстом</button>`}<button class="btn" data-close>Закрыть</button></div>`,box=>{
   const ta=$("#txt",box);ta.oninput=()=>{if(cur)try{localStorage.setItem(txKey(cur.id),ta.value)}catch(_){}};
   const go=async f=>{if(!f)return;const i=$("#txi",box);i.innerHTML=`<div class="muted">⏳ Читаю «${esc(f.name||"фото")}»… ${/pdf|image/i.test(f.type)?"скан или фото — 10–40 секунд на страницу":""}</div>`;
     try{const x=/^image\//.test(f.type)?await shrinkImg(f,2400):f;const fd=new FormData();fd.append("f",x,f.name||x.name||"foto.jpg");const j=await api("POST","/api/vs/totext",fd,true);cur=j;
       ta.value=j.text||"";i.innerHTML=info(j);toast(j.text?"Текст готов: "+j.text.length+" знаков":"Текста не нашёл",j.text?"ok":"err")}catch(e){i.innerHTML=`<div class="banner red">${esc(e.message)}</div>`}};
   ["#txf","#txc"].forEach(s=>{const inp=$(s,box);inp.onchange=()=>{const f=inp.files[0];inp.value="";go(f)}});
   $("#txcp",box).onclick=async()=>{try{await navigator.clipboard.writeText(ta.value);toast("Скопировано","ok")}catch(_){ta.select();toast("Выделено — нажмите Ctrl+C","ok")}};
   $("#txdl",box).onclick=()=>{if(!ta.value.trim())return toast("Текста нет","err");const a=document.createElement("a");a.href=URL.createObjectURL(new Blob(["\ufeff"+ta.value],{type:"text/plain;charset=utf-8"}));
     a.download=((cur&&cur.fname)||"текст").replace(/\.[A-Za-z0-9]{2,5}$/,"")+".txt";document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},500)};
   const z=$("#txz",box);if(z)z.onclick=()=>act(z,async()=>{if(!ta.value.trim())throw new Error("Текста нет — сначала выберите файл.");
     const j=await api("POST","/api/vs/totext/zay",{id:cur?cur.id:"",text:ta.value});closeModal();toast(j.file?"📁 В папке «Заявки» — читаю исходный файл как заявку…":"📁 В папке «Заявки» — читаю как «Заявка текстом»…","ok");
     let st="";for(let k=0;k<(j.file?45:20)&&st!=="ready"&&st!=="error";k++){/* 1.9.97: PDF / фото читается дольше */try{await api("POST","/api/vs/inbox/next",{})}catch(_){}try{st=(await api("GET","/api/vs/inbox/item/"+j.id)).status}catch(_){}if(st!=="ready"&&st!=="error")await new Promise(r=>setTimeout(r,1500))}
     if(st==="ready")return inbConfirm(j.id);location.hash="#/inbox/zay";toast(st==="error"?"Не разобрал текст — откройте папку «Заявки»":"Читается — заявка появится в «Ждут подтверждения»",st==="error"?"err":"ok")})})}

/* 1.9.126: «📎 Файлы для Claude» — на компьютере добавить файлы (сразу несколько), на телефоне отметить и одним пакетом
   «Копировать» / «Поделиться» в Claude. Текст читает сервер (тот же чтец), каждый видит только свои файлы. */
const tcDay=s=>{try{return new Date(String(s).replace(" ","T")).toDateString()===new Date().toDateString()}catch(_){return false}};
async function toClaude(){let items=[];const sel=new Set();
  const load=async()=>{items=(await api("GET","/api/vs/toclaude/list?days=14")).items||[];if(!sel.size)items.filter(x=>tcDay(x.created)).forEach(x=>sel.add(x.id))};
  try{await load()}catch(e){return toast(e.message,"err")}
  modal(`<h3>📎 Файлы для Claude</h3>
   <div class="muted">1) На компьютере: «Добавить файлы» — можно сразу много (PDF, фото, Word, Excel). Сервер сам достаёт из них текст.<br>
   2) На телефоне: откройте здесь же, отметьте файлы и нажмите «Поделиться» → Claude (или «Копировать» и вставьте в чат). Бесплатно, никуда само не отправляется.</div>
   <div class="row" style="gap:6px;margin-top:8px;flex-wrap:wrap"><label class="btn acc">📎 Добавить файлы<input type="file" id="tcf" multiple accept="application/pdf,image/*,.doc,.docx,.xls,.xlsx,.pptx,.txt,.csv,.md" hidden></label>
    <button class="btn" id="tcall">☑ Все</button><button class="btn" id="tcnone">☐ Снять</button><button class="btn" id="tcref">↻ Обновить</button></div>
   <div id="tcst" style="margin-top:6px"></div>
   <div id="tcl" style="margin-top:6px;max-height:46vh;overflow:auto"></div>
   <div id="tcsum" class="muted" style="margin-top:6px"></div>
   <div class="row" style="gap:6px;margin-top:8px;flex-wrap:wrap"><button class="btn p" id="tcsh">📤 Поделиться</button><button class="btn" id="tccp">📋 Копировать пакет</button><button class="btn" id="tcdl">⬇ Скачать .txt</button><button class="btn" data-close>Закрыть</button></div>`,box=>{
   const draw=()=>{const L=$("#tcl",box);
     L.innerHTML=items.length?items.map(x=>`<label class="row" style="gap:8px;align-items:flex-start;padding:6px 4px;border-bottom:1px solid var(--line,#e5e7eb);cursor:pointer">
       <input type="checkbox" data-id="${x.id}" ${sel.has(x.id)?"checked":""} style="margin-top:4px">
       <span><b>${esc(x.fname)}</b><br><span class="muted">${dt(x.created)}${x.pages?" · стр.: "+x.pages:""}${x.how?" · "+esc(x.how):""} · ${x.chars} знаков</span>${x.warn?`<br><span style="color:#b45309">⚠ ${esc(x.warn)}</span>`:""}${x.chars?"":`<br><span style="color:#b91c1c">текст не найден</span>`}</span></label>`).join("")
       :`<div class="muted">За 14 дней файлов нет — нажмите «Добавить файлы».</div>`;
     L.querySelectorAll("[data-id]").forEach(c=>c.onchange=()=>{c.checked?sel.add(c.dataset.id):sel.delete(c.dataset.id);sum()});sum()};
   const TC_MAX=200000;   // 1.9.127: как MAXCH на сервере
   const sum=()=>{const s=items.filter(x=>sel.has(x.id)),n=s.reduce((k,x)=>k+x.chars,0),el=$("#tcsum",box);
     el.innerHTML=s.length?`Отмечено: ${s.length} · примерно ${n.toLocaleString("ru-RU")} знаков`+(n>TC_MAX?`<br><b style="color:#b45309">⚠ Больше 200 000 знаков — конец пакета обрежется. Отправьте частями: отметьте меньше файлов.</b>`:n>60000?`<br><span style="color:#b45309">Большой пакет — заметно расходует лимит Claude. Отмечайте только нужное.</span>`:""):"Ничего не отмечено"};
   draw();
   $("#tcall",box).onclick=()=>{items.forEach(x=>sel.add(x.id));draw()};$("#tcnone",box).onclick=()=>{sel.clear();draw()};
   $("#tcref",box).onclick=async()=>{try{await load();draw()}catch(e){toast(e.message,"err")}};
   const inp=$("#tcf",box);inp.onchange=async()=>{const fs=[...inp.files];inp.value="";if(!fs.length)return;const st=$("#tcst",box);let ok=0,bad=0;
     for(let i=0;i<fs.length;i++){const f=fs[i];st.innerHTML=`<div class="muted">⏳ ${i+1} из ${fs.length}: читаю «${esc(f.name)}»… ${/pdf|image/i.test(f.type)?"скан или фото — 10–40 секунд на страницу":""}</div>`;
       try{const x=/^image\//.test(f.type)?await shrinkImg(f,2400):f;const fd=new FormData();fd.append("f",x,f.name||"foto.jpg");const j=await api("POST","/api/vs/totext",fd,true);sel.add(j.id);ok++}
       catch(e){bad++;toast("«"+f.name+"»: "+e.message,"err")}}
     st.innerHTML=`<div class="banner ${bad?"":"green"}">✅ Прочитано: ${ok}${bad?` · ⚠ не прочитано: ${bad}`:""}</div>`;try{await load()}catch(_){}draw()};
   const getPack=async()=>{const ids=items.filter(x=>sel.has(x.id)).map(x=>x.id);if(!ids.length)throw new Error("Отметьте файлы.");
     const j=await api("POST","/api/vs/toclaude/pack",{ids});if(j.cut)toast("Пакет больше 200 000 знаков — конец обрезан. Отправьте частями.","err");return j};
   const fname=()=>{const d=new Date(),p=n=>String(n).padStart(2,"0");return `для_claude_${p(d.getDate())}.${p(d.getMonth()+1)}.${d.getFullYear()}.txt`};
   const dl=t=>{const a=document.createElement("a");a.href=URL.createObjectURL(new Blob(["\ufeff"+t],{type:"text/plain;charset=utf-8"}));a.download=fname();document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},500)};
   $("#tccp",box).onclick=e=>act(e.currentTarget,async()=>{const j=await getPack();try{await navigator.clipboard.writeText(j.text);toast(`Скопировано: ${j.n} файлов — вставьте в чат Claude`,"ok")}
     catch(_){const ta=document.createElement("textarea");ta.value=j.text;document.body.appendChild(ta);ta.select();let k=false;try{k=document.execCommand("copy")}catch(_){}ta.remove();toast(k?"Скопировано":"Не удалось скопировать — нажмите «Скачать .txt»",k?"ok":"err")}});
   $("#tcdl",box).onclick=e=>act(e.currentTarget,async()=>{dl((await getPack()).text)});
   $("#tcsh",box).onclick=e=>act(e.currentTarget,async()=>{const j=await getPack();const file=new File(["\ufeff"+j.text],fname(),{type:"text/plain"});
     try{if(navigator.canShare&&navigator.canShare({files:[file]}))return await navigator.share({files:[file],title:"Для Claude"});if(navigator.share)return await navigator.share({text:j.text,title:"Для Claude"})}
     catch(err){if(err&&err.name==="AbortError")return}
     dl(j.text);toast("Поделиться здесь нельзя — файл скачан, отправьте его в Claude","ok")})})}
