/* VELESSTROY — часть программы «Карта склада» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
async function mapPhotoFill(items){if(!document.querySelector("[data-mfl]"))return;
  // 1.9.84: сначала флажок по поставщику и № УПД позиции (как проверка акта) — даже если название в заявке другое и флажок поставили раньше заявки
  const WH=await flagWhere(items).catch(()=>items.map(()=>[]));
  /* 1.9.102: не все флажки склада, а только нужные этой заявке — по словам позиций и по УПД (раньше при каждом открытии карточки качались все) */
  const parts=[...new Set(items.map(it=>wfil(qWords(it.material).filter(x=>x.length>=3).slice(0,3).join(" "))).filter(Boolean))].map(x=>"("+x+")");
  const fids=[...new Set([].concat(...WH.map(h=>(h||[]).map(x=>x.flag))).filter(Boolean))];fids.forEach(x=>parts.push(`id="${x}"`));
  if(!parts.length)return;let F;try{F=await all("smap_flags",parts.join("||"),"created")}catch(_){return}
  const byId={};F.forEach(f=>byId[f.id]=f);
  F=F.filter(f=>!f.icon&&(f.photo||[]).length||!f.icon&&f.zone);let ft="";F.sort((a,b)=>(b.old?1:0)-(a.old?1:0));   // 1.9.49: «старый запас» — первым
  for(const [ix,it] of items.entries()){const el=document.querySelector(`[data-mfl="${it.id}"]`);if(!el)continue;const w=qWords(it.material).filter(x=>x.length>=3).slice(0,3).join(" ");
    const U=(WH[ix]||[]).filter(h=>h.why==="УПД"&&byId[h.flag]),UH={};U.forEach(h=>UH[h.flag]=h);
    let L=[...U.map(h=>byId[h.flag]),...(w?F.filter(f=>!UH[f.id]&&wmatch(w,f.search_lc||f.material)):[])];
    const FH=(WH[ix]||[]).find(h=>h.first&&byId[h.flag]);if(FH)L=[byId[FH.flag],...L.filter(f=>f.id!==FH.flag)];   // 1.9.90: партия, которая пришла раньше, — первой
    L=L.slice(0,4);if(!L.length)continue;if(!ft&&L.some(f=>(f.photo||[]).length))ft=await fileToken();
    el.innerHTML=`<div class="card" style="padding:8px;margin-top:6px;background:#f0fdf4"><b>📍 Где грузить</b> <span class="muted">— ${FH?"сначала партия, которая пришла раньше":(U.length?"по УПД позиции, потом ":"")+"сначала старый материал"}</span>${L.map((f,k)=>`<div class="row" style="gap:8px;align-items:center;margin-top:6px;flex-wrap:wrap" ${FH&&f.id===FH.flag?"data-gfirst":""}>
      <span class="pill ${FH&&f.id===FH.flag?"y":UH[f.id]||k===0||f.old?"g":"gr"}">${FH&&f.id===FH.flag?"⬅ ВЫДАТЬ ПЕРВОЙ":UH[f.id]?"📄 ПО УПД":f.old?"🕰 СТАРЫЙ ЗАПАС":k===0?"1 — СТАРЫЙ":k+1}</span><a href="#/map/f=${f.id}" style="flex:1;min-width:150px">${f.no?`<b>🚩 № ${f.no}</b> · `:""}<b>${esc(f.zone||"на карте")}</b> · ${UH[f.id]?(h=>esc(h.m)+(h.q?" — "+esc(h.q)+" "+esc(h.u||""):"")+` <span class="pill g" style="font-size:12px">УПД № ${esc(h.upd)}${h.sup?" · "+esc(h.sup):""}</span>`)(UH[f.id]):(x=>esc(x.m)+(x.q?" — "+esc(x.q)+" "+esc(x.u||""):"")+flUpd(x))(flHit(f,w))}${(f.items||[]).length?` <span class="muted">(+ ещё ${f.items.length} мат.)</span>`:""}<div class="muted">лежит с ${dmy(String(f.created).slice(0,10))}${f.note?" · "+esc(f.note):""}</div></a>
      ${(f.photo||[]).slice(0,3).map(n=>`<a href="/api/files/smap_flags/${f.id}/${encodeURIComponent(n)}?token=${ft}" target="_blank" rel="noopener"><img src="/api/files/smap_flags/${f.id}/${encodeURIComponent(n)}?thumb=240x240&token=${ft}" alt="Где лежит: ${esc(f.material)}" style="width:72px;height:72px;object-fit:cover;border-radius:8px"></a>`).join("")}</div>`).join("")}</div>`}}
const MAP_DEF=[   // 1.9.36: участки — как обведено на спутниковом снимке (Яндекс Карты); названия и границы меняются в режиме «Зоны»
 {n:"Участок 1",t:"open",x:84,y:120,w:180,h:750},{n:"Участок 2",t:"open",x:264,y:120,w:359,h:750},{n:"Участок 3",t:"open",x:623,y:120,w:369,h:750},
 {n:"Участок 4",t:"open",x:992,y:120,w:261,h:750},{n:"Участок 5 — верх",t:"open",x:1253,y:120,w:304,h:140},{n:"Участок 5 — середина",t:"open",x:1253,y:260,w:304,h:222},{n:"Участок 5 — низ",t:"open",x:1253,y:482,w:304,h:388},
 {n:"Ограждение — север",t:"fence",x:80,y:114,w:1481,h:8},{n:"Ограждение — юг",t:"fence",x:80,y:868,w:1481,h:8},{n:"Ограждение — запад",t:"fence",x:78,y:114,w:8,h:762},{n:"Ограждение — восток",t:"fence",x:1553,y:114,w:8,h:762}];
const FLC={red:"#dc2626",blue:"#2563eb",green:"#16a34a",orange:"#ea580c",purple:"#7c3aed",black:"#111827"};
const MIC={gate:["Ворота в ограждении","#7c3aed",'<path d="M3 21V5M21 21V5M5 8h6v11H5zM13 8h6v11h-6zM5 8l6 11M13 19l6-11"/>'],kpp:["КПП (будка охраны)","#0f766e",'<rect x="3" y="9" width="8" height="12"/><path d="M2 9l5-5 5 5"/><rect x="5" y="12" width="4" height="3"/><path d="M11 15h11" stroke-dasharray="2.5 2"/><path d="M21 13v8"/>'],
 hangar:["Ангар","#1d4ed8",'<path d="M2 21v-8a10 8 0 0 1 20 0v8z"/><rect x="9" y="15" width="6" height="6"/>'],
 crane:["Кран","#ca8a04",'<path d="M7 22V4M3 5h18M7 9l4-4M18 5v7M16.5 12h3v2h-3M4 22h7M7 4l-3 1"/>'],
 fork:["Погрузчик (вилочный)","#ea580c",'<rect x="3" y="11" width="10" height="6"/><path d="M5 11V6h5l2 5M15 4v15h6"/><circle cx="6" cy="19" r="2"/><circle cx="11" cy="19" r="2"/>'],
 cont:["Контейнер","#b45309",'<rect x="2" y="7" width="20" height="11"/><path d="M6 9v7M10 9v7M14 9v7M18 9v7"/>'],
 office:["Офис / бытовка","#475569",'<rect x="5" y="3" width="14" height="18"/><path d="M8 6h3v3H8zM13 6h3v3h-3zM8 11h3v3H8zM13 11h3v3h-3zM10 21v-4h4v4"/>']};
const micSvg=(k,sz)=>`<svg width="${sz}" height="${sz}" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${MIC[k][2]}</svg>`;
const micBadge=(k,sz)=>`<span style="display:inline-flex;align-items:center;justify-content:center;width:${sz}px;height:${sz}px;border-radius:50%;background:${MIC[k][1]};border:2px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,.5);flex:none">${micSvg(k,Math.round(sz*.62))}</span>`;
const flIcon=(f,sz)=>f.icon&&MIC[f.icon]?micBadge(f.icon,sz||22):`<span style="color:${FLC[f.color]||FLC.red}">⚑</span>`;
const MEXT_MAX={x:MAPW*3,y:MAPH*3};
function mapNeed(){const G=mapGeo();let l=0,r=0,t=0,b=0;   // сколько поля занято объектами — меньше нельзя
  (MAPS.zones||[]).forEach(z=>{l=Math.max(l,-z.x);t=Math.max(t,-z.y);r=Math.max(r,z.x+z.w-MAPW);b=Math.max(b,z.y+z.h-MAPH)});
  (MAPS.flags||[]).forEach(f=>{const x=f.x*MAPW,y=f.y*MAPH;l=Math.max(l,-x+20);t=Math.max(t,-y+40);r=Math.max(r,x-MAPW+20);b=Math.max(b,y-MAPH+20)});
  return {l:Math.ceil(l),r:Math.ceil(r),t:Math.ceil(t),b:Math.ceil(b)}}
async function mapBgUrl(cfg,ft){const key="/mapbg/"+cfg.id+"/"+cfg.bg,url=`/api/files/smap_cfg/${cfg.id}/${encodeURIComponent(cfg.bg)}?token=${ft}`;
  if(MAPS.bgKey===key&&MAPS.bgObj)return MAPS.bgObj;
  try{const C=await caches.open("vs-map-bg");let r=await C.match(key);
    if(!r){const f=await fetch(url);if(!f.ok)return url;const b=await f.blob();for(const k of await C.keys())await C.delete(k);await C.put(key,new Response(b,{headers:{"Content-Type":b.type||"image/jpeg"}}));r=await C.match(key)}
    const b=await r.blob();if(MAPS.bgObj)URL.revokeObjectURL(MAPS.bgObj);MAPS.bgObj=URL.createObjectURL(b);MAPS.bgKey=key;return MAPS.bgObj}catch(_){return url}}
async function mapLoad(){const c=await api("GET","/api/collections/smap_cfg/records?perPage=1&sort=created").catch(()=>({items:[]}));MAPS.cfg=c.items[0]||null;
  if(!MAPS.dirty)MAPS.zones=JSON.parse(JSON.stringify(MAPS.cfg&&Array.isArray(MAPS.cfg.zones)&&MAPS.cfg.zones.length?MAPS.cfg.zones:MAP_DEF));
  if(MAPS.cfg&&MAPS.cfg.bg_opacity)MAPS.op=MAPS.cfg.bg_opacity;
  if(!MAPS.dirty){const e=MAPS.cfg&&MAPS.cfg.ext;MAPS.ext={l:+(e&&e.l)||0,r:+(e&&e.r)||0,t:+(e&&e.t)||0,b:+(e&&e.b)||0}}
  MAPS.flags=await all("smap_flags","","-updated").catch(()=>[])}
async function mapSaveZones(){const body={zones:MAPS.zones,bg_opacity:MAPS.op,ext:MAPS.ext};
  MAPS.cfg=MAPS.cfg?await api("PATCH","/api/collections/smap_cfg/records/"+MAPS.cfg.id,body):await api("POST","/api/collections/smap_cfg/records",body);MAPS.dirty=false}
async function vMap(id,changed){if(role()===""||S.user.scope)return vHome();if(changed&&$("#mapc"))return;   // обновления в реальном времени не сбивают правку зон
  if(id&&id.startsWith("f="))MAPS.focus=id.slice(2);
  let openF="";if(id&&id.startsWith("o=")&&!changed){MAPS.focus=id.slice(2);openF=MAPS.focus}   // 1.9.78: из уведомления «📍 материал по вашей заявке» — сразу карточка флажка
  if(id==="old")MAPS.oldOnly=true;   // 1.9.49: «Все старые запасы» из заявки
  if(!MAPS.cfg||!MAPS.zones||!S.mapLoaded){await mapLoad();S.mapLoaded=1}
  if(!S.route.startsWith("map"))return;const W=can.write();const ft=MAPS.cfg&&MAPS.cfg.bg||MAPS.flags.some(f=>(f.photo||[]).length)?await fileToken():"";
  const hit=f=>(!MAPS.oldOnly||f.old)&&(!MAPS.q||wmatch(MAPS.q,f.search_lc||f.material));const F=MAPS.flags.filter(hit);const nOld=MAPS.flags.filter(f=>f.old&&!f.icon).length;
  const bg=MAPS.cfg&&MAPS.cfg.bg?await mapBgUrl(MAPS.cfg,ft):"/img/sklad_sat.jpg";   // 1.9.36: свой снимок ещё не загружен — скриншот с Яндекс Карт
  const md=MAPS.mode;const G=mapGeo();
  $("#main").innerHTML=`<div class="row" style="align-items:center;gap:8px;flex-wrap:wrap"><h1 class="grow" style="margin:0">🗺 Карта склада</h1>
    <span class="muted">${MAPS.flags.length} флажков</span><a class="btn sm noprint" href="#/aged" id="mpaged">🕰 Лежит долго</a></div>
   <div class="card noprint" style="margin-top:8px"><div class="row" style="gap:6px;flex-wrap:wrap;align-items:center">
    <input id="mapq" class="grow" style="min-width:200px" placeholder="🔎 где лежит: кабель 3х2,5, утеплитель, фланец 159…" value="${esc(MAPS.q)}"><button class="btn sm ${MAPS.oldOnly?"acc":""}" id="mapold" title="Показать только старые запасы">🕰 Старые запасы (${nOld})</button>
    <button class="btn sm" data-z="-1" aria-label="Уменьшить">−</button><span class="muted" style="min-width:42px;text-align:center">${Math.round(MAPS.zoom*100)}%</span><button class="btn sm" data-z="1" aria-label="Увеличить">＋</button>
    ${bg?`<button class="btn sm ${MAPS.sat?"p":""}" id="mapsat">🛰 Спутник</button>`:""}</div>
    <div class="row" style="gap:6px;flex-wrap:wrap;margin-top:8px">
     <button class="btn sm ${md==="view"?"p":""}" data-md="view">👁 Смотреть</button>
     ${W?`<button class="btn sm ${md==="flag"?"p":""}" data-md="flag">📍 Флажок / значок</button><button class="btn sm ${md==="zones"?"p":""}" data-md="zones">✏️ Зоны</button>`:""}
     ${W&&md==="zones"?`<button class="btn sm" id="mapzadd">＋ Зона</button><button class="btn sm" id="mapfadd">＋ Ограждение</button><label class="btn sm">🛰 ${bg?"Заменить":"Загрузить"} снимок со спутника<input type="file" id="mapbg" accept="image/*" hidden></label>
       ${bg?`<label class="row" style="gap:6px;align-items:center" class="muted">прозрачность схемы <input type="range" id="mapop" min="0" max="1" step="0.05" value="${MAPS.op}" style="width:110px"></label>`:""}
       <button class="btn sm ${MAPS.dirty?"acc":""}" id="mapzsave">💾 Сохранить зоны</button>${MAPS.dirty?`<button class="btn sm" id="mapzundo">Отменить</button>`:""}`:""}
    </div>
    ${W&&md==="zones"?`<div class="row" id="mapext" style="gap:6px;flex-wrap:wrap;margin-top:8px;align-items:center"><span class="muted">📐 Рабочее поле:</span>
      <button class="btn sm" data-ext="l" title="Добавить место слева">⬅ ＋</button><button class="btn sm" data-ext="r" title="Добавить место справа">＋ ➡</button>
      <button class="btn sm" data-ext="t" title="Добавить место сверху">⬆ ＋</button><button class="btn sm" data-ext="b" title="Добавить место снизу">⬇ ＋</button>
      <button class="btn sm" data-ext="all" title="Вдвое шире во все стороны">⤢ Шире везде</button><button class="btn sm" data-ext="fit" title="Убрать пустые поля (объекты не трогаются)">↺ Убрать пустое</button>
      <span class="muted" id="mapextsz">${G.CW}×${G.CH}${G.CW>MAPW||G.CH>MAPH?` (снимок ${MAPW}×${MAPH})`:""}</span></div>`:""}
    <div class="muted" style="margin-top:6px">${md==="flag"?"Нажмите на карту: там, где лежит материал, — флажок; где КПП, ангар, кран, погрузчик, контейнер, офис — значок.":md==="zones"?"Тяните зону — переместить, угол ◢ — размер; нажмите на название — переименовать / цвет / удалить. Снимок: Яндекс Карты → «Спутник» → скриншот площадки.":MAPS.move?"Нажмите новое место для флажка.":"Нажмите на флажок — что там лежит, фото, кто поставил."}</div></div>
   <div id="mapw" style="overflow:auto;max-height:72vh;border:1px solid var(--line);border-radius:12px;background:#e5e7eb;margin-top:8px;touch-action:${md==="zones"?"none":"auto"}">
    <div id="mapc" style="position:relative;width:${Math.round(MAPS.zoom*100*G.CW/MAPW)}%;min-width:${Math.round(640*MAPS.zoom*G.CW/MAPW)}px;aspect-ratio:${G.CW}/${G.CH};background:${G.CW>MAPW||G.CH>MAPH?"#e8ece4":"#f1f5f0"};cursor:${md==="flag"||MAPS.move?"crosshair":"default"}">
     ${G.CW>MAPW||G.CH>MAPH?`<div style="position:absolute;left:${G.PX(0)}%;top:${G.PY(0)}%;width:${G.SW(MAPW)}%;height:${G.SH(MAPH)}%;background:#f1f5f0;outline:1px dashed #94a3b8;pointer-events:none"></div>`:""}${bg&&MAPS.sat?`<img src="${bg}" alt="Спутниковый снимок площадки" style="position:absolute;left:${G.PX(0)}%;top:${G.PY(0)}%;width:${G.SW(MAPW)}%;height:${G.SH(MAPH)}%;object-fit:fill;pointer-events:none">`:""}
     <div id="mapzl" style="position:absolute;inset:0;opacity:${bg&&MAPS.sat?MAPS.op:1}">${(MAPS.zones||[]).map((z,i)=>{const c=(MZT[z.t]||MZT.open)[1];return `<div class="mapz" data-zi="${i}" style="position:absolute;left:${G.PX(z.x)}%;top:${G.PY(z.y)}%;width:${G.SW(z.w)}%;height:${G.SH(z.h)}%;
       ${z.t==="fence"?`background:repeating-linear-gradient(${z.w>=z.h?90:0}deg,${c} 0 3px,#d1d5db 3px 12px);border:1px solid ${c};border-radius:2px;`:`background:${c}22;border:2px ${z.t==="road"?"dashed":"solid"} ${c};border-radius:${z.t==="hangar"?"40px 40px 8px 8px":"6px"};`}box-sizing:border-box;${md==="zones"?"cursor:move;":""}${MAPS.sel===i&&md==="zones"?"outline:3px solid #f59e0b;":""}">
       <span data-zn="${i}" style="${z.t==="fence"&&md!=="zones"?"display:none;":""}${z.t==="fence"?"white-space:nowrap;background:#fff;padding:0 3px;border-radius:3px;":""}position:absolute;left:4px;top:${z.t==="fence"&&z.w>=z.h?"-14px":"2px"};${z.t==="fence"?"":"right:4px;"}font-size:${Math.max(9,Math.round(11*MAPS.zoom))}px;font-weight:700;color:${c};line-height:1.1;${md==="zones"?"cursor:pointer;text-decoration:underline dotted;":""}">${esc(z.n)}</span>
       ${md==="zones"?`<span data-zr="${i}" style="position:absolute;right:0;bottom:0;width:22px;height:22px;background:${c};color:#fff;font-size:13px;text-align:center;line-height:22px;cursor:nwse-resize;border-radius:4px 0 4px 0">◢</span>`:""}</div>`}).join("")}</div>
     ${MAPS.flags.map(f=>{const on=hit(f),foc=MAPS.focus===f.id;if(f.icon&&MIC[f.icon]){const sz=Math.round((foc?38:28)*Math.min(1.4,Math.max(.8,MAPS.zoom)));return `<button class="mapf" data-fl="${f.id}" title="${esc(f.material)}" aria-label="${esc(MIC[f.icon][0])}: ${esc(f.material)}" style="position:absolute;left:${G.PX(f.x*MAPW)}%;top:${G.PY(f.y*MAPH)}%;transform:translate(-50%,-50%);border:0;background:none;padding:0;cursor:pointer;opacity:${on?1:.25};z-index:${foc?5:3}">${micBadge(f.icon,sz)}
       <span style="position:absolute;left:50%;top:100%;transform:translateX(-50%);white-space:nowrap;background:rgba(255,255,255,.9);border-radius:4px;padding:0 3px;font-size:${MAPS.zoom>=1.5?11:9}px;font-weight:700;max-width:160px;overflow:hidden;text-overflow:ellipsis">${esc(f.material)}</span></button>`}
       return `<button class="mapf" data-fl="${f.id}" title="${f.no?"№ "+f.no+" · ":""}${esc(f.material)}" aria-label="Флажок ${f.no?"№ "+f.no+": ":""}${esc(f.material)}" style="position:absolute;left:${G.PX(f.x*MAPW)}%;top:${G.PY(f.y*MAPH)}%;transform:translate(-4px,-100%);border:0;background:none;padding:0;cursor:pointer;opacity:${on?1:.18};z-index:${foc?5:on&&MAPS.q?4:2}">
       <svg width="${foc?34:24}" height="${foc?42:30}" viewBox="0 0 24 30"><line x1="3" y1="2" x2="3" y2="30" stroke="#111" stroke-width="2"/><path d="M4 2h17l-5 6 5 6H4z" fill="${FLC[f.color]||FLC.red}" stroke="#111" stroke-width="1"/>${f.no?`<text x="11" y="11.2" text-anchor="middle" font-size="${f.no>99?6.5:8}" font-weight="700" fill="#fff" stroke="#000" stroke-width=".6" paint-order="stroke">${f.no}</text>`:""}</svg>${f.old?`<span style="position:absolute;left:-6px;top:-8px;font-size:13px" title="Старый запас">🕰</span>`:""}
       ${MAPS.zoom>=1.5||(MAPS.q&&on)||foc?`<span style="position:absolute;left:24px;top:0;white-space:nowrap;background:#fff;border:1px solid #111;border-radius:4px;padding:0 4px;font-size:11px;max-width:220px;overflow:hidden;text-overflow:ellipsis">${esc(f.material)}${(f.items||[]).length?" +"+f.items.length:""}</span>`:""}</button>`}).join("")}
    </div></div>
   ${MAPS.q?`<div class="card" style="margin-top:8px"><b>Найдено флажков: ${F.length}</b>${F.map(f=>`<div class="row" style="gap:8px;padding:6px 0;border-bottom:1px dashed var(--line);align-items:center">${flIcon(f)}<div class="grow"><b>${esc(f.material)}</b>${f.qty?` — ${esc(f.qty)} ${esc(f.unit||"")}`:""}<div class="muted">${esc(f.zone||"вне зон")}${f.note?" · "+esc(f.note):""}</div></div><button class="btn sm" data-show="${f.id}">Показать</button></div>`).join("")||'<div class="muted">Нет флажков с такими словами. Ищите в «Поиске» — там МПЗ, оперативка, заявки.</div>'}</div>`:""}
   <div class="row" style="gap:10px;margin-top:8px;flex-wrap:wrap;align-items:center;font-size:13px"><span class="muted">Обозначения:</span><span style="color:${FLC.red}">⚑</span> материал (${MAPS.flags.filter(f=>!f.icon).length})${Object.keys(MIC).map(k=>`<span class="row" style="gap:4px;align-items:center">${micBadge(k,20)} ${MIC[k][0]} (${MAPS.flags.filter(f=>f.icon===k).length})</span>`).join("")}</div>
   <div class="row noprint" style="gap:6px;margin-top:8px;flex-wrap:wrap"><button class="btn sm" id="mapxl">⬇ Excel: что где лежит</button><button class="btn sm" id="mappr">🖨 Печать карты</button>${can.write()?`<button class="btn sm" id="maplg" title="Флажки «УПД № …», не связанные с приёмкой — без материалов и фото">🔗 Флажки без приёмки</button>`:""}</div>`;
  const q=$("#mapq");let t=0;q.oninput=()=>{clearTimeout(t);t=setTimeout(()=>{MAPS.q=q.value.trim();vMap().then(()=>{const e=$("#mapq");if(e){e.focus();e.setSelectionRange(e.value.length,e.value.length)}})},350)};
  document.querySelectorAll("[data-z]").forEach(b=>b.onclick=()=>{const k=[.6,1,1.5,2,3,4];let i=k.findIndex(v=>v>=MAPS.zoom-1e-6);i=Math.max(0,Math.min(k.length-1,i+(+b.dataset.z)));MAPS.zoom=k[i];vMap()});
  document.querySelectorAll("[data-md]").forEach(b=>b.onclick=()=>{if(MAPS.dirty&&b.dataset.md!=="zones"&&!confirm("Зоны изменены, но не сохранены. Выйти без сохранения?"))return;if(MAPS.dirty&&b.dataset.md!=="zones"){MAPS.dirty=false;S.mapLoaded=0}MAPS.mode=b.dataset.md;MAPS.move=null;MAPS.sel=-1;vMap()});
  const st=$("#mapsat");if(st)st.onclick=()=>{MAPS.sat=!MAPS.sat;vMap()};
  {const ob=$("#mapold");if(ob)ob.onclick=()=>{MAPS.oldOnly=!MAPS.oldOnly;vMap()}}
  document.querySelectorAll("[data-show]").forEach(b=>b.onclick=()=>{MAPS.focus=b.dataset.show;if(MAPS.zoom<1.5)MAPS.zoom=1.5;vMap().then(()=>mapScrollTo(b.dataset.show))});
  $("#mapxl").onclick=()=>mapExcel();$("#mappr").onclick=()=>window.print();{const b=$("#maplg");if(b)b.onclick=()=>mapLegacy()}
  if(openF&&MAPS.flags.some(f=>f.id===openF))setTimeout(()=>mapFlagView(openF),0);
  const c=$("#mapc");const pt=e=>G.pt(e,c);
  c.querySelectorAll("[data-fl]").forEach(b=>b.onclick=e=>{e.stopPropagation();if(md==="zones")return;mapFlagView(b.dataset.fl)});
  c.addEventListener("click",e=>{if(e.target.closest("[data-fl]"))return;const p=pt(e);
    if(MAPS.move){const id=MAPS.move;MAPS.move=null;act(null,async()=>{const f=await api("PATCH","/api/collections/smap_flags/records/"+id,{x:p.x,y:p.y,zone:mapZoneAt(p.x*MAPW,p.y*MAPH)});MAPS.flags=MAPS.flags.map(x=>x.id===id?f:x);MAPS.focus=id;vMap()},"Флажок перенесён");return}
    if(md==="flag")mapFlagForm(null,p)});
  if(md==="zones"){
    let drag=null;
    c.addEventListener("pointerdown",e=>{const r=e.target.closest("[data-zr]"),n=e.target.closest("[data-zn]"),z=e.target.closest("[data-zi]");if(!z)return;const i=+z.dataset.zi;
      if(n&&!r){mapZoneEdit(i);return}
      e.preventDefault();const Z=MAPS.zones[i];drag={i,rs:!!r,sx:e.clientX,sy:e.clientY,o:{...Z},el:z,moved:false};z.setPointerCapture(e.pointerId)});
    c.addEventListener("pointermove",e=>{if(!drag)return;const rc=c.getBoundingClientRect();const dx=(e.clientX-drag.sx)/rc.width*G.CW,dy=(e.clientY-drag.sy)/rc.height*G.CH;if(Math.abs(dx)+Math.abs(dy)>2)drag.moved=true;const Z=MAPS.zones[drag.i];
      if(drag.rs){const mn=Z.t==="fence"?6:30;Z.w=Math.max(mn,Math.round(drag.o.w+dx));Z.h=Math.max(Z.t==="fence"?6:20,Math.round(drag.o.h+dy))}else{Z.x=Math.max(-G.l,Math.min(MAPW+G.r-Z.w,Math.round(drag.o.x+dx)));Z.y=Math.max(-G.t,Math.min(MAPH+G.b-Z.h,Math.round(drag.o.y+dy)))}
      Object.assign(drag.el.style,{left:G.PX(Z.x)+"%",top:G.PY(Z.y)+"%",width:G.SW(Z.w)+"%",height:G.SH(Z.h)+"%"})});
    const end=()=>{if(!drag)return;const d=drag;drag=null;if(d.moved){MAPS.dirty=true;MAPS.sel=d.i;vMap()}};
    c.addEventListener("pointerup",end);c.addEventListener("pointercancel",end);
    $("#mapzadd").onclick=()=>{const w=$("#mapw");const r=c.getBoundingClientRect(),wr=w.getBoundingClientRect();const cx=((wr.left+wr.width/2)-r.left)/r.width*G.CW-G.l,cy=((wr.top+wr.height/2)-r.top)/r.height*G.CH-G.t;
      MAPS.zones.push({n:"Новая зона",t:"open",x:Math.round(Math.max(-G.l,Math.min(MAPW+G.r-200,cx-100))),y:Math.round(Math.max(-G.t,Math.min(MAPH+G.b-80,cy-40))),w:200,h:80});MAPS.dirty=true;MAPS.sel=MAPS.zones.length-1;vMap().then(()=>mapZoneEdit(MAPS.zones.length-1))};
    $("#mapfadd").onclick=()=>{const w=$("#mapw");const r=c.getBoundingClientRect(),wr=w.getBoundingClientRect();const cx=((wr.left+wr.width/2)-r.left)/r.width*G.CW-G.l,cy=((wr.top+wr.height/2)-r.top)/r.height*G.CH-G.t;
      MAPS.zones.push({n:"Ограждение",t:"fence",x:Math.round(Math.max(-G.l,Math.min(MAPW+G.r-300,cx-150))),y:Math.round(Math.max(-G.t,Math.min(MAPH+G.b-10,cy))),w:300,h:8});MAPS.dirty=true;MAPS.sel=MAPS.zones.length-1;vMap();toast("Тяните — переместить, угол ◢ — длина; для вертикального отрезка сделайте его узким и высоким","ok")};
    $("#mapzsave").onclick=e=>act(e.target,async()=>{await mapSaveZones();await mapRezone();vMap()},"Зоны сохранены");
    const u=$("#mapzundo");if(u)u.onclick=()=>{MAPS.dirty=false;S.mapLoaded=0;vMap()};
    document.querySelectorAll("[data-ext]").forEach(b=>b.onclick=()=>{const k=b.dataset.ext,E=MAPS.ext,N=mapNeed(),w=$("#mapw"),sl=w.scrollLeft,stp=w.scrollTop,old={...E};
      const add=(s,v,mx)=>{E[s]=Math.min(mx,(+E[s]||0)+v)};
      if(k==="l")add("l",MAPW/4,MEXT_MAX.x);else if(k==="r")add("r",MAPW/4,MEXT_MAX.x);else if(k==="t")add("t",MAPH/4,MEXT_MAX.y);else if(k==="b")add("b",MAPH/4,MEXT_MAX.y);
      else if(k==="all"){add("l",MAPW/2,MEXT_MAX.x);add("r",MAPW/2,MEXT_MAX.x);add("t",MAPH/2,MEXT_MAX.y);add("b",MAPH/2,MEXT_MAX.y)}
      else if(k==="fit"){E.l=N.l;E.r=N.r;E.t=N.t;E.b=N.b}
      if(JSON.stringify(old)===JSON.stringify(E)){toast(k==="fit"?"Пустых полей нет":"Поле уже максимальное");return}
      MAPS.dirty=true;vMap().then(()=>{const w2=$("#mapw"),c2=$("#mapc");if(!w2||!c2)return;const G2=mapGeo(),px=c2.getBoundingClientRect().width/G2.CW;   // снимок остаётся на месте на экране
        w2.scrollLeft=sl+(E.l-old.l)*px;w2.scrollTop=stp+(E.t-old.t)*px;toast("Рабочее поле: "+G2.CW+"×"+G2.CH+" — не забудьте «💾 Сохранить зоны»","ok")})});
    const op=$("#mapop");if(op)op.oninput=()=>{MAPS.op=+op.value;MAPS.dirty=true;$("#mapzl").style.opacity=MAPS.op};
    const bf=$("#mapbg");if(bf)bf.onchange=e=>{const f=e.target.files[0];e.target.value="";if(!f)return;act(null,async()=>{if(!MAPS.cfg)await mapSaveZones();const fd=new FormData();fd.append("bg",await shrinkImg(f,4000).catch(()=>f));if(MAPS.cfg.bg_opacity==null||!MAPS.cfg.bg)fd.append("bg_opacity","0.6");
      MAPS.cfg=await api("PATCH","/api/collections/smap_cfg/records/"+MAPS.cfg.id,fd,true);MAPS.op=MAPS.cfg.bg_opacity||.6;MAPS.sat=true;vMap()},"Снимок загружен — подвиньте зоны по нему")}}
  if(MAPS.focus)setTimeout(()=>mapScrollTo(MAPS.focus),50)}
function mapScrollTo(id){const b=document.querySelector(`[data-fl="${id}"]`),w=$("#mapw");if(!b||!w)return;const br=b.getBoundingClientRect(),wr=w.getBoundingClientRect();w.scrollLeft+=br.left-wr.left-wr.width/2;w.scrollTop+=br.top-wr.top-wr.height/2;w.scrollIntoView({block:"nearest"})}
async function mapRezone(){for(const f of MAPS.flags){const z=mapZoneAt(f.x*MAPW,f.y*MAPH);if(z!==f.zone){try{const n=await api("PATCH","/api/collections/smap_flags/records/"+f.id,{zone:z});Object.assign(f,n)}catch(_){}}}}
function mapZoneEdit(i){const z=MAPS.zones[i];MAPS.sel=i;
  modal(`<h3>Зона</h3><label class="f">Название</label><input id="zn" value="${esc(z.n)}"><label class="f">Тип</label><select id="zt">${Object.keys(MZT).map(k=>`<option value="${k}" ${z.t===k?"selected":""}>${MZT[k][0]}</option>`).join("")}</select>
   <div class="row" style="margin-top:12px;gap:6px"><button class="btn p grow" id="mok">ГОТОВО</button><button class="btn r" id="zdel">Удалить зону</button><button class="btn" data-close>Отмена</button></div>
   <div class="muted" style="margin-top:6px">Не забудьте «💾 Сохранить зоны».</div>`,box=>{
   $("#mok",box).onclick=()=>{z.n=$("#zn",box).value.trim()||z.n;z.t=$("#zt",box).value;MAPS.dirty=true;closeModal();vMap()};
   $("#zdel",box).onclick=()=>{if(!confirm("Удалить зону «"+z.n+"»? Флажки останутся."))return;MAPS.zones.splice(i,1);MAPS.sel=-1;MAPS.dirty=true;closeModal();vMap()}})}
function fitRow(x){return `<div class="row" data-fit style="gap:4px;margin-top:4px;flex-wrap:nowrap"><input data-k="m" list="fidl" autocomplete="off" value="${esc(x.m||"")}" placeholder="материал (подсказки из МПЗ)" style="flex:3;min-width:0"><input data-k="q" value="${esc(x.q||"")}" placeholder="кол-во" inputmode="decimal" style="flex:1;min-width:0"><input data-k="u" value="${esc(x.u||"")}" placeholder="ед." style="flex:1;min-width:0"><input data-k="d" list="fudl" value="${esc(x.d||"")}" placeholder="УПД №" style="flex:1.4;min-width:0"><button type="button" class="btn sm" data-fitx aria-label="Убрать строку">✕</button></div>`}
async function updNumsDl(dl){if(!dl||dl.dataset.ok)return;dl.dataset.ok="1";try{const j=await api("GET","/api/collections/receipts/records?perPage=300&skipTotal=1&sort=-created&fields=upd_number,supplier");
  const seen=new Set();dl.innerHTML=j.items.filter(x=>x.upd_number&&!seen.has(x.upd_number)&&seen.add(x.upd_number)).map(x=>`<option value="${esc(x.upd_number)}">${esc(x.supplier||"")}</option>`).join("")}catch(_){}}
const flUpd=x=>x&&x.d?` <span class="pill gr" style="font-size:12px">УПД ${esc(x.d)}</span>`:"";
async function mapFlagTun(f,p){await sugFresh(["map_mat","map_unit"]);if(!can.write())return;
  const zone=f?f.zone:mapZoneAt(p.x*MAPW,p.y*MAPH);const have=f?(f.photo||[]).length:0;const MAXP=30;
  const c={mats:[],cur:{m:"",q:"",u:""},photos:[],note:f?f.note||"":"",old:f?!!f.old:false,color:f?f.color||"red":"red"};
  const matCard=(x,k)=>`<div class="line" style="background:#f0fdf4"><div style="flex:1;min-width:0"><b>${k+1}. ${esc(x.m)}</b>${x.q?` — ${esc(x.q)} ${esc(x.u||"")}`:""}${flUpd(x)}${x.n?` <span class="muted">📷 ${x.n}</span>`:""}</div><button type="button" class="btn sm" data-ftx="${k}" aria-label="Убрать">✕</button></div>`;
  const readCur=b=>{c.cur={m:$("#ftm",b).value.trim(),q:$("#ftq",b).value.trim(),u:$("#ftu",b).value.trim(),d:($("#ftd",b)||{value:""}).value.trim()}};
  tunnel({title:f?"Добавить материал — "+f.material:"Новый флажок — "+(zone||"вне зон"),okLast:"СОХРАНИТЬ ФЛАЖОК",c,exitAsk:"Выйти? Флажок не сохранится.",steps:[
   {t:"Материал",sub:"По одному: название, количество, фото. «＋ Следующий материал» — ещё один на этом же месте. Всё внесли — «Довольно».",ok:"ДОВОЛЬНО — ДАЛЬШЕ →",skip:false,
    html:()=>`${c.mats.length?`<div class="card" style="padding:8px"><b>Уже внесено: ${c.mats.length}</b>${c.mats.map(matCard).join("")}</div>`:""}
     ${tunCard(`<div style="font-size:18px"><b>Материал ${(f?(f.items||[]).length+1:0)+c.mats.length+1}</b></div><datalist id="ftdl"></datalist>
      <label class="f" for="ftm">Что лежит *</label><input id="ftm" list="ftdl" autocomplete="off" value="${esc(c.cur.m)}" placeholder="начните писать — подсказки из МПЗ" style="font-size:18px">
      <div class="row" style="gap:6px;margin-top:6px"><input id="ftq" inputmode="decimal" placeholder="Кол-во" value="${esc(c.cur.q)}" style="flex:1"><input id="ftu" data-sug="map_unit" placeholder="Ед.: шт, м, т" value="${esc(c.cur.u)}" style="flex:1"></div>
      <label class="f" for="ftd">УПД № <span class="muted">— по какому УПД пришёл</span></label><input id="ftd" list="ftudl" value="${esc(c.cur.d||"")}" placeholder="например 9209" autocomplete="off"><datalist id="ftudl"></datalist>
      <label class="f">Фото этого материала <span class="muted">(у флажка всего до ${MAXP})</span></label>${tunFiles("ftp","Из галереи",true,true,"image/*")}`)}
     <button type="button" class="btn acc big" id="ftnext" style="width:100%;margin-top:10px">＋ СЛЕДУЮЩИЙ МАТЕРИАЛ</button>
     ${f?"":`<div style="margin-top:16px"><button type="button" class="btn sm" id="ftform">📝 Одна форма / другая отметка (ворота, ангар, техника…)</button></div>`}`,
    bind:(box,_,T)=>{const fs=[];c.curFiles=fs;const lim=()=>{if(have+c.photos.length+fs.length>MAXP){fs.splice(Math.max(0,MAXP-have-c.photos.length));toast(`У флажка — до ${MAXP} фото.`,"err");tunFileBind(box,"ftp",fs,lim)}};
      tunFileBind(box,"ftp",fs,lim);
      updNumsDl($("#ftudl",box));mpzSug($("#ftm",box),$("#ftdl",box),m=>{const u=$("#ftu",box);if(u&&!u.value.trim())u.value=m.unit||""});
      const commit=()=>{readCur(box);if(!c.cur.m)return false;c.photos.push(...fs);c.mats.push(Object.assign({n:fs.length},c.cur));c.cur={m:"",q:"",u:c.cur.u,d:c.cur.d};fs.length=0;return true};
      T.commit=commit;
      $("#ftnext",box).onclick=()=>{if(!commit()){toast("Напишите, что лежит.","err");$("#ftm",box).focus();return}T.paint();setTimeout(()=>{const m=document.querySelector("#tun #ftm");if(m)m.focus()},50)};
      box.querySelectorAll("[data-ftx]").forEach(b=>b.onclick=()=>{readCur(box);c.mats.splice(+b.dataset.ftx,1);T.paint()});
      const fm=$("#ftform",box);if(fm)fm.onclick=()=>{tunClose();mapFlagForm(null,p,true)};
      setTimeout(()=>{const m=$("#ftm",box);if(m&&!c.cur.m)m.focus()},50)},
    read:(b)=>{if(TUNS.cur&&TUNS.cur.commit)TUNS.cur.commit()},
    check:()=>c.mats.length?"":"Напишите хотя бы один материал."},
   {t:"Где и как",sub:"Примечание к месту, старый запас, цвет флажка.",
    html:()=>`<label class="f" for="ftn">Примечание (ряд, ярус, чей)</label><input id="ftn" value="${esc(c.note)}" placeholder="2-й ряд от ангара, под тентом">
     <label class="row" style="gap:8px;align-items:center;margin-top:12px;background:#fff7ed;border:1px solid #fdba74;border-radius:8px;padding:10px"><input type="checkbox" id="ftold" ${c.old?"checked":""} style="width:24px;height:24px"> <b>🕰 Старый запас</b> <span class="muted">— брать в первую очередь</span></label>
     ${f?"":`<label class="f">Цвет флажка</label><div class="row" style="gap:10px">${Object.keys(FLC).map(k=>`<label style="display:flex;align-items:center;gap:4px"><input type="radio" name="ftc" value="${k}" ${c.color===k?"checked":""} style="width:22px;height:22px"><span style="display:inline-block;width:26px;height:26px;background:${FLC[k]};border-radius:5px"></span></label>`).join("")}</div>`}`,
    read:(b)=>{c.note=$("#ftn",b).value.trim();c.old=$("#ftold",b).checked;const r=b.querySelector('input[name="ftc"]:checked');if(r)c.color=r.value}},
   {t:"Проверьте и сохраните",html:()=>tunCard(`<div style="font-size:18px"><b>${f?"⚑ "+esc(f.material):"Новый флажок"}</b> · 📍 ${esc(zone||"вне зон")}</div>${c.note?`<div class="muted">${esc(c.note)}</div>`:""}${c.old?`<div class="pill g" style="margin-top:4px">🕰 Старый запас</div>`:""}`)+
     tunCard(`<b>${f?"Добавится материалов":"Материалов"}: ${c.mats.length}</b>${c.mats.map((x,k)=>`<div style="padding:6px 0;border-bottom:1px dashed var(--line)">${k+1}. ${esc(x.m)}${x.q?` — <b>${esc(x.q)} ${esc(x.u||"")}</b>`:""}</div>`).join("")}<div class="muted" style="margin-top:6px">📷 Фото: ${c.photos.length}${have?" (+ уже было "+have+")":""}</div>`)}],
   done:async()=>{const fd=new FormData();
     if(f){const items=(f.items||[]).concat(c.mats.map(x=>({m:x.m,q:x.q,u:x.u,d:x.d||""})));if(items.length>400)throw new Error("На одном флажке — до 400 материалов.");
       fd.append("items",JSON.stringify(items.map(x=>x.d?x:{m:x.m,q:x.q,u:x.u})));fd.append("note",c.note);fd.append("old",c.old?"true":"false")}
     else{const a=c.mats[0];fd.append("material",a.m);fd.append("qty",a.q);fd.append("unit",a.u);fd.append("upd",a.d||"");fd.append("items",JSON.stringify(c.mats.slice(1).map(x=>({m:x.m,q:x.q,u:x.u,d:x.d||""}))));
       fd.append("note",c.note);fd.append("color",c.color);fd.append("icon","");fd.append("old",c.old?"true":"false");fd.append("x",String(p.x));fd.append("y",String(p.y));fd.append("zone",zone||"");fd.append("created_by",S.user.id)}
     if(have+c.photos.length>MAXP)throw new Error(`У флажка — до ${MAXP} фото.`);
     for(const x of c.photos)fd.append("photo+",await shrinkImg(x,2400).catch(()=>x));
     const r=f?await api("PATCH","/api/collections/smap_flags/records/"+f.id,fd,true):await api("POST","/api/collections/smap_flags/records",fd,true);
     MAPS.lastIcon="";MAPS.flags=[r].concat((MAPS.flags||[]).filter(x=>x.id!==r.id));MAPS.focus=r.id;toast(f?"Материал добавлен на флажок":"Флажок сохранён","ok");
     if(S.route.startsWith("map"))vMap();else location.hash="#/map"}})}
async function mapFlagForm(f,p,one){if(!f&&!one&&!MAPS.lastIcon&&localStorage.getItem("vs_flag_form")!=="modal")return mapFlagTun(null,p);   // 1.9.52: материал — по шагам
  await sugFresh(["map_mat","map_unit"]);const W=can.write();if(!W)return;
  const zone=f?f.zone:mapZoneAt(p.x*MAPW,p.y*MAPH);
  let ic=f?(f.icon||""):(MAPS.lastIcon||"");
  modal(`<h3>${f?"✎ Изменить":"📍 Новая отметка"}</h3><div class="muted">Зона: <b>${esc(zone||"вне зон")}</b></div>
   <label class="f">Что ставим</label><div class="row" style="gap:6px;flex-wrap:wrap"><button type="button" class="btn sm" data-ic="">⚑ Материал</button>${Object.keys(MIC).map(k=>`<button type="button" class="btn sm" data-ic="${k}" style="gap:6px">${micBadge(k,20)} ${MIC[k][0]}</button>`).join("")}</div>
   <label class="f" id="fml">Что лежит *</label><input id="fm" list="fmdl" autocomplete="off" value="${esc(f?f.material:"")}" placeholder="начните писать — подсказки из МПЗ: кабель ВВГнг 3х2,5, фланец 159"><datalist id="fmdl"></datalist><div id="fmh" class="muted"></div>
   <label class="f">Примечание (ряд, ярус, чей)</label><input id="fn" value="${esc(f?f.note:"")}" placeholder="2-й ряд от ангара, под тентом">
   <div id="fmat"><label class="row" style="gap:6px;align-items:center;margin-top:8px;background:#fff7ed;border:1px solid #fdba74;border-radius:8px;padding:8px"><input type="checkbox" id="fold" ${f&&f.old?"checked":""} style="width:auto"> <b>🕰 Старый запас</b> <span class="muted">— брать в первую очередь (напоминание в заявках)</span></label><div class="g2x"><div><label class="f">Количество</label><input id="fq" value="${esc(f?f.qty:"")}" inputmode="decimal"></div><div><label class="f">Ед.</label><input id="fu" data-sug="map_unit" value="${esc(f?f.unit:"")}" placeholder="шт, м, т, пал."></div></div>
   <label class="f" for="fdu">УПД № <span class="muted">— по какому УПД пришёл (у каждого материала может быть свой)</span></label><input id="fdu" list="fudl" value="${esc(f?f.upd||"":"")}" placeholder="например 9209" autocomplete="off"><datalist id="fudl"></datalist>
   <div style="margin-top:8px"><b>Ещё материал на этом месте</b> <span class="muted">— сколько угодно разных</span><div id="fitl">${(f&&f.items||[]).map(x=>fitRow(x)).join("")}</div><datalist id="fidl"></datalist><button type="button" class="btn sm" id="fita" style="margin-top:4px">＋ Ещё материал</button></div>
   <label class="f">Цвет флажка</label><div class="row" style="gap:6px">${Object.keys(FLC).map(k=>`<label style="display:flex;align-items:center;gap:3px"><input type="radio" name="fc" value="${k}" ${(f?f.color||"red":"red")===k?"checked":""} style="width:auto"><span style="display:inline-block;width:18px;height:18px;background:${FLC[k]};border-radius:4px"></span></label>`).join("")}</div></div>
   <label class="f">Фото (до 30)</label><input type="file" id="fp" accept="image/*" capture="environment" multiple>
   <div class="row" style="margin-top:12px"><button class="btn p grow" id="mok">СОХРАНИТЬ</button><button class="btn" data-close>Отмена</button></div>`,box=>{sugAttach(box);
   const sic=()=>{box.querySelectorAll("[data-ic]").forEach(b=>b.classList.toggle("p",b.dataset.ic===ic));$("#fmat",box).style.display=ic?"none":"";$("#fml",box).textContent=ic?"Подпись * (что за объект)":"Что лежит *";
     $("#fm",box).placeholder=ic?{gate:"Ворота № 1 (въезд)",kpp:"КПП-1 (главный въезд)",hangar:"Ангар № 1",crane:"Кран Liebherr 50 т",fork:"Погрузчик Hyster 3 т",cont:"Контейнер 40' — инструмент",office:"Офис склада / бытовка 2"}[ic]:"Кабель ВВГнг 3х2,5 / утеплитель / фланец 159";
     if(ic&&!f&&!$("#fm",box).value.trim())$("#fm",box).value=MIC[ic][0].split(" (")[0]};
   {const inp=$("#fm",box),dl=$("#fmdl",box);const mem=[...new Set(sugList("map_mat"))];let t=0,seq=0;   // 1.9.40: подсказки из МПЗ
    inp.addEventListener("input",()=>{clearTimeout(t);const v=inp.value.trim();if(ic||v.length<3){dl.innerHTML="";return}t=setTimeout(async()=>{const my=++seq;let L=[];
      try{L=await api("GET","/api/collections/mpz_stock/records?perPage=25&skipTotal=1&sort=-qty_end&filter="+encodeURIComponent(wfil(lcq(v)))).then(j=>j.items)}catch(_){}if(my!==seq)return;
      const mm=mem.filter(x=>wmatch(v,x)).slice(0,5);const seen=new Set();
      dl.innerHTML=mm.concat(L.map(x=>x.name)).filter(x=>!seen.has(x)&&seen.add(x)).map(x=>`<option value="${esc(x)}">`).join("");
      const h=$("#fmh",box);if(h)h.textContent=L.length?`МПЗ: ${L.length} похожих — выберите из списка`:"";},300)})}
   {const L=$("#fitl",box),dl=$("#fidl",box);const bindR=r=>{mpzSug(r.querySelector('[data-k="m"]'),dl,m=>{const u=r.querySelector('[data-k="u"]');if(u&&!u.value.trim())u.value=m.unit||""});r.querySelector("[data-fitx]").onclick=()=>r.remove()};
    updNumsDl($("#fudl",box));L.querySelectorAll("[data-fit]").forEach(bindR);$("#fita",box).onclick=()=>{L.insertAdjacentHTML("beforeend",fitRow({}));const r=L.lastElementChild;bindR(r);r.querySelector('[data-k="m"]').focus()}}   // 1.9.50
   box.querySelectorAll("[data-ic]").forEach(b=>b.onclick=()=>{const was=ic;ic=b.dataset.ic;if(!f&&MIC[was]&&$("#fm",box).value===MIC[was][0].split(" (")[0])$("#fm",box).value="";sic()});sic();
   $("#mok",box).onclick=e=>act(e.target,async()=>{const m=$("#fm",box).value.trim();if(!m)throw new Error(ic?"Напишите подпись.":"Напишите, что лежит.");MAPS.lastIcon=f?MAPS.lastIcon:ic;
     const fd=new FormData();fd.append("material",m);fd.append("qty",$("#fq",box).value.trim());fd.append("unit",$("#fu",box).value.trim());fd.append("note",$("#fn",box).value.trim());
     fd.append("items",JSON.stringify(ic?[]:[...box.querySelectorAll("#fitl [data-fit]")].map(r=>({m:r.querySelector('[data-k="m"]').value.trim(),q:r.querySelector('[data-k="q"]').value.trim(),u:r.querySelector('[data-k="u"]').value.trim(),d:r.querySelector('[data-k="d"]').value.trim()})).filter(x=>x.m)));
     fd.append("upd",ic?"":($("#fdu",box)||{value:""}).value.trim());
     fd.append("color",(box.querySelector('input[name="fc"]:checked')||{}).value||"red");fd.append("icon",ic);fd.append("old",!ic&&$("#fold",box).checked?"true":"false");if(ic){fd.set("qty","");fd.set("unit","")}
     const pf=[...$("#fp",box).files];if(pf.length+(f&&f.photo?f.photo.length:0)>30)throw new Error("У флажка — до 30 фото.");for(const x of pf)fd.append("photo+",await shrinkImg(x,2400).catch(()=>x));
     let r;if(f)r=await api("PATCH","/api/collections/smap_flags/records/"+f.id,fd,true);
     else{fd.append("x",String(p.x));fd.append("y",String(p.y));fd.append("zone",zone);fd.append("created_by",S.user.id);r=await api("POST","/api/collections/smap_flags/records",fd,true)}
     MAPS.flags=[r].concat(MAPS.flags.filter(x=>x.id!==r.id));MAPS.focus=r.id;closeModal();vMap()},"Флажок сохранён")})}
async function mapFlagView(id){const f=MAPS.flags.find(x=>x.id===id);if(!f)return;const ft=(f.photo||[]).length?await fileToken():"";const W=can.write();MAPS.focus=id;
  let TK=[];if(!f.icon)try{TK=(await api("GET","/api/collections/smap_takes/records?perPage=200&skipTotal=1&sort=-created&filter="+encodeURIComponent(`flag="${f.id}"`))).items}catch(_){}
  modal(`<h3 class="row" style="gap:8px;align-items:center">${flIcon(f,30)} ${f.no?`<span class="pill b" style="font-size:16px">№ ${f.no}</span>`:""} ${esc(f.material)}</h3>
   ${f.icon&&MIC[f.icon]?`<div class="muted">${esc(MIC[f.icon][0])}</div>`:`<div style="font-size:18px">${f.qty?`<b>${esc(f.qty)}</b> ${esc(f.unit||"")}`:(f.items||[]).length?"":'<span class="muted">количество не указано</span>'}${flUpd({d:f.upd})}</div>`}${f.old?`<div class="pill g" style="margin-top:4px">🕰 Старый запас — брать первым</div>`:""}
   ${f.receipt?`<div style="margin-top:4px"><a class="pill b" href="#/receipt/${esc(f.receipt)}" data-close>📄 Приёмка УПД № ${esc(f.upd||"")} →</a></div>`:""}
   ${(f.items||[]).length?`<div class="card" style="padding:8px;margin-top:8px"><b>${f.receipt?"Материалы по УПД":"Ещё здесь лежит"} (${f.items.length}):</b>${f.items.map(x=>`<div style="margin-top:3px">• ${esc(x.m)}${x.q?` — <b>${esc(x.q)}</b> ${esc(x.u||"")}`:""}${flUpd(x)}</div>`).join("")}</div>`:""}
   <div class="muted">📍 ${esc(f.zone||"вне зон")}${f.note?" · "+esc(f.note):""}</div>
   ${TK.length?`<div class="card" style="padding:8px;margin-top:8px"><b>📤 Взято по заявкам</b>${flMats(f).map(x=>{const L=TK.filter(t=>t.mat===x.m);if(!L.length)return "";const s=L.reduce((a,t)=>a+num(t.qty),0);
     return `<div style="margin-top:6px"><b>${esc(x.m)}</b>: было <b>${esc(L[L.length-1].before||"?")}</b> · взято <b>${fmtQ(s)}</b> · осталось <b>${esc(x.q||"?")} ${esc(x.u||"")}</b>
      ${L.map(t=>`<div class="muted" style="margin-left:10px">${dt(t.created)} · <a href="#/request/${esc(t.request)}" data-close>заявка № ${esc(t.number)}</a> · ${num(t.qty)>0?"−"+fmtQ(t.qty):"возврат +"+fmtQ(-num(t.qty))} ${esc(t.unit||"")}${t.note?" · "+esc(t.note):""}</div>`).join("")}</div>`}).join("")}</div>`:""}
   <div class="row" style="gap:6px;flex-wrap:wrap;margin-top:8px">${(f.photo||[]).map(n=>`<a href="/api/files/smap_flags/${f.id}/${encodeURIComponent(n)}?token=${ft}" target="_blank" rel="noopener"><img src="/api/files/smap_flags/${f.id}/${encodeURIComponent(n)}?thumb=240x240&token=${ft}" alt="Фото: ${esc(f.material)}" style="width:110px;height:110px;object-fit:cover;border-radius:8px"></a>`).join("")}</div>
   <div class="muted" style="margin-top:6px">Поставил: ${esc(uname(f.created_by))} · ${dt(f.created)}${f.updated!==f.created?` · изменён ${dt(f.updated)}${f.updated_by&&f.updated_by!==f.created_by?" ("+esc(uname(f.updated_by))+")":""}`:""}</div>
   <div class="row" style="margin-top:12px;gap:6px;flex-wrap:wrap"><a class="btn" href="#/find/${encodeURIComponent(f.material.split(/\s+/).slice(0,3).join(" "))}">🔎 Найти в МПЗ / заявках</a>
    ${W&&!f.icon?`<button class="btn acc" id="fadd">＋ Материал (по одному)</button>`:""}${W?`<button class="btn" id="fed">✎ Изменить</button><button class="btn" id="fmv">↔ Переместить</button><button class="btn r" id="fdel">Убрать</button>`:""}<button class="btn" data-close>Закрыть</button></div>`,box=>{
   const e1=$("#fed",box);if(e1)e1.onclick=()=>mapFlagForm(f);const e0=$("#fadd",box);if(e0)e0.onclick=()=>{closeModal();mapFlagTun(f)};
   const e2=$("#fmv",box);if(e2)e2.onclick=()=>{MAPS.move=id;MAPS.mode="view";closeModal();vMap();toast("Нажмите на карте новое место","ok")};
   const e3=$("#fdel",box);if(e3)e3.onclick=()=>{if(!confirm("Убрать флажок «"+f.material+"»? (материала там больше нет)"))return;act(e3,async()=>{await api("DELETE","/api/collections/smap_flags/records/"+id);MAPS.flags=MAPS.flags.filter(x=>x.id!==id);closeModal();vMap()},"Флажок убран")}})}
async function mapLegacy(){const j=await api("GET","/api/vs/map/legacy");const L=j.items||[],auto=L.filter(x=>x.auto).length;
  modal(`<h3>🔗 Флажки приёмок без материалов и фото</h3><div class="muted">Флажок с подписью «УПД № …», не связанный с приёмкой. Связанный — сам берёт из приёмки материалы УПД, № УПД и фото груза (и фото, добавленные позже). Ничего не удаляется.</div>
   ${L.length?`${auto?`<div class="banner green" style="margin-top:8px">Для ${auto} флажк. приёмка найдена по № УПД <button class="btn sm p" id="lgall" style="margin-left:8px">Дополнить все (${auto})</button></div>`:""}
    <div class="tw" style="margin-top:8px"><table><tr><th>№</th><th>Подпись</th><th>Зона</th><th>Почему без пары</th><th></th></tr>${L.map(x=>`<tr><td>${x.no||""}</td><td>${esc(x.material)}</td><td>${esc(x.zone||"")}</td><td class="muted">${esc(x.why||"")}</td><td><button class="btn sm" data-lgl="${x.id}">🔗 Связать</button></td></tr>`).join("")}</table></div>`
    :`<div class="banner green" style="margin-top:8px">Все флажки «УПД № …» связаны с приёмками.</div>`}
   <div class="row" style="margin-top:12px"><button class="btn" data-close>Закрыть</button></div>`,mb=>{
   const a=$("#lgall",mb);if(a)a.onclick=e=>act(e.target,async()=>{const r=await api("POST","/api/vs/map/backfill");S.mapLoaded=0;closeModal();await vMap();toast(`Дополнено флажков: ${r.linked} · материалов +${r.items} · фото +${r.photos}${r.left?" · без пары: "+r.left:""}`,"ok")});
   mb.querySelectorAll("[data-lgl]").forEach(b=>b.onclick=()=>mapLinkPick(L.find(x=>x.id===b.dataset.lgl)))})}
async function mapLinkPick(f){if(!f)return;
  modal(`<h3>🔗 Флажок ${f.no?"№ "+f.no:""} — выберите приёмку</h3><div class="muted">${esc(f.material)} · ${esc(f.zone||"")}</div>
   <label class="f" for="lgq">№ УПД или поставщик</label><input id="lgq" value="${esc(f.num||"")}" autocomplete="off"><div id="lgr" style="margin-top:8px"><div class="muted">Поиск…</div></div>
   <div class="row" style="margin-top:12px"><button class="btn" data-close>Отмена</button></div>`,mb=>{const q=$("#lgq",mb),box=$("#lgr",mb);let t=0,seq=0;
   const go=async()=>{const my=++seq;let R=[];try{R=(await api("GET","/api/vs/map/rcp?q="+encodeURIComponent(q.value.trim()))).items||[]}catch(_){}if(my!==seq)return;
     box.innerHTML=R.length?R.map(r=>`<button class="btn" data-lgr="${r.id}" style="display:block;width:100%;text-align:left;margin-top:6px"><b>УПД № ${esc(r.no)}</b> · ${esc(r.sup||"")} <span class="muted">· ${dmy(String(r.created).slice(0,10))} · материалов ${r.n||0}</span></button>`).join(""):'<div class="muted">Приёмок не найдено — уточните номер.</div>';
     box.querySelectorAll("[data-lgr]").forEach(b=>b.onclick=()=>act(b,async()=>{const x=await api("POST","/api/vs/map/link",{flag:f.id,receipt:b.dataset.lgr});S.mapLoaded=0;closeModal();await vMap();toast(`Флажок связан: материалов +${x.items}, фото +${x.photos}`,"ok")}))};
   q.oninput=()=>{clearTimeout(t);t=setTimeout(go,300)};go()})}
function mapExcel(){const T=XS.cC;const L=MAPS.flags.filter(f=>(!MAPS.oldOnly||f.old)&&(!MAPS.q||wmatch(MAPS.q,f.search_lc||f.material))).slice().sort((a,b)=>(a.zone||"яя").localeCompare(b.zone||"яя","ru")||a.material.localeCompare(b.material,"ru"));
  const r=[[{v:"Карта склада — что где лежит",s:XS.title}],[{v:`На ${dt(new Date().toISOString())}${MAPS.q?" · поиск: "+MAPS.q:""}${MAPS.oldOnly?" · только старые запасы":""} · флажков: ${L.length}`,s:T}],[],["№ флажка","Зона","Тип","Что лежит / подпись","Кол-во","Ед.","УПД №","Примечание","Поставил","Когда"].map(v=>({v,s:XS.head}))];
  let last=null;L.forEach(f=>{const z=f.zone||"Вне зон";(f.icon?[{m:f.material,q:f.qty,u:f.unit}]:flMats(f)).forEach((x,k)=>{r.push([{v:k?"":(f.no||""),s:T},{v:z===last?"":z,s:z===last?T:XS.lbl||T},{v:f.icon&&MIC[f.icon]?MIC[f.icon][0]:(f.old?"🕰 Старый запас":"Материал")+(k?" (тот же флажок)":""),s:f.icon?XS.sY:f.old?XS.cG:T},{v:x.m,s:T},{v:x.q,s:T},{v:x.u,s:T},{v:x.d||"",s:T},{v:k?"":f.note,s:T},{v:k?"":uname(f.created_by),s:T},{v:k?"":dt(f.updated),s:T}]);last=z})});   // 1.9.50: каждый материал флажка — своя строка
  saveBlob(xlsxBlob([{name:"Что где лежит",cols:[10,30,22,44,10,7,14,34,18,17],rows:r,merges:["A1:J1","A2:J2"],freeze:4}]),"Karta_sklada.xlsx")}
