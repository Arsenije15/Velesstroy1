/* VELESSTROY — часть программы 1.9.128: чужие заявки — текст бланков → «⚡ Быстрый ввод» и «⬇ Все чужие заявки» (Excel).
   Грузится из index.html, только когда нужна. api, all, $, esc, toast, dmy, fmtQ, num, xlsxBlob, saveBlob, XS, tday, fqPreview — из index.html. */
// текст бланков (пакет «📎 Файлы для Claude» / скопированные заявки) → строки быстрого ввода с PID, поставщиком, УПД
async function fgxText(t){const box=$("#fqp"),ta=$("#fqt");if(!box||!ta)return;
  box.innerHTML=`<div class="muted">⏳ Разбираю текст заявок…</div>`;let j;
  try{j=await api("POST","/api/vs/foreign/quick/text",{text:t})}catch(e){box.innerHTML=`<div class="banner red">${esc(e.message)}</div>`;return false}
  ta.value=j.text;const Z=j.zayavki||[],N=Z.filter(z=>z.notes&&z.notes.length);
  const head=`<div class="banner" style="border-left:4px solid #22c55e">📄 Из текста: заявок <b>${Z.length}</b>, строк <b>${Z.reduce((a,z)=>a+z.rows,0)}</b> — с PID, поставщиком и УПД. Ниже — проверка, потом «Завести».</div>
   ${(j.check||[]).length||N.length?`<div class="banner" style="border-left:4px solid #f59e0b">⚠ Проверьте глазами:<br>${N.map(z=>`№ ${esc(z.no)}: ${z.notes.map(esc).join(" ")}`).concat((j.check||[]).map(esc)).join("<br>")}</div>`:""}`;
  FG.fqHead=head;return true}   // дальше обычная проверка строк (fqPreview0), шапка — сверху
// все чужие заявки — одна строка = одна позиция: заказано / выдано по факту / осталось, поставщик, УПД
async function fgxAll(){
  const R=await all("requests",'keeper!=""&&status!="cancelled"',"created");if(!R.length)throw new Error("Чужих заявок пока нет.");
  const I=[];for(let k=0;k<R.length;k+=40){const part=R.slice(k,k+40);I.push(...await all("request_items",part.map(r=>`request="${r.id}"`).join("||"),"sort,created"))}
  const by={};I.forEach(it=>(by[it.request]=by[it.request]||[]).push(it));
  const nk=s=>String(s||"").replace(/\D/g,"").padStart(12,"0")+String(s||"");R.sort((a,b)=>nk(a.number)<nk(b.number)?-1:1);
  const H=["№ заявки","Дата","Кому","Кладовщик","№","PID","Материал","Наименование в 1С","Ед.","Заказано","Выдано по факту","Осталось","Поставщик","Документ поставки (УПД)","Статус"];
  const rows=[{h:20,c:[{v:"🤝 Чужие заявки — все позиции · "+dmy(tday()),s:XS.title}]},{h:30,c:H.map(h=>({v:h,s:XS.head}))}];const sum=[];
  R.forEach(r=>{const its=by[r.id]||[];let full=0,part=0;
    its.forEach((it,i)=>{const o=num(it.qty_ordered),d=num(it.qty_issued),left=Math.max(0,Math.round((o-d)*1000)/1000);
      const st=d<=0?"не выдано":d+1e-9>=o?"выдано":"частично",s=d<=0?XS.txt:d+1e-9>=o?XS.full:XS.part;if(st==="выдано")full++;else if(st==="частично")part++;
      rows.push({c:[r.number,dmy(r.req_date||r.created),r.recipient||"",r.keeper||"",i+1,it.rd||"",it.material||"",it.name1c||"",it.unit||"",o,d,left,it.supplier||"",it.supply_doc||"",st].map((v,k)=>({v,s:k>=9&&k<=11?(k===10&&d>0?s:XS.num):k===14?s:XS.txt}))})});
    sum.push([r.number,dmy(r.req_date||r.created),r.recipient||"",r.keeper||"",its.length,full,part,its.length-full-part,r.status==="open"?"открыта":"закрыта"])});
  const SH=["№ заявки","Дата","Кому","Кладовщик","Позиций","Выдано","Частично","Не выдано","Заявка"];
  const srows=[{h:28,c:SH.map(h=>({v:h,s:XS.head}))}].concat(sum.map(x=>({c:x.map((v,k)=>({v,s:k===5&&v?XS.full:k===6&&v?XS.part:k>=4&&k<=7?XS.num:XS.txt}))})));
  saveBlob(xlsxBlob([{name:"Позиции",cols:[10,11,30,16,5,16,48,36,7,10,12,10,28,30,11],rows,freeze:2,filter:"A2:O"+rows.length},{name:"Заявки",cols:[10,11,34,18,9,9,9,10,10],rows:srows,freeze:1,filter:"A1:I"+srows.length}]),"Chuzhie_zayavki_vse_"+tday()+".xlsx");
  toast(`⬇ Чужие заявки: ${R.length}, позиций ${I.length}`,"ok")}
