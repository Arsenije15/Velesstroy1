/* VELESSTROY — часть программы «Документы для помощника» (1.9.101). Грузится из index.html, только когда раздел открывают.
   Объявления здесь — обычные глобальные, как в index.html: S, api, $, esc, modal… берутся оттуда. */
async function vAiDocs(){if(!can.write()){location.hash="#/home";return}
  $("#main").innerHTML=`<h1>📚 Документы для помощника</h1><div class="muted" style="margin:-6px 0 10px">Помощник отвечает по этим текстам. Добавили инструкцию — он её знает сразу, без обновления программы. Word, Excel, PDF и PowerPoint превращаются в текст (MarkItDown); текст можно поправить.</div>
   ${AD_HOW()}
   <div class="card"><label class="btn p">📄 Добавить документы<input type="file" id="adf" multiple accept=".docx,.xlsx,.xls,.pdf,.pptx,.txt,.md,.csv" hidden></label><span class="muted" id="adfs" style="margin-left:8px"></span></div>
   <div id="adl" style="margin-top:10px"><div class="muted">Загрузка…</div></div>`;
  $("#adrule").onclick=()=>aiRule();$("#adhow").ontoggle=e=>{AD_OPEN=e.target.open};{const l=$("#adles");if(l)l.onclick=e=>act(e.target,()=>aiLessons())}
  $("#adf").onchange=async()=>{const fs=[...$("#adf").files];if(!fs.length)return;$("#adfs").textContent="Читаю "+fs.length+"…";
    try{const fd=new FormData();fs.forEach(f=>fd.append("f",f,f.name));const j=await api("POST","/api/vs/ai/docs/upload",fd,true);const bad=j.items.filter(x=>x.note);
      toast(`Добавлено: ${j.items.length}`+(bad.length?` · с ошибкой: ${bad.length}`:""),bad.length?"err":"ok")}catch(e){toast(e.message,"err")}await adList()};
  await adList()}
const AD_HOW_PRE=s=>`<pre style="white-space:pre-wrap;background:rgba(100,116,139,.1);border-radius:8px;padding:8px 10px;margin:4px 0 8px;font-size:12.5px">${esc(s)}</pre>`;
let AD_OPEN=false;
const AD_HOW=()=>`<details class="card" id="adhow" style="margin-bottom:10px"${AD_OPEN?" open":""}><summary style="cursor:pointer;font-weight:700;font-size:16px">❓ Как писать правила для помощника</summary>
 <div style="margin-top:8px"><b>1. Куда писать — по тому, что нужно</b>
 <div class="tw"><table><tr><th>Что нужно</th><th>Куда</th><th>Как</th></tr>
  <tr><td>«Всегда делай так», «это слово значит …»</td><td><b>📏 Правило</b></td><td>«＋ Записать правило» ниже — или 👎 под неудачным ответом и «как надо». Помощник видит правила в <b>каждом</b> ответе.</td></tr>
  <tr><td>Как устроена программа: где кнопка, что значит статус</td><td><b>📘 Справочник</b></td><td>«✏ Править справочник» → добавить раздел в конец (образец ниже).</td></tr>
  <tr><td>Регламенты, нормы, приказы, большие инструкции</td><td><b>📄 Документ</b></td><td>«📄 Добавить документы» — Word, Excel, PDF. Помощник ищет в нём по словам вопроса.</td></tr></table></div>
 <b>2. Как написать правило, чтобы помощник понял</b>
 <ul style="margin:4px 0 8px;padding-left:20px"><li>Одно правило — одна мысль. Начните с «Когда …» / «Если …», дальше — «делай …».</li>
  <li>Пишите слова так, как их пишут люди, все варианты — и латиницей: «f18, ф18, Ø18, d18, д18».</li>
  <li>Скажите, какой нужен результат: что показать и в каком виде (таблица: заявка, позиция, кол-во, ед.).</li>
  <li>Названия кнопок и числа — точно как в программе.</li>
  <li>Правило устарело — выключите его в «🧠 Уроки помощника», а не пишите рядом противоположное.</li>
  <li>Не пишите пароли, ключи и личные данные.</li></ul>
 <b>3. Пример правила</b>${AD_HOW_PRE("Когда спрашивают арматуру «f18 / ф18 / Ø18 / d18 / д18 / 18 мм» — это диаметр 18 мм, не 180 и не 1800. Ищи по всем заявкам и покажи таблицей: заявка, дата, позиция, кол-во, ед., выдано.")}
 <b>4. Пример раздела справочника</b> <span class="muted">— первая строка «## Название», вторая «ключи: …» (слова, по которым помощник найдёт раздел, по-русски и латиницей), дальше пункты «- …»</span>${AD_HOW_PRE("## Отгрузка по сообщению\nключи: отгрузка отгрузи машина сообщение скрин otgruzka\n- Сообщение «7177 — пена 10 шт, 7179 — уголок 2 т» — это отгрузка по заявкам 7177 и 7179.\n- Позиции и количества берутся из сообщения; «Доставлено» выдаёт по заявкам и кладёт фото груза в заявки.")}
 <b>5. Проверка</b><div>Спросите помощника так, как спросит кладовщик. Ответ не тот — 👎 и напишите, как надо.</div>
 <div class="row" style="margin-top:10px;gap:8px;flex-wrap:wrap"><button class="btn p" id="adrule" type="button">＋ Записать правило</button>${can.manage()?`<button class="btn" id="adles" type="button">🧠 Уроки и правила помощника</button>`:""}</div></div></details>`;
function aiRule(){modal(`<h3>📏 Правило для помощника</h3><div class="muted">Помощник соблюдает правила в каждом ответе. Коротко: когда — что делать (до 700 знаков). Выключить или удалить — «🧠 Уроки помощника».</div>
   <label class="f" for="arq">Пример вопроса <span class="muted">— необязательно</span></label><input id="arq" maxlength="200" placeholder="например: сколько ф18 по заявкам" autocomplete="off">
   <label class="f" for="arf">Правило *</label><textarea id="arf" rows="6" maxlength="700" placeholder="Когда … — делай …"></textarea><div class="muted" id="arn" style="text-align:right;font-size:12px">0 / 700</div>
   <div class="row" style="margin-top:12px"><button class="btn p grow" id="mok">💾 Записать правило</button><button class="btn" data-close>Отмена</button></div>`,
  mb=>{const f=$("#arf",mb);f.oninput=()=>{$("#arn",mb).textContent=f.value.length+" / 700"};
    $("#mok",mb).onclick=e=>act(e.target,async()=>{const t=f.value.trim();if(t.length<10)throw new Error("Напишите правило — когда и что делать (хотя бы 10 знаков).");
      await api("POST","/api/vs/ai/feedback",{rule:true,q:$("#arq",mb).value.trim(),a:"",good:false,fix:t});closeModal()},"📏 Правило записано — помощник учитывает его с этого ответа")})}
