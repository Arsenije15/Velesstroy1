/* VELESSTROY — часть программы «Переводчик» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
const LK=["uz","tg","ky","sr","en"];
const LANG={l:"uz",dir:"ru",q:"",tab:"ph"};
function langHtml(){const li=LK.indexOf(LANG.l)+2,gi=LK.indexOf(LANG.l)+1,to=LANG.dir==="ru";
  const P=PH.filter(p=>!LANG.q||wmatch(LANG.q,p[1]+" "+p[li])),G=GL.filter(g=>!LANG.q||wmatch(LANG.q,g[0]+" "+g[gi]));
  const cats=[...new Set(P.map(p=>p[0]))];
  const card=(ru,tr,i,kind)=>{const main=to?tr:ru,sub=to?ru:tr;return `<div class="card" style="padding:10px;margin-top:6px"><div style="font-size:19px;font-weight:700">${esc(main)}</div><div class="muted">${esc(sub)}</div>
    <div class="row" style="gap:6px;margin-top:6px;flex-wrap:wrap"><button class="btn sm p" data-big="${kind}${i}">🔍 Показать крупно</button><button class="btn sm" data-say="${kind}${i}">🔊</button><button class="btn sm" data-cp="${kind}${i}">⧉ Копировать</button></div></div>`};
  return `<div class="row" style="gap:6px;flex-wrap:wrap">${LK.map(k=>`<button class="btn sm ${LANG.l===k?"p":""}" data-ll="${k}">${LNG[k][0]} ${LNG[k][1]}</button>`).join("")}</div>
   <div class="row" style="gap:6px;margin-top:8px;flex-wrap:wrap"><button class="btn sm ${to?"acc":""}" data-ld="ru">Я говорю: русский → ${LNG[LANG.l][1].toLowerCase()}</button><button class="btn sm ${!to?"acc":""}" data-ld="x">Мне говорят: ${LNG[LANG.l][1].toLowerCase()} → русский</button></div>
   <div class="row" style="gap:6px;margin-top:8px"><input id="lq" class="grow" placeholder="🔎 фраза или инструмент на любом из языков" value="${esc(LANG.q)}"></div>
   <div class="row" style="gap:6px;margin-top:8px"><button class="btn sm ${LANG.tab==="ph"?"p":""}" data-lt="ph">💬 Фразы (${P.length})</button><button class="btn sm ${LANG.tab==="gl"?"p":""}" data-lt="gl">🔧 Инструмент и расходники (${G.length})</button></div>
   <div id="lres">${LANG.tab==="ph"?cats.map(c=>`<h3 style="margin:12px 0 0">${esc(c)}</h3>${P.filter(p=>p[0]===c).map(p=>card(p[1],p[li],PH.indexOf(p),"p")).join("")}`).join("")||'<div class="card muted" style="margin-top:8px">Нет такой фразы.</div>'
     :G.map(g=>card(g[0],g[gi],GL.indexOf(g),"g")).join("")||'<div class="card muted" style="margin-top:8px">Нет такого слова.</div>'}</div>
   <div class="card" style="margin-top:12px"><b>Своя фраза</b><div class="muted">Нет в списке — напишите по-русски и откройте Яндекс Переводчик (работает в России без VPN).</div>
    <div class="row" style="gap:6px;margin-top:6px"><input id="lfree" class="grow" placeholder="Принесите две каски завтра"><button class="btn" id="lgo">Перевести ↗</button></div></div>
   <div class="muted" style="margin-top:8px">Переводы — разговорные, для склада. Если бригадир скажет, что звучит иначе, — сообщите, поправим.</div>`}
function langBind(root){const R=()=>{const b=$("#langbox");if(b){b.innerHTML=langHtml();langBind(b)}};
  root.querySelectorAll("[data-ll]").forEach(b=>b.onclick=()=>{LANG.l=b.dataset.ll;R()});
  root.querySelectorAll("[data-ld]").forEach(b=>b.onclick=()=>{LANG.dir=b.dataset.ld==="ru"?"ru":"x";R()});
  root.querySelectorAll("[data-lt]").forEach(b=>b.onclick=()=>{LANG.tab=b.dataset.lt;R()});
  const q=root.querySelector("#lq");let t=0;if(q)q.oninput=()=>{clearTimeout(t);t=setTimeout(()=>{LANG.q=q.value.trim();R();const e=$("#lq");if(e){e.focus();e.setSelectionRange(e.value.length,e.value.length)}},300)};
  const pair=k=>{const i=+k.slice(1);const li=LK.indexOf(LANG.l);if(k[0]==="p"){const p=PH[i];return [p[1],p[li+2]]}const g=GL[i];return [g[0],g[li+1]]};
  const to=()=>LANG.dir==="ru";
  root.querySelectorAll("[data-big]").forEach(b=>b.onclick=()=>{const [ru,tr]=pair(b.dataset.big);to()?langBig(tr,ru):langBig(ru,tr)});
  root.querySelectorAll("[data-say]").forEach(b=>b.onclick=()=>{const [ru,tr]=pair(b.dataset.say);if(!(to()?langSay(tr,LANG.l):langSay(ru,"ru")))toast("На этом телефоне нет голоса для этого языка — покажите текст крупно.","err")});
  root.querySelectorAll("[data-cp]").forEach(b=>b.onclick=()=>{const [ru,tr]=pair(b.dataset.cp);const s=to()?tr:ru;(navigator.clipboard?navigator.clipboard.writeText(s):Promise.reject()).then(()=>toast("Скопировано","ok"),()=>toast(s))});
  const go=root.querySelector("#lgo");if(go)go.onclick=()=>{const v=root.querySelector("#lfree").value.trim();if(!v)return;const tl=LANG.l;
    window.open(`https://translate.yandex.ru/?source_lang=${to()?"ru":tl}&target_lang=${to()?tl:"ru"}&text=${encodeURIComponent(v)}`,"_blank","noopener")}}
