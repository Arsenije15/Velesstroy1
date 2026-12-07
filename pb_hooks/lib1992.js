// VELESSTROY 1.9.92 — «📋 Заявка текстом (DeepSeek / Алиса)»: таблица из ответа нейросети вместо чтения PDF / скана.
// Понимает «|», табуляцию и «;»; первая строка «Заявка № 7227»; строка заголовков (если есть) задаёт порядок колонок,
// иначе порядок как в запросе: № | PID | Проектное | 1С | Подобъект | Ед. | Кол-во | Поставщик | № УПД | Дата УПД.
// Результат — как у чтения PDF (header, items) → та же форма заявки и та же проверка PID по оперативке.
const KEY = "zay_prompt";
const PROMPT0 = "Прочитай заявку на выдачу ТМЦ на фото / в PDF. Выведи ТОЛЬКО таблицу в блоке кода, без пояснений.\n" +
  "Первая строка: Заявка № <номер заявки>\n" +
  "Дальше столбцы через | строго в таком порядке:\n" +
  "№ | PID | Проектное наименование | Наименование в 1С | Объект / подобъект | Ед. изм. | Кол-во | Поставщик | № УПД | Дата УПД\n" +
  "Одна строка — одна позиция. Пустую ячейку оставь пустой (между | ничего). Не придумывай данных, которых нет в документе. Количество — числом, без единиц.";
const ORDER = ["n", "rd", "project", "name1c", "objcode", "unit", "qty", "supplier", "docno", "docdate"];
function prompt(app) {
  let p = ""; try { const r = app.findFirstRecordByFilter("org_settings", "key = {:k}", { k: KEY }); p = String((JSON.parse(r.getString("data") || "{}") || {}).prompt || ""); } catch (_) {}
  return { prompt: p || PROMPT0, custom: !!p, def: PROMPT0 };
}
function savePrompt(app, who, p) {
  let r = null; try { r = app.findFirstRecordByFilter("org_settings", "key = {:k}", { k: KEY }); } catch (_) {}
  if (!r) { r = new Record(app.findCollectionByNameOrId("org_settings")); r.set("key", KEY); }
  r.set("data", { prompt: String(p || "").slice(0, 3000), by: who, at: new Date().toISOString() }); app.save(r); return prompt(app);
}
const lc = (s) => String(s || "").toLowerCase().replace(/ё/g, "е");
function cut(l) {
  if ((l.match(/\|/g) || []).length >= 2) return l.replace(/^\s*\|/, "").replace(/\|\s*$/, "").split("|").map((x) => x.trim());
  if (l.indexOf("\t") >= 0) return l.split("\t").map((x) => x.trim());
  if ((l.match(/;/g) || []).length >= 3) return l.split(";").map((x) => x.trim());
  return null;
}
function num(v) {
  const s = String(v == null ? "" : v).replace(/[\s ]/g, "").replace(",", ".").replace(/[^\d.\-]/g, "");
  if (!/^-?\d+(\.\d+)?$/.test(s)) return null; return Math.round(parseFloat(s) * 1000) / 1000;
}
function headMap(f) {   // строка заголовков → индексы колонок
  const m = {}; let hits = 0;
  f.forEach((h, i) => {
    const x = lc(h); let k = "";
    if (/^(№|n|#|№ ?п\/п|п\/п)$/.test(x.replace(/\s/g, "")) || /^№\s*п/.test(x)) k = "n";
    else if (/pid|закупк|рд|рид/.test(x)) k = "rd";
    else if (/проектн/.test(x)) k = "project";
    else if (/1с|1c|складск/.test(x)) k = "name1c";
    else if (/подобъект|объект|шифр/.test(x)) k = "objcode";
    else if (/^ед|единиц/.test(x)) k = "unit";
    else if (/кол/.test(x)) k = "qty";
    else if (/постав/.test(x)) k = "supplier";
    else if (/дата/.test(x)) k = "docdate";
    else if (/упд|документ|накладн/.test(x)) k = "docno";
    else if (/наимен|материал/.test(x)) k = m.name1c == null ? "name1c" : "project";
    if (k && m[k] == null) { m[k] = i; hits++; }
  });
  return hits >= 3 && (m.name1c != null || m.project != null) ? m : null;
}
function splitSup(t) {   // «ООО «МАКС Трейд», УПД 826 от 09.11.2026» → поставщик + документ
  const s = String(t || "").trim(); const m = /^(.*?)[,;]?\s*(?:УПД|№|счет|сч-ф|накл\S*)\s*№?\s*([^\s,;]+)\s*(?:от\s*)?(\d{1,2}\.\d{1,2}\.\d{2,4})?\s*$/i.exec(s);
  return m && m[1] ? { sup: m[1].trim(), no: m[2] || "", date: m[3] || "" } : { sup: s, no: "", date: "" };
}
function parse(text) {
  const L = String(text || "").replace(/\r/g, "").replace(/ /g, " ").split("\n").map((x) => x.replace(/\*\*/g, "").trim())
    .filter((x) => x && !/^```/.test(x) && !/^[\s|:+\-–—=]+$/.test(x));
  const header = {}; let map = null; const items = [], notes = [];
  L.forEach((l) => {
    const f = cut(l);
    const hn = /заявк\S*\s*(?:на\s+выдачу\s+\S+\s*)?(?:№|n|номер)?\s*:?\s*([0-9A-Za-zА-ЯЁа-яё][0-9A-Za-zА-ЯЁа-яё\-\/]{0,15})/i.exec(l);
    if (hn && /\d/.test(hn[1]) && (!f || f.filter(Boolean).length <= 2)) { if (!header.number) header.number = hn[1]; return; }
    if (!f) {
      const kv = /^(объект|подразделение|получатель|начальник участка|склад)\s*:\s*(.+)$/i.exec(l);
      if (kv) { const k = lc(kv[1]); if (/объект|подраздел/.test(k)) header.object = kv[2].trim(); else if (/получат/.test(k)) header.recipient = kv[2].trim(); }
      return;
    }
    const hm = headMap(f); if (hm) { map = hm; return; }
    if (/^(итого|всего)/i.test(f.join(" ").trim())) return;
    let m = map;
    if (!m) {   // без строки заголовков: порядок из запроса; нет колонки «№» — если первая ячейка уже PID
      m = {}; const shift = /^\d{2}-\d{3,}/.test(f[0] || "") ? -1 : 0;
      ORDER.forEach((k, i) => { if (i + shift >= 0) m[k] = i + shift; });
    }
    const g = (k) => (m[k] != null && m[k] < f.length ? String(f[m[k]] || "").trim() : "");
    const it = { n: g("n"), rd: g("rd").replace(/\s/g, ""), project: g("project"), name1c: g("name1c"), objcode: g("objcode"), unit: g("unit").toLowerCase().replace(/\.$/, ""), qty_raw: g("qty"), src: "text" };
    if (/^[—–\-]+$/.test(it.rd)) it.rd = "";
    it.qty = num(it.qty_raw);
    let sup = g("supplier"), no = g("docno").replace(/^№\s*/, ""), dd = g("docdate");
    if (sup && !no) { const s2 = splitSup(sup); sup = s2.sup; no = s2.no; dd = dd || s2.date; }
    it.supplier = sup; it.supply_doc = no ? (no + (dd ? " от " + dd : "")) : "";
    it.material = it.name1c || it.project;
    if (!it.material && !it.rd && it.qty == null) return;
    const w = [];
    if (it.qty == null) w.push("qty");
    if (it.material.length < 5) w.push("material");
    if (!it.unit) w.push("unit");
    it.warn = w; items.push(it);
  });
  // повторы PID и строки без PID — предупреждения (не запрет)
  const seen = {};
  items.forEach((it, i) => {
    if (!it.rd) notes.push("Строка " + (it.n || i + 1) + ": нет PID");
    else if (seen[it.rd]) notes.push("PID " + it.rd + " повторяется (строки " + seen[it.rd] + " и " + (it.n || i + 1) + ")");
    else seen[it.rd] = it.n || i + 1;
  });
  const noq = items.filter((x) => x.qty == null).length;
  if (noq) notes.push("Без количества: " + noq + " — впишите");
  return { header, items, notes };
}
// как zayOcr (lib1965): известные поставщики + PID → оперативка
function zayText(app, text) {
  const t0 = Date.now(); const res = parse(text);
  if (!res.items.length) throw new BadRequestError("В тексте не найдено ни одной позиции. Вставьте таблицу целиком — строки с «|» (как в ответе DeepSeek).");
  const known = [];
  try { const R = arrayOf(new DynamicModel({ supplier: "" })); app.db().newQuery("SELECT DISTINCT supplier FROM acts WHERE supplier != '' LIMIT 600").all(R); R.forEach((r) => known.push(r.supplier)); } catch (_) {}
  try { app.findRecordsByFilter("suggestions", "field = 'supplier'", "-last", 300, 0).forEach((r) => known.push(r.getString("value"))); } catch (_) {}
  res.known_suppliers = known;
  try { res.pid_hits = require(`${__hooks}/lib1963.js`).pidEnrich(app, res.items, (res.header && res.header.number) || ""); } catch (err) { res.pid_error = String(err).slice(0, 200); }
  res.pages = 0; res.src = "text"; res.ms = Date.now() - t0;
  return res;
}
// один раз после обновления: поиск по позициям заявок — и по проектному наименованию / наименованию в 1С / ном. № МПЗ
function backfillSearch(app) {
  try { app.findFirstRecordByFilter("org_settings", "key = 'srch_1992'"); return 0; } catch (_) {}
  const X = require(`${__hooks}/lib_ext.js`); let n = 0, page = 0;
  for (;;) {
    const its = app.findRecordsByFilter("request_items", "id != ''", "id", 300, page * 300); if (!its.length) break;
    its.forEach((it) => { const t = X.searchText("request_items", it); if (t !== it.getString("search_lc")) { app.db().newQuery("UPDATE request_items SET search_lc = {:t} WHERE id = {:id}").bind({ t, id: it.id }).execute(); n++; } });
    page++; if (page > 400) break;
  }
  const r = new Record(app.findCollectionByNameOrId("org_settings")); r.set("key", "srch_1992"); r.set("data", { at: new Date().toISOString(), n }); app.save(r);
  return n;
}
module.exports = { parse, zayText, prompt, savePrompt, PROMPT0, backfillSearch };
