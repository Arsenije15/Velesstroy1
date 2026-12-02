// VELESSTROY 1.9.77 — диаметр в поиске материала: f18 = ф18 = Ø18 = d18 = д18 = «18 мм» = «18-А500С» = «арматура 18»
// (180 и 1800 — не 18). Таблицы для Excel из ответа помощника (выдача, приход, заявки человека, поиск).
const nrm = (s) => String(s || "").toLowerCase().replace(/ё/g, "е").replace(/[⌀∅]/g, "ø").replace(/(\d),(?=\d)/g, "$1.");
const NUM = "(\\d{1,3}(?:\\.\\d+)?)";
const NOT_MORE = "(?!\\d|\\.\\d)";                                   // число закончилось: «18» ≠ «180», «18.5»
const NOT_LEN = "(?!\\d|\\.\\d|\\s*[хx×*]|\\s*[мm](?![a-zа-я]))";   // и это не размер «18х…» и не длина «12 м» («18 мм», «18 мт…» — можно)
const PRE = "(?:диаметр[а-я]*|диам\\.?|фи|ф|fi|f|ø|dn|ду|d|д)";
// правила для названия материала (порядок не важен — собираем все диаметры)
const R_MAT = [
  new RegExp("(?:^|[^a-zа-я])" + PRE + "\\s*[=:]?\\s*" + NUM + NOT_MORE, "g"),                       // ф18, Ø 18, d=18, диаметром 18
  new RegExp("(?:^|[^\\d.х×*/=])" + NUM + "\\s*мм(?![a-zа-я])", "g"),                                  // 18 мм (но не «50х50х4 мм», не «L=11700мм»)
  new RegExp("(?:^|[^\\d.])" + NUM + "\\s*-?\\s*[аa]\\s*-?\\s*(?:500|400|240|300|600|iii|ii)(?!\\d)", "g"),   // 18-А500С, 18 А500С, 18А-III
  new RegExp("[аa]\\s*-?\\s*(?:500|400|240|300|600|iii|ii)\\s*[сc]?\\s*[-–]?\\s*(?:ф|f|ø|d|д)?\\s*=?\\s*" + NUM + NOT_LEN, "g"),   // А500С 18, А500С-18
  new RegExp("(?:арматур[а-я]*|armatur[a-z]*)\\s+(?:класса\\s+)?" + NUM + NOT_LEN, "g"),             // арматура 18
];
// правила для вопроса: только явный диаметр (класс «А500С» остаётся словом поиска)
const R_Q = [
  new RegExp("(^|[^a-zа-я])" + PRE + "\\s*[=:]?\\s*" + NUM + NOT_MORE, "g"),
  new RegExp("(^|[^\\d.х×*/=])" + NUM + "\\s*мм(?![a-zа-я])", "g"),
];
const R_QA = new RegExp("((?:арматур[а-я]*|armatur[a-z]*)\\s+)" + NUM + NOT_LEN, "g");
const fmt = (n) => String(parseFloat(n));
function dias(text) {
  const t = nrm(text), D = [];
  R_MAT.forEach((re) => { re.lastIndex = 0; let m; while ((m = re.exec(t))) { const v = fmt(m[1]); if (D.indexOf(v) < 0) D.push(v); if (m[0].length === 0) re.lastIndex++; } });
  return D;
}
// вопрос → { D: ["18"], rest: «арматура» } — диаметр из вопроса убран, остальные слова — для обычного поиска
function diaQ(q) {
  let t = nrm(q); const D = [];
  const add = (v) => { v = fmt(v); if (D.indexOf(v) < 0) D.push(v); };
  t = t.replace(R_Q[0], (all, pre, n) => { add(n); return pre + " "; });
  t = t.replace(R_Q[1], (all, pre, n) => { add(n); return pre + " "; });
  t = t.replace(R_QA, (all, w, n) => { add(n); return w; });
  return { D, rest: t.replace(/\s+/g, " ").trim() };
}
function hasDia(text, D) { if (!D || !D.length) return true; const X = dias(text); return X.some((x) => D.indexOf(x) >= 0); }
const diaNote = (D) => D.map((d) => "Ø" + d + " мм").join(", ") + " — ф" + D[0] + " = f" + D[0] + " = Ø" + D[0] + " = d" + D[0] + " = д" + D[0] + " = " + D[0] + " мм = " + D[0] + "-А500С; " +
  D.map((d) => d + "0").concat(D.map((d) => d + "00")).join(", ") + " и др. — не берутся";
// слова для SQL-поиска: обычные слова + число диаметра (LIKE «%18%», дальше — точная проверка hasDia)
function words(W, q) {
  const dq = diaQ(q); const ws = W(dq.rest);
  dq.D.forEach((d) => { if (/^\d{2,}$/.test(d) && ws.indexOf(d) < 0) ws.push(d); });
  return { ws, D: dq.D };
}

// ---------- таблицы для Excel из ответа помощника (полные, без обрезки до 40 заявок) ----------
const dd = (s) => { const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(s || "")); return m ? m[3] + "." + m[2] + "." + m[1] : ""; };
const ST = { open: "открыта", closed: "закрыта", cancelled: "отменена" };
function tblIssues(q, res, rows) {
  return { kind: "issues", title: "Выдача по заявкам: «" + q + "»", note: res.diameter || "", count: rows.length,
    totals: res.totals || [],
    rows: rows.map((r) => ({ no: r.no, date: dd(r.date), status: ST[r.status] || r.status, signed: !!r.signed, closed: r.closed ? dd(r.closed) : "", object: r.object, applicant: r.applicant,
      material: r.material, code: r.code || "", unit: r.unit, ordered: r.ordered, issued: r.issued, issued_at: r.issued_at ? dd(r.issued_at) : "", place: r.place || "" })) };
}
function tblPerson(q, res, groups) {
  const R = [];
  (groups || []).forEach((g) => (g.items || []).forEach((x) => R.push({ no: g.no, date: dd(g.date), status: g.status === "closed" ? (g.signed ? "закрыта" : "закрыта, без подписей") : g.mail ? "на почте" : "открыта",
    closed: g.closed_at ? dd(g.closed_at) : "", object: g.object, applicant: g.recipient || g.applicant || "", material: x.material, unit: x.unit, ordered: x.ordered, issued: x.issued, issued_at: x.issued_at ? dd(x.issued_at) : "" })));
  return { kind: "person", title: "Заявки: «" + q + "»", note: "", count: R.length, totals: (res.received_totals || []).map((t) => ({ unit: "", issued: t })), rows: R };
}
function tblArrivals(q, res) {
  return { kind: "arrivals", title: "Приход за " + res.days + " дн.: «" + q + "»", note: res.diameter || "", count: (res.lines || []).length, totals: res.totals || [],
    rows: (res.lines || []).map((x) => ({ date: dd(x.date), src: x.src, upd: x.upd, supplier: x.supplier, material: x.name, qty: x.qty, unit: x.unit })) };
}
function tblSearch(q, res) {
  const R = [];
  (res.fact_stock || []).forEach((x) => R.push({ where: "Фактический остаток", material: x.name, qty: x.qty, unit: x.unit, info: x.place }));
  (res.map_flags || []).forEach((x) => R.push({ where: "Флажок на карте №" + x.no, material: x.material, qty: x.qty, unit: x.unit, info: [x.zone, x.upd ? "УПД " + x.upd : ""].filter(Boolean).join(" · ") }));
  (res.mpz || []).forEach((x) => R.push({ where: "МПЗ (1С)", material: x.name, qty: x.qty, unit: x.unit, info: [x.warehouse, x.period].filter(Boolean).join(" · ") }));
  (res.operativka || []).forEach((x) => R.push({ where: "Оперативка" + (x.pid ? " PID " + x.pid : ""), material: x.name, qty: x.qty, unit: x.unit, info: ["поставлено " + x.delivered, x.supplier, x.torg ? "ТН " + x.torg : "", x.stage].filter(Boolean).join(" · ") }));
  (res.open_requests || []).forEach((x) => R.push({ where: "Открытая заявка № " + x.no, material: x.material, qty: x.ordered, unit: x.unit, info: ["выдано " + x.issued, x.object, x.applicant].filter(Boolean).join(" · ") }));
  (res.open_acts || []).forEach((x) => R.push({ where: "Открытый акт " + x.act, material: x.material, qty: "", unit: "", info: [dd(x.date), x.supplier, x.reason].filter(Boolean).join(" · ") }));
  (res.leftovers_to_issue || []).forEach((x) => R.push({ where: "Невыданное по заявке " + x.request, material: x.material, qty: x.qty, unit: x.unit, info: x.recipient }));
  return { kind: "search", title: "Где есть: «" + q + "»", note: res.diameter || "", count: R.length, totals: [], rows: R };
}
module.exports = { dias, diaQ, hasDia, diaNote, words, tblIssues, tblPerson, tblArrivals, tblSearch };
