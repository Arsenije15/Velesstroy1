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
