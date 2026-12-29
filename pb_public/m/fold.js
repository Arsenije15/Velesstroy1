/* VELESSTROY — часть программы 1.9.137: «📂 Приёмка из папки» и «Как набралось».
   Папка поставщика (или общая папка «Отгрузки») читается в браузере: сначала только ИМЕНА файлов, открываются лишь подходящие УПД и спецификация.
   Читает файлы та же страница «УПД → ЖВК» (скрытый /zhvk.html) — Excel и PDF, один и тот же код. Ничего не запрещает.
   S, api, $, esc, act, toast, modal, fmtQ, dt, shrink, sfRoot — из index.html. */
(()=>{const c=document.createElement("style");c.textContent=`.fdz{border:2px dashed var(--line);border-radius:12px;padding:22px 12px;text-align:center;margin-top:10px}.fdz.on{border-color:#22c55e}.fd-y{background:#fde68a!important;color:#1c1300!important;font-weight:600}.fd-r{background:#fee2e2!important;color:#7f1d1d!important}.fd-g{background:#dcfce7!important;color:#14532d!important}.fd-y,.fd-r,.fd-g{border-radius:8px;padding:8px 10px;margin-top:6px}.fd-y *:not(input):not(button),.fd-r *:not(input):not(button),.fd-g *:not(input):not(button){color:inherit!important}
.nabt{width:100%;font-size:13px;border-collapse:collapse;margin-top:4px}.nabt td{padding:3px 6px 3px 0;vertical-align:top;border-top:1px dashed var(--line)}`;document.head.appendChild(c)})();

/* ===== «Как набралось» на карточке заявки ===== */
async function nabFill(id){let j;try{j=await api("GET","/api/vs/issue/steps?request="+encodeURIComponent(id))}catch(_){return}
  document.querySelectorAll("[data-nab]").forEach(el=>{const d=j.items[el.dataset.nab];if(!d||!d.steps.length&&!d.free.length){el.innerHTML="";return}
    const u=esc(d.unit||""),q=v=>(v>0?"+":"−")+fmtQ(Math.abs(v)),bad=Math.abs(d.diff)>1e-6,L=d.steps,un=L.filter(x=>x.q>0&&!x.pass);
    const row=x=>`<tr><td style="white-space:nowrap">${dt(x.at).replace(/\.\d{4}/,"")}</td><td style="white-space:nowrap"><b>${q(x.q)} ${u}</b></td><td>${esc(x.how)}${x.by?`<br><small class="muted">${esc(x.by)}</small>`:""}</td><td>${j.foreign?"":x.pass?`✓ ${fmtQ(x.pass.q)}${Math.abs(x.pass.q-x.q)>1e-6?" ⚠":""}`:bad&&x.q>0?"⛔ нет":""}</td></tr>`;
    const why=!bad?"":un.length&&d.diff>0?un.map(x=>`${dt(x.at).slice(0,5)} ${esc(x.how)} ${q(x.q)} — пропуска нет`).slice(0,3).join("; "):d.free.length?d.free.map(p=>`пропуск от ${dt(p.at).slice(0,5)} на ${fmtQ(p.q)} ${u} — выдача не записана`).slice(0,3).join("; "):"количество в пропуске и в выдаче разное";
    el.innerHTML=`${bad?`<div class="fd-r nabbad"><b>⚠ Не сходится на ${fmtQ(Math.abs(d.diff))} ${u}</b> · выдано ${fmtQ(d.iss)}, по пропускам ${fmtQ(d.pass)}<br><small>${why}</small></div>`:""}
     <details class="nabd"${bad||L.length<=4?" open":""} style="margin-top:6px"><summary><b>Как набралось: ${fmtQ(d.iss)} из ${fmtQ(d.ord)} ${u}</b>${j.foreign?"":j.passes?` <span class="muted">· по пропускам ${fmtQ(d.pass)}</span>`:` <span class="muted">· пропусков в программе нет</span>`}</summary>
     <table class="nabt">${L.map(row).join("")}${d.free.map(p=>`<tr><td style="white-space:nowrap">${dt(p.at).replace(/\.\d{4}/,"")}</td><td></td><td>пропуск № ${esc(p.no||"?")}</td><td>${fmtQ(p.q)} ${u}</td></tr>`).join("")}</table></details>`});
  const b=$("#nablost");if(b)b.innerHTML=j.lost.length?`<div class="fd-y">В пропусках есть строки, которых не нашёл в заявке (в сумму не вошли): ${j.lost.slice(0,5).map(x=>`«${esc(x.n)}» ${esc(x.q)}`).join("; ")}</div>`:""}

/* ===== «📂 Приёмка из папки» ===== */
const FD={files:[],src:"",q:"",rows:[],cache:new Map(),acc:"",busy:0,note:"",name:"",watch:null,loose:[],mem:[],root:null};
const FEXT=/\.(pdf|xlsx?|xlsm|jpe?g|png)$/i;
const fdLat=s=>String(s||"").toUpperCase().replace(/Ё/g,"Е").replace(/[АВЕКМНОРСТХУ]/g,c=>({"А":"A","В":"B","Е":"E","К":"K","М":"M","Н":"H","О":"O","Р":"P","С":"C","Т":"T","Х":"X","У":"Y"})[c]);
const fdKey=s=>fdLat(s).replace(/[^0-9A-ZА-Я]+/g,"").replace(/^0+(?=\d)/,"");
// номер целиком: 10310 есть в «УПД 10310.pdf», но не в «110310»; «016/33549» = «016_33549»
function fdRx(no){const p=fdLat(no).match(/\d+|[A-ZА-Я]+/g);if(!p||!p.some(x=>/\d/.test(x)))return null;return new RegExp("(?<!\\d)"+p.map(x=>/^\d+$/.test(x)?"0*"+x.replace(/^0+(?=\d)/,""):x).join("[^0-9A-ZА-Я]*")+"(?!\\d)")}
// «Техносонус 10310, 10309» или сообщение из группы → слова поставщика и номера УПД
// 1.9.140: «ООО», «ЗАО» — не имя; короткое имя («ПК») годится, если длиннее нет; служебные слова — только целиком («Полипласт» — не «по»)
const FD_LEG=/^(ооо|оао|зао|пао|ао|ип|нао)$/i,FD_STOP=/^(упд|от|на|по|из|в|во|и|с|со|до|к|№|шт|кг|мм|м|м2|м3|т|рул|уп|пал|склад\S{0,3}|спец|груз|фото|док|накладн\S*|выгру\S*|приня\S*|привез\S*|приш\S*|приех\S*)$/i;
function fdParse(t){t=String(t||"").replace(/\d{1,2}\.\d{1,2}\.\d{2,4}/g," ");const nos=[],one=[],w=[],sh=[];let leg=false;
  t.split(/[\s,;]+/).forEach(x=>{x=x.replace(/^[№#(«"“„]+|[)»"”“.:]+$/g,"");if(!x)return;if(/^\d$/.test(x))one.push(x);else if(/\d/.test(x)){if(!nos.some(n=>fdKey(n)===fdKey(x)))nos.push(x)}else if(FD_LEG.test(x))leg=true;else if(FD_STOP.test(x)||!/[A-Za-zА-Яа-яЁё]/.test(x))return;else (x.length>=3?w:sh).push(x)});
  return {nos:(nos.length?nos:one).slice(0,100),words:w.length?w:sh.filter(x=>x.length>1),leg}}
/* 1.9.139: каждая строка — свой поставщик и его УПД. Строка только с номерами относится к поставщику выше (или к строке ниже, если выше никого). Есть «ООО», а имени нет — выше не отдаём */
function fdLots(t){const L=[];let last=[],free=[];String(t||"").split(/\n+/).forEach(l=>{const P=fdParse(l);if(!P.nos.length){if(P.words.length){last=P.words;if(free.length){free.forEach(x=>{x.words=P.words});free=[]}}return}
    const w=P.words.length?P.words:P.leg?[]:last;const ex=L.find(x=>w.length&&x.words.join(" ")===w.join(" "));if(P.words.length)last=P.words;
    if(ex){P.nos.forEach(n=>{if(!ex.nos.some(m=>fdKey(m)===fdKey(n)))ex.nos.push(n)});return}
    const x={words:w,nos:P.nos,files:[],src:"",srcs:[],err:"",sim:[]};L.push(x);if(!w.length&&!P.leg)free.push(x)});return L}
/* --- имя поставщика ↔ имя папки --- */
const fdTok=s=>fdLat(s).split(/[^0-9A-ZА-Я]+/).filter(x=>x&&!/^(OOO|OAO|3AO|ЗAO|ПAO|AO|ИП|HAO)$/.test(x));
// слова, которые есть у многих: сами по себе папку не выбирают
const FD_GEN=new Set(["маркет","строй","торг","торговый","дом","групп","группа","компания","сервис","комплект","инвест","трейд","снаб","завод","юг","центр","плюс","пк","тд","тк","гк","нпо","фирма","материалы"].map(fdLat));
// 3 — имя целиком, 2 — одно из слов (в сообщении бывают и лишние), 1 — только общее слово («маркет»), 0 — нет
function fdHit(words,name){const W=(words||[]).map(w=>fdTok(w).join("")).filter(Boolean),N=fdTok(name),n=N.join("");if(!W.length||!n)return 0;const j=W.join("");
  const eq=w=>N.includes(w)||w.length>=4&&n.includes(w)||n.length>=5&&w.includes(n);
  if(j===n||(j.length>=4&&n.includes(j)&&!(W.length===1&&FD_GEN.has(j)))||W.every(eq)&&W.some(w=>!FD_GEN.has(w)))return 3;
  if(W.some(w=>!FD_GEN.has(w)&&eq(w)))return 2;return W.some(eq)?1:0}
function fdPick(words,L){let b=2;const R=L.map(x=>[x,fdHit(words,x.n)]);R.forEach(r=>{if(r[1]>b)b=r[1]});return R.filter(r=>r[1]===b).map(r=>r[0])}
function fdLev(a,b){if(Math.abs(a.length-b.length)>3)return 9;let p=[...Array(b.length+1).keys()];for(let i=1;i<=a.length;i++){const c=[i];for(let k=1;k<=b.length;k++)c[k]=Math.min(p[k]+1,c[k-1]+1,p[k-1]+(a[i-1]===b[k-1]?0:1));p=c}return p[b.length]}
// похожие имена: опечатка в 1–2 буквы или совпало только общее слово — не берём сами, а предлагаем
function fdSim(words,L){const W=words.flatMap(w=>fdTok(w)),j=W.join("");return L.map(x=>{const N=fdTok(x.n);let d=j.length>4?fdLev(j,N.join("")):9;W.forEach(w=>{if(w.length>=5&&!FD_GEN.has(w))N.forEach(n=>{if(n.length>=5)d=Math.min(d,fdLev(w,n))})});
    return {x,d:d<=2?d:fdHit(words,x.n)===1?3:9}}).filter(q=>q.d<9).sort((a,b)=>a.d-b.d).map(q=>q.x.n).filter((n,i,A)=>A.indexOf(n)===i).slice(0,4)}
/* --- список имён --- */
async function fdWalkE(en,path,say){if(en.isFile){if(FEXT.test(en.name)&&!/^~\$/.test(en.name))FD.files.push({rel:path+en.name,name:en.name,get:()=>new Promise((a,b)=>en.file(a,b))});if(++FD.seen%200===0)say();return}
  const rd=en.createReader();let b;do{b=await new Promise((a,c)=>rd.readEntries(a,c));await Promise.all(b.map(e=>fdWalkE(e,path+en.name+"/",say).catch(()=>{FD.bad++})))}while(b.length)}
async function fdWalkH(h,path,say){for await(const [n,e] of h.entries()){if(e.kind==="file"){if(FEXT.test(n)&&!/^~\$/.test(n))FD.files.push({rel:path+n,name:n,get:()=>e.getFile()});if(++FD.seen%200===0)say()}else{try{await fdWalkH(e,path+n+"/",say)}catch(_){FD.bad++}}}}
function fdReset(src){FD.files=[];FD.seen=0;FD.bad=0;FD.src=src;FD.cache=new Map();FD.note=""}
/* --- 1.9.140: память папок. «Отгрузки» — sfroot (общая), папки поставщиков — sffold [{n,h,at}]; доступ даёт Chrome, содержимое каждый раз читается заново --- */
async function fdMemLoad(){try{FD.root=(await idb(s=>s.get("sfroot")))||null}catch(_){FD.root=null}try{FD.mem=(await idb(s=>s.get("sffold")))||[]}catch(_){FD.mem=[]}}
const fdMemSave=()=>idb(s=>s.put(FD.mem,"sffold"));
async function fdKeep(h){if(/отгруз/i.test(h.name)){if(FD.root&&FD.root.name!==h.name&&!/отгруз/i.test(FD.root.name))await fdKeepS(FD.root);FD.root=h;await idb(s=>s.put(h,"sfroot"))}else await fdKeepS(h)}
async function fdKeepS(h){const same=[];for(const m of FD.mem){let e=m.n===h.name;try{e=await m.h.isSameEntry(h)}catch(_){}if(!e&&m.n!==h.name)same.push(m)}FD.mem=same.concat({n:h.name,h,at:Date.now()});await fdMemSave()}
const fdAls=()=>{try{return JSON.parse(localStorage.getItem("vs_fold_alias")||"{}")}catch(_){return {}}},fdAKey=w=>w.flatMap(fdTok).join(" ");
const fdAlsSet=(w,n)=>{const a=fdAls();if(fdAKey(w))a[fdAKey(w)]=n;try{localStorage.setItem("vs_fold_alias",JSON.stringify(a))}catch(_){}};
async function fdPerm(h){try{if(!h.queryPermission||await h.queryPermission({mode:"read"})==="granted")return true;return await h.requestPermission({mode:"read"})==="granted"}catch(_){return false}}
function fdMemPaint(){const b=$("#fdm");if(!b)return;const go=$("#fdgo");if(go)go.style.display=FD.root||FD.mem.length||FD.loose.length?"":"none";
  const pk=$("#fdpk");if(pk)pk.textContent=FD.root?"📁 Другая общая папка":"📁 Один раз выбрать общую папку «Отгрузки»";const LS=[...new Set(FD.loose.map(x=>x.rel.split("/")[0]))];
  b.innerHTML=(FD.root?`<div>📁 Общая папка: <b>${esc(FD.root.name)}</b>${/отгруз/i.test(FD.root.name)?"":` <span class="muted">— если это папка одного поставщика, выберите общую «Отгрузки»</span>`}</div>`:"")
   +(FD.mem.length?`<details${FD.mem.length<7?" open":""}><summary>📂 Запомнил папки поставщиков: ${FD.mem.length}</summary><div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px">${FD.mem.map((m,i)=>`<span class="pill b" style="font-size:14px">${esc(m.n)} <button class="btn sm" data-mx="${i}" aria-label="Забыть папку ${esc(m.n)}" style="min-height:0;padding:0 6px">✕</button></span>`).join("")}</div></details>`:"")
   +(LS.length?`<div class="muted">До закрытия страницы: ${esc(LS.join(", "))} <button class="btn sm" id="fdlx">Очистить</button></div>`:"");
  b.querySelectorAll("[data-mx]").forEach(e=>e.onclick=()=>act(e,async()=>{FD.mem.splice(+e.dataset.mx,1);await fdMemSave();fdMemPaint()}));const x=$("#fdlx");if(x)x.onclick=()=>{FD.loose=[];fdMemPaint()}}
const fdSay=t=>{const s=$("#fdst");if(s)s.textContent=t||""};
/* 1.9.140: откуда читать каждого поставщика: выбранная раньше замена имени → запомненная папка → сама общая папка → папка внутри общей → перетащенное без памяти.
   Чужую папку не берём никогда: у другого может быть УПД с тем же номером. now — имена папок, добавленных этим действием */
async function fdLoad(LT,now){now=now||[];fdReset("");const say=()=>fdSay("Смотрю имена файлов: "+FD.seen),read=new Map(),als=fdAls(),mem=FD.mem.map(m=>({n:m.n,h:m.h})),src=new Set();let D=null,rootErr="";
  const dirs=async()=>{if(D)return D;D=[];if(!FD.root)return D;if(!await fdPerm(FD.root)){rootErr=`Chrome не дал доступ к папке «${FD.root.name}» — нажмите ещё раз и выберите «Разрешить».`;return D}
    try{for await(const [n,e] of FD.root.entries())if(e.kind==="directory")D.push({n,h:e})}catch(e){rootErr=`Папка «${FD.root.name}» не открывается: ${e.name==="NotFoundError"?"её переименовали, удалили или сетевой диск не подключён":e.message}.`}return D};
  const loose=[...new Set(FD.loose.map(x=>x.rel.split("/")[0]))];
  const walk=async(P,L)=>{for(const x of L){if(!read.has(x.n+"|"+(x.in||""))){const at=FD.files.length;
        if(!await fdPerm(x.h)){P.err=`Chrome не дал доступ к папке «${x.n}» — нажмите «Найти и прочитать» ещё раз и выберите «Разрешить».`;continue}
        try{await fdWalkH(x.h,x.n+"/",say)}catch(e){P.err=`Папка «${x.n}» не открывается: ${e.name==="NotFoundError"?"её переименовали, удалили или сетевой диск не подключён":e.message}.`;continue}read.set(x.n+"|"+(x.in||""),FD.files.slice(at))}
      P.files=P.files.concat(read.get(x.n+"|"+(x.in||"")));P.srcs.push(x.n);src.add(x.n)}if(P.files.length)P.err="";P.src=P.srcs.join(", ")};
  const lo=(P,F)=>{P.files=F;P.srcs=[...new Set(F.map(x=>x.rel.split("/")[0]))];P.src=P.srcs.join(", ");P.srcs.forEach(n=>src.add(n));if(!P.lo){F.forEach(x=>{if(!FD.files.includes(x))FD.files.push(x)});P.lo=1}};
  const looseFor=P=>{const a=als[fdAKey(P.words)],F=FD.loose.filter(x=>x.rel.split("/").slice(0,-1).some(d=>d===a||fdHit(P.words,d)>1));return F};
  for(const P of LT){P.files=[];P.srcs=[];P.src="";P.err="";P.sim=[];const a=als[fdAKey(P.words)],one=LT.length===1;
    if(now.loose){const F=looseFor(P);if(F.length){lo(P,F);continue}if(one){lo(P,FD.loose.filter(x=>now.includes(x.rel.split("/")[0])));continue}}
    if(P.words.length){
      let M=a?mem.filter(m=>m.n===a):[];if(!M.length)M=fdPick(P.words,mem);
      if(!M.length&&one&&now.length){M=mem.filter(m=>now.includes(m.n));if(M.length===1)fdAlsSet(P.words,M[0].n)}   /* один поставщик и только что показали папку — это она, даже если имя другое */
      if(!M.length&&FD.root&&(FD.root.name===a||fdHit(P.words,FD.root.name)>1))M=[{n:FD.root.name,h:FD.root}];
      if(!M.length){const R=(await dirs()).map(x=>({n:x.n,h:x.h,in:"root"}));M=a?R.filter(m=>m.n===a):[];if(!M.length)M=fdPick(P.words,R)}
      if(!M.length&&mem.length){for(const m of mem.filter(m=>now.includes(m.n))){try{const S=[];for await(const [n,e] of m.h.entries())if(e.kind==="directory")S.push({n,h:e,in:m.n});M=M.concat(fdPick(P.words,S))}catch(_){}}}
      const short=P.words.every(w=>fdTok(w).join("").length<3);if(short&&M.length>1){P.sim=M.slice(0,6).map(m=>m.n);P.err=`Имя «${P.words.join(" ")}» слишком короткое — подходит несколько папок. Выберите нужную.`;continue}
      if(M.length){await walk(P,M);continue}
      const F=looseFor(P);if(F.length){lo(P,F);continue}
      if(one&&FD.root&&!(await dirs()).length&&!rootErr){await walk(P,[{n:FD.root.name,h:FD.root}]);continue}   /* в выбранной папке нет подпапок — просто файлы */
      P.sim=fdSim(P.words,[...mem,...(D||[]),...loose.map(n=>({n}))]);
      P.err=rootErr||(FD.root?`В папке «${FD.root.name}» нет папки поставщика «${P.words.join(" ")}».`:`Не знаю, где папка поставщика «${P.words.join(" ")}».`)+(P.sim.length?" Может быть, одна из этих?":"");continue}
    if(one&&now.length&&mem.some(m=>now.includes(m.n))){await walk(P,mem.filter(m=>now.includes(m.n)));continue}
    if(one&&FD.root&&!now.length){const R=await dirs();if(!rootErr&&(!R.length||R.filter(x=>/^\D{0,14}\d/.test(x.n)).length>R.length/2)){await walk(P,[{n:FD.root.name,h:FD.root}]);continue}}
    P.err="Напишите перед номером имя поставщика — ищу только в его папке."}
  fdSay("");
  if(LT.length&&LT.every(P=>P.err&&!P.sim.length)){const no=!FD.root&&!FD.mem.length&&!FD.loose.length;
    throw new Error(LT.length===1?LT[0].err:no?"Сначала выберите общую папку «Отгрузки» или перетащите папки поставщиков.":rootErr||`Ни для одного из ${LT.length} поставщиков нет папки.`+(FD.root?` Общая папка сейчас — «${FD.root.name}».`:"")+" Выберите общую папку «Отгрузки», где лежат папки всех поставщиков.")}
  FD.src=[...src].join(", ")}
// один поставщик заново: выбрали похожую папку или показали свою
async function fdAgain(P,name,h){if(h)await fdKeepS(h);fdAlsSet(P.words,name);if(FD.busy)throw new Error("Ещё читаю список — дождитесь конца.");const old=FD.files,sn=FD.seen,sr=FD.src,ca=FD.cache;await fdLoad([P]);FD.cache=ca;FD.files=old.concat(FD.files.filter(x=>!old.includes(x)));FD.seen+=sn;FD.src=[sr,FD.src].filter(Boolean).join(", ");fdMemPaint();
  await fdReadAll(FD.rows.filter(g=>g.lot===P))}
/* --- чтение: скрытая страница «УПД → ЖВК» --- */
let fdFr=null;
function fdReader(){return fdFr=fdFr||new Promise((ok,no)=>{const f=document.createElement("iframe");f.src="/zhvk.html?fold=1";f.style.display="none";f.title="Чтение УПД";f.onload=()=>f.contentWindow.ZH?ok(f.contentWindow):(fdFr=null,no(new Error("Читатель файлов не загрузился — обновите страницу.")));document.body.appendChild(f)})}
async function fdRead(x,kind){const k=kind+"|"+x.rel;if(FD.cache.has(k))return FD.cache.get(k);
  const p=(async()=>{const w=await fdReader(),f=await x.get(),xl=/\.xls[xm]?$/i.test(x.name);fdSay("Читаю «"+x.name+"»…");
    if(kind==="upd"){if(xl)return w.readUpdXlsx(await w.openBook(f,fdSay));const d=await w.readUpdPdf(f);return d.spec?{isSpec:1,items:[],no:"",warn:[]}:d}
    if(!xl&&!/\.pdf$/i.test(x.name))throw new Error("спецификация-фото не читается");
    if(xl){const s=await w.readSpec(await w.openBook(f,fdSay));if(!s.rows.length)throw new Error("нет таблицы спецификации");return s}return (await w.readUpdPdf(f,"spec")).spec})();
  FD.cache.set(k,p);p.catch(()=>FD.cache.delete(k));return p}
const fdExt=n=>/\.xls[xm]?$/i.test(n)?0:/\.pdf$/i.test(n)?1:2;
// кандидаты: номер в имени файла важнее, чем в имени папки; Excel читается точнее PDF; сертификаты и ТТН — в конец
function fdCands(no,kind,files){const rx=fdRx(no);if(!rx)return [];const R=[];
  (files||FD.files).forEach(x=>{const inN=rx.test(fdLat(x.name)),dir=x.rel.split("/").slice(0,-1),inD=!inN&&dir.some(d=>rx.test(fdLat(d)));if(!inN&&!inD)return;const n=x.name.toLowerCase();
    const isU=/упд|upd|торг|счет-?\s?фактур|счёт-?\s?фактур|накладн/.test(n),isS=/спец|spec/.test(n),junk=/сертиф|паспорт|декларац|качеств|ттн|транспортн|доверен|протокол|письмо/.test(n);
    let s=(inN?100:20)+(junk?-90:0)-fdExt(x.name)*3;if(kind==="upd")s+=isU?30:isS?-60:0;else s+=isS?40:isU?-70:0;R.push({x,s,inN})});
  return R.sort((a,b)=>b.s-a.s||a.x.rel.length-b.x.rel.length)}
const fdNoOk=(a,b)=>{const x=fdKey(a),y=fdKey(b);return !!x&&!!y&&(x===y||(y.length>=4&&/^\d+$/.test(y)&&x.endsWith(y)&&!/\d/.test(x[x.length-y.length-1]||"")||fdRx(b)&&/[^0-9A-ZА-Яа-я]/.test(String(a))&&fdRx(b).test(fdLat(a))))};
/* 1.9.139: что говорит путь: «ТехноСонус/266 от 27.10.2026 …/отгрузка/9010.pdf» → поставщик и № спецификации (если в самом УПД не прочитались) */
function fdPath(x,words,srcs){const d=x.rel.split("/").slice(0,-1);let k=d.findIndex(n=>(srcs||[]).includes(n)||fdHit(words,n)>1);const sup=k>=0?d[k]:d.length&&!/отгруз|\d{1,2}\.\d{1,2}\.\d{2,4}|^\D{0,3}\d+\D{0,3}$/i.test(d[0])?d[k=0]:"";
  for(const n of d.slice(k+1)){const m=n.match(/^\s*(?:спец\S*\s*)?№?\s*(\d[\dA-Za-zА-Яа-я\-_]*)\s*от\s*(\d{1,2})\.(\d{1,2})(?:\.(\d{2,4}))?/i)||n.match(/^\s*(?:спец\S*\s*)?№?\s*(\d{1,6})\s*$/i);if(m)return {sup,spec:m[1],dir:n}}return {sup,spec:"",dir:""}}
async function fdFind(g){g.st="busy";g.msg="";fdPaint();const C=fdCands(g.no,"upd",g.lot.files),miss=[];g.doc=null;g.file=null;
  for(const c of C.slice(0,8)){try{const d=await fdRead(c.x,"upd");if(d.isSpec)continue;if(!d.items.length){miss.push([c.x,"позиции не прочитались"]);continue}
      if(fdNoOk(d.no,g.no)){g.doc=Object.assign({},d);g.file=c.x;break}miss.push([c.x,"внутри УПД № "+(d.no||"не прочитан"),d])}catch(e){miss.push([c.x,e.message])}}
  g.other=C.filter(c=>c.inN&&c.x!==g.file&&c.s>0).map(c=>c.x).slice(0,6);g.miss=miss;
  if(!g.doc){g.st="none";fdPaint();return}await fdSpec(g)}
async function fdSpec(g){const pi=g.file&&g.file.rel.includes("/")?fdPath(g.file,g.lot&&g.lot.words,g.lot&&g.lot.srcs):{sup:"",spec:"",dir:""};g.from=[];
  if(!g.doc.seller&&pi.sup){g.doc.seller=pi.sup;g.from.push("поставщик")}if(!g.doc.specNo&&pi.spec){g.doc.specNo=pi.spec;g.from.push("спецификация № "+pi.spec)}
  const no=g.doc.specNo;g.spec=null;g.sfile=null;g.sw="";g.st="spec";fdPaint();
  if(no){const M=[];for(const c of fdCands(no,"spec",g.lot&&g.lot.files).filter(c=>c.x!==g.file&&c.s>-40).slice(0,10)){try{const s=await fdRead(c.x,"spec");if(s.no?fdNoOk(s.no,no):true){g.spec=s;g.sfile=c.x;if(!s.no){s.no=no;g.sw="номер внутри спецификации не прочитан — взята по имени"}break}}catch(e){M.push(c.x.name+": "+e.message)}}
    if(!g.spec)g.sw=`Спецификацию № ${no} в папке не нашёл${M.length?" ("+M.slice(0,2).join("; ")+")":""}. Можно принять без неё или выбрать файл.`;
    // УПД лежит в папке другой спецификации?
    const rx=fdRx(no),dir=g.file.rel.split("/").slice(1,-1);if(rx&&dir.length&&/\d/.test(dir[0])&&(/спец|spec|^\D{0,3}\d+\D{0,3}$/i.test(dir[0])||pi.dir===dir[0])&&!dir.some(d=>rx.test(fdLat(d))))g.dw=`УПД лежит в папке «${dir[0]}», а внутри написано: спецификация № ${no}`;else g.dw=""}
  else g.sw="В УПД не прочитан номер спецификации — выберите файл спецификации или примите без сверки.";
  await fdCmp(g);await fdWatch(g);try{const s=await api("POST","/api/vs/updday/status",{upds:[g.doc.no||g.no]});g.was=s[g.doc.no||g.no]||null}catch(_){}
  g.st="ok";fdPaint()}
/* --- сверка --- */
const fdU=u=>String(u||"").toLowerCase().replace(/[.\s]/g,"").replace(/^(штука|штук)$/,"шт").replace(/²/,"2").replace(/³/,"3").replace(/^упаковка$|^упак$|^уп$/,"упак").replace(/^(метр|пм|погм|мп)$/,"м").replace(/^(комплект|компл|к-т)$/,"компл");
// 1.9.139: шифры материалов этого УПД ↔ мой список; нашёл — жёлтая плашка, сообщение и 🔔
async function fdWatch(g){g.hits=[];const o=(g.cmp||[]).filter(x=>x.sh&&x.sh.length);if(!o.length||!FD.watch||!FD.watch.items.length)return;
  try{const r=await api("POST","/api/vs/watch/check",{upd:g.doc.no||g.no,supplier:g.doc.seller||"",spec:g.doc.specNo||(g.spec&&g.spec.no)||"",rows:o.map(x=>({material:x.it.name,qty:x.it.qty,unit:x.it.unit,shifrs:x.sh}))});
    g.hits=r.hits.map(h=>({o:o[h.i],watch:h.watch,shifr:h.shifr}));if(r.fresh){toast("🔔 Найден ваш шифр: "+[...new Set(r.hits.flatMap(h=>h.watch))].join(", ")+" — УПД № "+(g.doc.no||g.no),"ok");ntfLoad()}}
  catch(e){g.hits=[];g.werr="Шифры не сверены: "+e.message}}
async function fdWatchLoad(){try{FD.watch=await api("GET","/api/vs/watch")}catch(_){FD.watch=FD.watch||{items:[],hits:[]}}}
async function fdWatchSave(items){FD.watch=await api("POST","/api/vs/watch",{items});fdWatchPaint();for(const g of FD.rows)if(g.st==="ok"&&g.cmp)await fdWatch(g);fdPaint()}
function fdWatchPaint(){const b=$("#fdw");if(!b)return;const W=(FD.watch&&FD.watch.items)||[],H=(FD.watch&&FD.watch.hits)||[],op=b.querySelector("details");
  b.innerHTML=`<details${(op?op.open:!W.length)?" open":""}><summary><b>⚙ Следить за шифрами: ${W.length?W.length:"не выбрано"}</b>${W.length?` <span class="muted">${esc(W.slice(0,3).join(" · "))}${W.length>3?" …":""}</span>`:""}</summary>
    <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:8px">${W.map((w,i)=>`<span class="pill b" style="font-size:14px">${esc(w)} <button class="btn sm" data-wx="${i}" aria-label="Убрать ${esc(w)}" style="min-height:0;padding:0 6px">✕</button></span>`).join("")}</div>
    <div class="row" style="gap:6px;margin-top:8px"><input id="fdwi" placeholder="Например: А2-ВК или ВС.24.П1-ОВ-01" aria-label="Шифр объекта или его часть" style="flex:1 1 200px"><button class="btn" id="fdwa">＋ Добавить</button></div>
    <div class="muted" style="margin-top:4px">Можно часть шифра, несколько — через запятую. Список только ваш. Шифр берётся из спецификации: нет её — нет и проверки.</div>
    ${H.length?`<details style="margin-top:6px"><summary class="muted">Найдено за 7 дней: ${H.length}</summary>${H.slice(0,30).map(h=>`<div style="padding:5px 0;border-top:1px dashed var(--line)"><b>${esc(h.watch)}</b> · УПД № ${esc(h.upd)} · ${esc(h.supplier)}<br><small>${esc(h.material)} — ${fmtQ(h.qty)} ${esc(h.unit)}</small></div>`).join("")}</details>`:""}</details>`;
  b.querySelectorAll("[data-wx]").forEach(e=>e.onclick=()=>act(e,()=>fdWatchSave(W.filter((_,i)=>i!==+e.dataset.wx))));
  const add=()=>act($("#fdwa"),async()=>{const v=$("#fdwi").value.split(/[,;\n]+/).map(x=>x.trim()).filter(Boolean);if(!v.length){$("#fdwi").focus();throw new Error("Напишите шифр или его часть.")}if(v.some(x=>x.replace(/[^0-9A-Za-zА-Яа-я]/g,"").length<2))throw new Error("Слишком коротко — нужно хотя бы 2 знака.");await fdWatchSave(W.concat(v));$("#fdwi")&&$("#fdwi").focus()});
  $("#fdwa").onclick=add;$("#fdwi").onkeydown=e=>{if(e.key==="Enter"){e.preventDefault();add()}}}
async function fdCmp(g){g.cmp=g.doc.items.map(it=>({it,k:"",t:""}));if(!g.spec)return;const w=await fdReader(),Z=w.ZH;
  let P=[];if(g.doc.specNo)try{P=(await api("GET","/api/vs/fold/prev?spec="+encodeURIComponent(g.doc.specNo)+"&upd="+encodeURIComponent(g.doc.no||g.no)+"&supplier="+encodeURIComponent(g.doc.seller||""))).items}catch(_){}
  Z.ST.vk=null;Z.ST.docs=[g.doc];Z.ST.specs=[g.spec];Z.ST.rows=[];Z.match();const R=Z.ST.rows,sum=new Map();
  R.forEach((x,i)=>{const c=x.C[x.pick],G=x.grp||[];const o=g.cmp[i]={it:x.it,k:"",t:""};if(!c||x.st==="none"){o.k="r";o.t="нет в спецификации";return}
    o.sh=[...new Set(G.map(r=>String(r.shifr||"").trim()).filter(Boolean))];o.sn=c.r.name2||c.r.name;o.sq=Math.round(G.reduce((a,r)=>a+(Number(r.qty)||0),0)*1000)/1000;o.su=c.r.unit||"";
    const key=G.map(r=>g.spec.rows.indexOf(r)).join(",");const T=Z.toks(x.it.name),pr=P.filter(p=>fdU(p.unit)===fdU(x.it.unit)&&Z.sim(T,Z.toks(p.name))>=0.8).reduce((a,p)=>a+p.qty,0);
    if(!sum.has(key))sum.set(key,pr);sum.set(key,sum.get(key)+x.it.qty);o.pr=pr;const tot=Math.round(sum.get(key)*1000)/1000;
    if(o.su&&x.it.unit&&fdU(o.su)!==fdU(x.it.unit)){o.k="y";o.t=`единицы разные: ${x.it.unit} / ${o.su}`}
    else if(o.sq&&tot>o.sq+1e-6){o.k="r";o.t=`больше на ${fmtQ(tot-o.sq)}`+(pr?` (раньше принято ${fmtQ(pr)})`:"")}
    else if(x.st==="pick"){o.k="y";o.t="похожий — проверьте"}
    else{o.k="g";o.t="есть"+(o.sq?tot<o.sq-1e-6?`, останется ${fmtQ(o.sq-tot)}`:", всё":"")+(pr?` (раньше ${fmtQ(pr)})`:"")}});}
/* --- приёмка: один нажатие человека --- */
async function fdAccept(g){const no=g.doc.no||g.no,j=await api("POST","/api/vs/upd/check",{upd:no,supplier:g.doc.seller||"",steps:true}),rid=j.receipt;g.rid=rid;
  if(j.result==="red"){g.done="⛔ по инструкции приёмка запрещена — откройте приёмку";return}
  if(!j.existing)await api("POST","/api/vs/receipt/upd_items",{receipt:rid,upd_doc:"",date:g.doc.date?g.doc.date.toISOString().slice(0,10):"",items:g.doc.items.map((x,k)=>({no:k+1,name:x.name,unit:x.unit,qty:x.qty}))});
  const bad=(g.cmp||[]).filter(x=>x.k==="r"||x.k==="y"),note=[g.doc.specNo?"Спецификация № "+g.doc.specNo+(g.spec?"":" (не сверена)"):"Без спецификации",bad.length?"Расхождения: "+bad.map(x=>x.it.name.slice(0,50)+" — "+x.t).join("; ").slice(0,300):""].filter(Boolean).join(" · ");
  const w=[];const F=(g.photos||[]).slice();if(!/\.xls/i.test(g.file.name))F.unshift(await g.file.get());
  for(const f of F){try{const fd=new FormData();fd.append("receipt",rid);fd.append("kind",/pdf/i.test(f.type||f.name)||f===F[0]&&!/\.xls/i.test(g.file.name)?"document":"material");fd.append("uploaded_by",S.user.id);fd.append("file",await shrink(f));await api("POST","/api/collections/attachments/records",fd,true)}catch(e){w.push("файл «"+f.name+"» не прикрепился: "+e.message)}}
  const r=await api("POST","/api/vs/updday/fill",{receipt:rid,place:g.place||"",accepted:FD.acc||"",note,qty_doc:g.doc.items.length+" поз. по УПД",pages:[],autocheck:true,complete:true,src:"📂 Приёмка из папки"});
  g.done=/^completed/.test(r.status)?"✅ Принято":"🟡 Приёмка создана, осталась «в работе»";g.dwarn=w.concat(r.warn||[]).concat(g.place?[]:["место не указано"]);try{localStorage.setItem("vs_fold_acc",FD.acc||"")}catch(_){}}
/* --- экран --- */
function fdPaint(){const b=$("#fdl");if(!b)return;const cur=document.activeElement,cid=b.contains(cur)?cur.dataset.fp:null,pos=cid!=null?cur.selectionStart:0;
  const nR=FD.rows.length,nD=FD.rows.filter(g=>g.st==="ok"||g.st==="none").length,nB=FD.rows.filter(g=>g.st==="none"&&!g.lot.err).length,nP=new Set(FD.rows.filter(g=>g.lot.err).map(g=>g.lot)).size,nH=FD.rows.reduce((a,g)=>a+(g.hits||[]).length,0),nN=FD.watch&&FD.watch.items.length?FD.rows.filter(g=>g.st==="ok"&&!g.spec).length:0;
  b.innerHTML=(nR>1?`<div class="card" id="fdsum"><b>${FD.busy?"Просмотрено":"Прочитано"} ${FD.busy?nD:FD.rows.filter(g=>g.st==="ok").length} из ${nR} УПД</b>${nP?` · <span class="pill r">нет папки: ${nP}</span>`:""}${nB?` · <span class="pill r">не найдено ${nB}</span>`:""}${nH?` · <span class="pill b">🔔 мои шифры: ${nH}</span>`:""}${nN?` · <span class="pill y">шифры не проверены: ${nN}</span>`:""}
    ${FD.rows.map((g,i)=>`<div style="padding:4px 0;border-top:1px dashed var(--line);margin-top:4px"><a href="#" data-fj="${i}">${esc(g.lot.src||g.lot.words.join(" ")||"—")} · ${esc(g.no)}</a> <span class="muted">${g.done?esc(g.done):g.st==="ok"?"✓ прочитан"+(g.hits&&g.hits.length?" · 🔔":""):g.st==="none"?(g.lot.err?"⚠ нет папки поставщика":"⚠ не найден"):g.st==="wait"?"в очереди":"⏳ читаю…"}</span></div>`).join("")}</div>`:"")
   +FD.rows.map((g,i)=>{const d=g.doc,sn=nR>1?` <span class="muted">· ${esc(g.lot.words.join(" ")||g.lot.src)}</span>`:"";const pick=(k,t)=>`<label class="btn sm">${t}<input type="file" data-ff="${i}:${k}" accept="${k==="upd"?".pdf,.xls,.xlsx,.xlsm,image/*":".pdf,.xls,.xlsx,.xlsm"}" hidden></label>`;
    if(g.st==="busy"||g.st==="spec"||g.st==="wait")return `<div class="card" data-fg="${i}"><b>УПД № ${esc(g.no)}</b>${sn} <span class="muted">⏳ ${g.st==="wait"?"в очереди":g.st==="spec"?"ищу спецификацию № "+esc(d.specNo||"?"):"ищу и читаю…"}</span></div>`;
    if(g.st==="none"&&g.lot.err){const f=FD.rows.findIndex(h=>h.lot===g.lot);if(f!==i)return `<div data-fg="${i}"></div>`;   /* одна карточка на поставщика */
      return `<div class="card" data-fg="${i}"><b>${esc(g.lot.words.join(" ")||"Без имени")}</b> <span class="muted">· УПД ${esc(g.lot.nos.join(", "))}</span><div class="fd-y">${esc(g.lot.err)}</div>
      <div class="row" style="gap:6px;margin-top:8px;flex-wrap:wrap">${g.lot.sim.map((n,k)=>`<button class="btn" data-fs="${i}:${k}">📂 ${esc(n)}</button>`).join("")}${window.showDirectoryPicker&&g.lot.words.length?`<button class="btn sm" data-fk="${i}">Показать папку</button>`:""}${pick("upd","📷 Файл или фото УПД № "+esc(g.no))}</div></div>`}
    if(g.st==="none")return `<div class="card" data-fg="${i}"><b>УПД № ${esc(g.no)}</b>${sn}<div class="fd-y">${`Не нашёл УПД с этим номером среди ${g.lot.files.length} файлов папки «${esc(g.lot.src)}».`}${g.miss.length?`<br>Похожие файлы:`:""}</div>
      ${g.miss.slice(0,5).map((m,k)=>`<div style="padding:6px 0"><b>${esc(m[0].name)}</b> <span class="muted">— ${esc(m[1])}</span> ${m[2]?`<button class="btn sm" data-fu="${i}:${k}">Взять этот</button>`:""}</div>`).join("")}
      ${g.fresh?`<div style="margin-top:6px"><b>Самые новые файлы папки:</b>${g.fresh.map((x,k)=>`<div style="padding:4px 0">${esc(x.rel.split("/").slice(1).join(" / "))} <button class="btn sm" data-fn="${i}:${k}">Прочитать</button></div>`).join("")}</div>`:""}
      <div class="row" style="gap:6px;margin-top:8px;flex-wrap:wrap"><button class="btn sm" data-fr="${i}">🕒 Показать самые новые файлы</button>${pick("upd","📷 Файл или фото УПД")}</div></div>`;
    const cnt=k=>(g.cmp||[]).filter(x=>x.k===k).length;
    return `<div class="card" data-fg="${i}"><div><b style="font-size:17px">УПД № ${esc(d.no||g.no)}</b>${d.date?" от "+dmy(d.date.toISOString().slice(0,10)):""} · ${esc(d.seller||"поставщик не прочитан")} ${g.done?`<b>${esc(g.done)}</b>`:g.was?`<span class="pill g">уже есть в приёмке${/^completed/.test(g.was.status)?" — принят":""}</span>`:""}</div>
     <div class="muted">✓ ${esc(g.file.rel)}<br>${g.spec?`✓ Спецификация № ${esc(g.spec.no||"?")}: ${esc(g.sfile.rel)}`:""}</div>
     ${(g.hits||[]).map(h=>`<div class="fd-y"><b>🔔 Найден ваш шифр: ${esc(h.watch.join(", "))}</b><br>${esc(h.o.it.name)} — ${fmtQ(h.o.it.qty)} ${esc(h.o.it.unit)}<br><small>${esc(h.shifr)}</small></div>`).join("")}
     ${g.from&&g.from.length?`<div class="muted">ℹ Взято из имени папки: ${esc(g.from.join(", "))} — в УПД не прочиталось</div>`:""}
     ${d.warn.concat(g.dw||[],g.sw||[],g.werr||[],FD.watch&&FD.watch.items.length&&!g.spec?"Мои шифры здесь НЕ проверены — нет спецификации.":[]).filter(Boolean).map(t=>`<div class="fd-y">⚠ ${esc(t)}</div>`).join("")}
     ${g.spec?`<div class="${cnt("r")?"fd-r":cnt("y")?"fd-y":"fd-g"}"><b>${cnt("r")+cnt("y")?`Проверьте: ${cnt("r")+cnt("y")} из ${g.cmp.length} поз.`:`УПД сходится со спецификацией: ${g.cmp.length} поз.`}</b></div>`:""}
     <div style="overflow-x:auto"><table class="t" style="width:100%;margin-top:8px;font-size:14px"><tr><th style="text-align:left">Материал</th><th>УПД</th><th>Спец.</th><th></th></tr>${(g.cmp||[]).map(o=>`<tr><td>${esc(o.it.name)}${o.sh&&o.sh.length?`<br><small class="muted">${esc(o.sh.join(", "))}</small>`:""}${o.sn&&o.k==="y"?`<br><small class="muted">в спец.: ${esc(o.sn)}</small>`:""}</td><td style="white-space:nowrap">${fmtQ(o.it.qty)} ${esc(o.it.unit)}</td><td style="white-space:nowrap">${o.sq?fmtQ(o.sq)+" "+esc(o.su):"—"}</td><td>${o.t?`<span class="${o.k==="g"?"fd-g":o.k==="r"?"fd-r":"fd-y"}" style="display:inline-block;margin:0;padding:3px 8px">${esc(o.t)}</span>`:""}</td></tr>`).join("")}</table></div>
     ${g.other&&g.other.length?`<details style="margin-top:6px"><summary class="muted">Ещё файлы с этим номером: ${g.other.length}</summary>${g.other.map((x,k)=>`<div style="padding:4px 0">${esc(x.rel)} <button class="btn sm" data-fo="${i}:${k}">Взять этот</button></div>`).join("")}</details>`:""}
     ${g.done?`${(g.dwarn||[]).map(t=>`<div class="fd-y">⚠ ${esc(t)}</div>`).join("")}<div style="margin-top:8px"><a class="btn sm" href="#/receipt/${esc(g.rid)}">Открыть приёмку</a></div>`:`<div class="row" style="gap:6px;margin-top:10px;flex-wrap:wrap;align-items:flex-end"><label style="flex:1 1 200px">Где лежит<input data-fp="${i}" value="${esc(g.place||"")}" placeholder="1/2 Ангар"></label>
      <label class="btn">📷 Фото груза${(g.photos||[]).length?": "+g.photos.length:""}<input type="file" data-ff="${i}:photo" accept="image/*" multiple hidden></label>${g.spec?"":pick("spec","📄 Файл спецификации")}
      <button class="btn p" data-fa="${i}" style="flex:1 1 160px">✅ Принять</button></div><div class="muted" style="margin-top:4px">Программа сверила бумаги. Товар на машине проверяете вы.</div>`}</div>`}).join("");
  b.querySelectorAll("[data-fp]").forEach(e=>e.oninput=()=>{FD.rows[+e.dataset.fp].place=e.value});if(cid!=null){const e=b.querySelector(`[data-fp="${cid}"]`);if(e){e.focus();try{e.setSelectionRange(pos,pos)}catch(_){}}}
  b.querySelectorAll("[data-fj]").forEach(e=>e.onclick=v=>{v.preventDefault();const c=b.querySelector(`[data-fg="${e.dataset.fj}"]`);if(c)c.scrollIntoView({behavior:"smooth",block:"start"})});
  const two=s=>s.split(":").map((x,k)=>k?x:+x);
  b.querySelectorAll("[data-fa]").forEach(e=>e.onclick=()=>act(e,async()=>{const g=FD.rows[+e.dataset.fa];if(g.was&&/^completed/.test(g.was.status)&&!confirm("УПД № "+(g.doc.no||g.no)+" уже принят. Принять ещё раз?"))return;await fdAccept(g);
    for(const h of FD.rows)if(h!==g&&!h.done&&h.doc&&h.spec&&h.doc.specNo===g.doc.specNo)await fdCmp(h);fdPaint();toast(g.done,"ok")}));
  const use=(e,g,x,force)=>act(e,async()=>{const d=await fdRead(x,"upd");if(!d.items.length)throw new Error("В «"+x.name+"» позиции не прочитались.");g.doc=Object.assign({},d,{no:force&&!d.no?g.no:d.no});g.file=x;g.other=[];await fdSpec(g);fdSay("")});
  b.querySelectorAll("[data-fu]").forEach(e=>e.onclick=()=>{const [i,k]=two(e.dataset.fu),g=FD.rows[i];use(e,g,g.miss[+k][0],1)});
  b.querySelectorAll("[data-fo]").forEach(e=>e.onclick=()=>{const [i,k]=two(e.dataset.fo),g=FD.rows[i];use(e,g,g.other[+k])});
  b.querySelectorAll("[data-fs]").forEach(e=>e.onclick=()=>act(e,async()=>{const [i,k]=two(e.dataset.fs),P=FD.rows[i].lot;await fdAgain(P,P.sim[+k])}));
  b.querySelectorAll("[data-fk]").forEach(e=>e.onclick=()=>act(e,async()=>{const P=FD.rows[+e.dataset.fk].lot,h=await showDirectoryPicker({id:"vs_suppliers",mode:"read"});await fdAgain(P,h.name,h)}));
  b.querySelectorAll("[data-fn]").forEach(e=>e.onclick=()=>{const [i,k]=two(e.dataset.fn),g=FD.rows[i];use(e,g,g.fresh[+k],1)});
  b.querySelectorAll("[data-fr]").forEach(e=>e.onclick=()=>act(e,async()=>{const g=FD.rows[+e.dataset.fr],L=[];for(const x of g.lot.files.slice(0,3000)){if(/сертиф|паспорт|декларац/i.test(x.name))continue;try{L.push([x,(await x.get()).lastModified])}catch(_){}if(L.length%100===0)fdSay("Смотрю даты: "+L.length)}
    g.fresh=L.sort((a,c)=>c[1]-a[1]).slice(0,10).map(z=>z[0]);fdSay("");if(!g.fresh.length)throw new Error("В папке нет PDF, Excel и фото.");fdPaint()}));
  b.querySelectorAll("[data-ff]").forEach(e=>e.onchange=async()=>{const [i,k]=two(e.dataset.ff),g=FD.rows[i],F=[...e.files];e.value="";if(!F.length)return;if(k==="photo"){g.photos=(g.photos||[]).concat(F);fdPaint();return}
    const x={rel:F[0].name,name:F[0].name,get:async()=>F[0]};try{if(k==="spec"){g.spec=await fdRead(x,"spec");g.sfile=x;g.sw="";const a=g.doc.specNo;if(a&&g.spec.no&&!fdNoOk(g.spec.no,a))g.sw=`В УПД указана спецификация № ${a}, а файл — № ${g.spec.no}`;await fdCmp(g);await fdWatch(g)}
      else{const d=await fdRead(x,"upd");if(!d.items.length)throw new Error("позиции не прочитались — нужна вся страница, резко и прямо");g.doc=Object.assign({},d,{no:d.no||g.no});g.file=x;g.other=[];await fdSpec(g)}}catch(er){toast("«"+x.name+"»: "+er.message,"err")}fdSay("");fdPaint()})}
async function fdRun(LT){FD.rows=LT.flatMap(lot=>lot.nos.map(no=>({no,lot,st:"wait",miss:[]})));await fdReadAll(FD.rows)}
async function fdReadAll(R){FD.busy=1;R.forEach(g=>{g.st="wait";g.miss=[]});fdPaint();
  try{if(!FD.watch)await fdWatchLoad();
    for(const g of R){if(g.lot.err){g.st="none";fdPaint();continue}try{await fdFind(g)}catch(e){if(g.doc){g.st="ok";g.sw=(g.sw||"")+" Сверка не закончена: "+e.message}else{g.st="none";g.miss.push([{name:"Ошибка"},e.message])}fdPaint()}}   /* один не прочитался — остальные идут дальше */
    if(FD.watch.items.length){await fdWatchLoad();fdWatchPaint()}}finally{FD.busy=0;fdPaint();fdSay(FD.files.length?`Папка «${FD.src}»: просмотрено имён — ${FD.seen||FD.files.length}, подходящих документов — ${FD.files.length}, прочитано — ${FD.cache.size}${FD.bad?`; не открылось папок: ${FD.bad}`:""}`:"")}}
async function vFold(){const m=$("#main");if(!FD.acc)try{FD.acc=localStorage.getItem("vs_fold_acc")||""}catch(_){}
  if($("#fdq"))return;   // экран обновился сам — не стирать то, что человек печатает
  await fdMemLoad();if($("#fdq"))return;const pk=!!window.showDirectoryPicker;
  m.innerHTML=`<h1>📂 Приёмка из папки</h1><div class="card"><label><b>1. Поставщики и номера УПД</b><textarea id="fdq" rows="3" placeholder="Техносонус 10310, 10309&#10;Терминал-Строй 253, 39" style="font-size:17px;width:100%">${esc(FD.q)}</textarea></label><div class="muted">Одна строка — один поставщик, строк сколько угодно. Читаю по очереди, эту страницу не закрывайте.</div>
    <div style="margin-top:12px"><b>2. Папка</b> <span class="muted">— файлы остаются у вас, на сервер идут только сами УПД и спецификация в PDF</span></div>
    <div id="fdm" style="margin-top:6px"></div>
    <div class="row" style="gap:6px;margin-top:8px;flex-wrap:wrap"><button class="btn p" id="fdgo" style="display:none">🔎 Найти и прочитать</button>${pk?`<button class="btn" id="fdpk">📁 Один раз выбрать общую папку «Отгрузки»</button>`:""}</div>
    <div class="fdz" id="fdz">${pk?"или перетащите":"Перетащите"} сюда папки поставщиков — можно по одной, можно сразу несколько<br>${pk?`<span class="muted">Папка запоминается: второй раз не нужно</span><br><button class="btn sm" id="fdone" style="margin-top:8px">Выбрать папку одного поставщика</button><input type="file" id="fdin" webkitdirectory multiple hidden>`:`<label class="btn sm" style="margin-top:8px">Выбрать папку<input type="file" id="fdin" webkitdirectory multiple hidden></label>`}</div>
    <label style="display:block;margin-top:10px">Кто принял<input id="fdacc" value="${esc(FD.acc)}" data-sug="keeper"></label>
    <div id="fdst" class="muted" aria-live="polite" style="margin-top:8px"></div></div><div class="card" id="fdw"></div><div id="fdl"></div>`;
  const grow=()=>{const t=$("#fdq");t.rows=Math.min(14,Math.max(3,t.value.split("\n").length+1))};grow();$("#fdq").oninput=e=>{FD.q=e.target.value;grow()};$("#fdacc").oninput=e=>{FD.acc=e.target.value};
  // папку можно добавить и без списка — просто запомнится; список есть — сразу читаем
  const run=(btn,load,quiet)=>act(btn,async()=>{const now=load?await load():[];fdMemPaint();const LT=fdLots(FD.q);
    if(now&&now.length&&(!LT.length||FD.busy)){toast((now.loose?"Папка добавлена: ":"Папка запомнена: ")+now.join(", ")+(LT.length?" — дочитаю список, потом нажмите «Найти и прочитать»":""),"ok");return}
    if(FD.busy)throw new Error("Ещё читаю прошлый список — дождитесь конца.");if(!LT.length){$("#fdq").focus();throw new Error("Сначала напишите поставщика и номер УПД, например: Техносонус 10310, 10309")}
    FD.busy=1;try{await fdLoad(LT,now)}finally{FD.busy=0;fdSay("")}await fdRun(LT)});
  $("#fdq").onkeydown=e=>{if(e.key==="Enter"&&(e.ctrlKey||e.metaKey)){e.preventDefault();$("#fdgo").click()}};$("#fdgo").onclick=e=>run(e.target);
  if(pk){$("#fdpk").onclick=e=>run(e.target,async()=>{const h=await showDirectoryPicker({id:"vs_suppliers",mode:"read"});if(FD.root&&!/отгруз/i.test(FD.root.name)&&FD.root.name!==h.name)await fdKeepS(FD.root);FD.root=h;await idb(s=>s.put(h,"sfroot"));return fdLots(FD.q).length?null:[h.name]});
    $("#fdone").onclick=e=>run(e.target,async()=>{const h=await showDirectoryPicker({id:"vs_supplier1",mode:"read"});await fdKeep(h);return [h.name]})}
  const addLoose=F=>{const T=[...new Set(F.map(x=>x.rel.split("/")[0]))];FD.loose=FD.loose.filter(x=>!T.includes(x.rel.split("/")[0])).concat(F);T.loose=1;return T};
  $("#fdin").onchange=e=>{const F=[...e.target.files];e.target.value="";if(!F.length)return;run($("#fdz"),async()=>addLoose(F.filter(f=>FEXT.test(f.name)&&!/^~\$/.test(f.name)).map(f=>({rel:f.webkitRelativePath||f.name,name:f.name,get:async()=>f}))))};
  const z=$("#fdz");z.ondragover=e=>{e.preventDefault();z.classList.add("on")};z.ondragleave=()=>z.classList.remove("on");
  z.ondrop=e=>{e.preventDefault();z.classList.remove("on");   /* всё взять сразу: после первого ожидания список перетащенного пуст */
    const I=[...e.dataTransfer.items].map(i=>({en:i.webkitGetAsEntry&&i.webkitGetAsEntry(),h:i.getAsFileSystemHandle?i.getAsFileSystemHandle().catch(()=>null):null})).filter(x=>x.en||x.h);if(!I.length)return;
    run(z,async()=>{const now=[],L=[];for(const x of I){const h=await x.h;if(h&&h.kind==="directory"){await fdKeep(h);now.push(h.name)}else if(x.en)L.push(x.en)}
      if(L.length){const was=FD.files,sn=FD.seen;FD.files=[];const say=()=>fdSay("Смотрю имена файлов: "+FD.seen);for(const en of L)await fdWalkE(en,"",say);const F=FD.files;FD.files=was;FD.seen=sn;if(!F.length&&!now.length)throw new Error("Там нет PDF, Excel и фото.");if(F.length){const T=addLoose(F);if(!now.length)return T}}
      if(now.length&&now.every(n=>FD.root&&FD.root.name===n)&&fdLots(FD.q).length)return null;return now})};
  fdMemPaint();  fdPaint();if(!FD.watch)await fdWatchLoad();fdWatchPaint()}
