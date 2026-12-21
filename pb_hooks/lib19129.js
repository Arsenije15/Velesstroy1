/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.129
//  1) «🔍 Сверка дня»: записи «📓 Дневник работы» за день ↔ что заведено в программе.
//     Из текста берём номера заявок (и № УПД — после слова «УПД / upd»), из слов — что было: план / отправлено / принято
//     (русский и сербский вперемешку). Для заявки: выдача в этот день (журнал выдач, выдачи чужих заявок, отгрузки),
//     пропуск, фото того, что ушло. Для УПД: заведён ли (УПД / приёмка). Только чтение — ничего само не пишет.
//  2) «📄 Из PDF (много УПД)» в «📥 УПД за день»: фоновое чтение склеенного PDF (upd_multi.py) → текст «УПД за день».
const F = (app, col, flt, sort, lim, p) => { try { return app.findRecordsByFilter(col, flt, sort || "-created", lim || 300, 0, p || {}); } catch (_) { return []; } };
const normNo = (no) => String(no || "").toUpperCase().replace(/[^0-9A-ZА-ЯЁ]/g, "");
const LAT = { A: "А", B: "В", C: "С", E: "Е", H: "Н", K: "К", M: "М", O: "О", P: "Р", T: "Т", X: "Х", Y: "У" };
const normU = (s) => normNo(s).replace(/[ABCEHKMOPTXY]/g, (c) => LAT[c]);   // УТ-4590 = YT 4590
const RX = {
  sent: /(отправ(ил|ила|или|лен|ле?но)|послал|выдал|выдан|отгруз|ушл[оаи]|увез|poslao|poslala|poslali|poslat|izdao|izdala|izdato|izdat|otprem|oti[sš]l|odvez|odnet|isporu)/i,
  plan: /(план|plan|надо|нужно|treba|sutra|завтра|[sš]aljem|отправлю|пошлю|posla[cć]u|izda[cć]u|ide\b|ид[её]т|готов)/i,
  recv: /(принял|принят|пришл|пришел|пришёл|приех|primio|primila|primljen|stigl|do[sš]l|istovar|разгруз)/i,
  zay: /(заявк|zajavk|zayavk|zahtev|№|#)/i
};
const UNIT = /^(шт|м|мм|см|т|тн|кг|г|м2|м3|л|рул|меш|компл|ед|пал|kom|kg|kom\.|m|t|l|pcs|шт\.|м\.|т\.)$/i;
// одна запись → фразы → номера
function parse(text) {
  const Z = {}, U = {};
  String(text || "").split(/[\n;]+|(?<=[.!?])\s+/).forEach((ph) => {
    const s = ph.trim(); if (!s) return;
    const said = RX.sent.test(s) ? "sent" : RX.recv.test(s) ? "recv" : RX.plan.test(s) ? "plan" : "mention";
    const used = [];
    // УПД: номер сразу после слова «УПД / upd» (можно «№»), до 2 номеров через запятую / «и»
    s.replace(/(?:упд|upd)\s*(?:№|n|#)?\s*([A-Za-zА-Яа-яЁё]{0,4}[-\s]?\d[\w\/\-]*)((?:\s*(?:,|и|i)\s*[A-Za-zА-Яа-яЁё]{0,4}[-\s]?\d[\w\/\-]*)?)/gi, (m, a, b, off) => {
      [a].concat(b ? b.split(/,|\bи\b|\bi\b/).map((x) => x.trim()).filter(Boolean) : []).forEach((no) => { const k = normU(no); if (k.length < 2) return;
        const x = U[k] = U[k] || { no: no.trim(), said: "mention", lines: [] }; x.said = rank(x.said, said === "sent" ? "recv" : said); if (x.lines.indexOf(s) < 0) x.lines.push(s); used.push(no.replace(/\D/g, "")); });
      return m; });
    // заявки: 3–6 цифр, не дата / время / дробь / количество с единицей / год / часть номера УПД
    const re = /(^|[^\d.,:\/\-])(\d{3,6})(?![\d.,:\/])(?:\s*([^\s\d.,;:]+))?/g; let m;
    while ((m = re.exec(s))) {
      const n = m[2]; const unit = (m[3] || "").replace(/[.,]$/, "");
      if (UNIT.test(unit) || (+n >= 1990 && +n <= 2099) || used.indexOf(n) >= 0) continue;
      const x = Z[n] = Z[n] || { no: n, said: "mention", lines: [], kw: false }; x.said = rank(x.said, said === "recv" ? "mention" : said);
      if (RX.zay.test(s)) x.kw = true; if (x.lines.indexOf(s) < 0) x.lines.push(s);
    }
  });
  return { Z, U };
}
const ORD = { mention: 0, plan: 1, sent: 2, recv: 2 };
function rank(a, b) { return ORD[b] > ORD[a] ? b : a; }
function check(app, from, to) {
  const W = F(app, "work_log", "created >= {:f} && created < {:t}", "created", 500, { f: from, t: to });
  const Z = {}, U = {};
  W.forEach((w) => { const p = parse(w.getString("text"));
    Object.keys(p.Z).forEach((k) => { const a = p.Z[k], b = Z[k] = Z[k] || { no: a.no, said: "mention", lines: [], kw: false }; b.said = rank(b.said, a.said); b.kw = b.kw || a.kw; a.lines.forEach((l) => b.lines.push(l)); });
    Object.keys(p.U).forEach((k) => { const a = p.U[k], b = U[k] = U[k] || { no: a.no, said: "mention", lines: [] }; b.said = rank(b.said, a.said); a.lines.forEach((l) => b.lines.push(l)); }); });
  const P = { f: from, t: to }, reqs = [], seen = {};
  Object.keys(Z).forEach((k) => {
    const z = Z[k], R = F(app, "requests", "number_norm = {:n} && status != 'cancelled'", "-created", 1, { n: normNo(z.no) });
    if (!R.length) { if (z.kw || z.said === "sent") reqs.push({ no: z.no, said: z.said, lines: z.lines.slice(0, 3), status: "unknown" }); return; }
    const r = R[0]; seen[r.id] = 1; const id = r.id;
    const issued = F(app, "activity_log", "action = 'request_issue' && entity_id = {:r} && created >= {:f} && created < {:t}", "-created", 1, Object.assign({ r: id }, P)).length > 0
      || F(app, "foreign_issues", "request = {:r} && created >= {:f} && created < {:t}", "-created", 1, Object.assign({ r: id }, P)).length > 0
      || F(app, "request_shipments", "request = {:r} && ((created >= {:f} && created < {:t}) || (sent_at >= {:f} && sent_at < {:t}))", "-created", 1, Object.assign({ r: id }, P)).length > 0;
    const PS = F(app, "passes", "request = {:r} || request_no = {:n} || request_nos ~ {:n}", "-created", 3, { r: id, n: r.getString("number") });
    const passDay = PS.some((p) => p.getString("created") >= from && p.getString("created") < to);
    const photo = F(app, "request_files", "request = {:r} && (kind = 'shipment' || kind = 'item' || kind = 'general') && created >= {:f} && created < {:t}", "", 1, Object.assign({ r: id }, P)).length > 0;
    const foreign = !!r.getString("keeper");
    let st = "ok";
    if (z.said === "sent") st = !issued ? "no_issue" : (!passDay && !foreign) ? "no_pass" : !photo && !foreign ? "no_photo" : "ok";
    else if (z.said === "plan") st = issued ? (passDay || foreign ? "ok" : "no_pass") : "plan_open";
    else st = issued ? (passDay || foreign ? "ok" : "no_pass") : "mention";
    reqs.push({ no: r.getString("number"), id: id, foreign: foreign, recipient: r.getString("recipient"), said: z.said, lines: z.lines.slice(0, 3), issued: issued, pass: passDay,
      pass_old: !passDay && PS.length ? PS[0].getString("created").slice(0, 10) : "", photo: photo, status: st });
  });
  const upds = Object.keys(U).map((k) => {
    const u = U[k], dg = (String(u.no).match(/\d{3,}/g) || [String(u.no).replace(/\D/g, "")]).sort((a, b) => b.length - a.length)[0] || "";
    let doc = null, rc = null;
    if (dg) {
      doc = F(app, "upd_docs", "number ~ {:d} && status != 'draft'", "-created", 30, { d: dg }).find((d) => normU(d.getString("number")) === k) || null;
      rc = F(app, "receipts", "upd_number ~ {:d}", "-created", 30, { d: dg }).find((d) => normU(d.getString("upd_number")) === k) || null;
    }
    return { no: u.no, said: u.said, lines: u.lines.slice(0, 3), found: !!(doc || rc), upd: doc ? doc.id : "", receipt: rc ? rc.id : "",
      supplier: doc ? doc.getString("supplier") : rc ? rc.getString("supplier") : "", status: doc || rc ? "ok" : "no_upd" };
  });
  // наоборот: выдачи в программе за день, о которых в дневнике ни слова
  const extra = []; const ex = {};
  F(app, "activity_log", "action = 'request_issue' && created >= {:f} && created < {:t}", "-created", 2000, P).forEach((a) => { const id = a.getString("entity_id"); if (!id || seen[id] || ex[id]) return; ex[id] = 1;
    try { const r = app.findRecordById("requests", id); extra.push({ no: r.getString("number"), id: id, recipient: r.getString("recipient"), foreign: !!r.getString("keeper") }); } catch (_) {} });
  const bad = reqs.filter((x) => /^no_|unknown/.test(x.status)).length + upds.filter((x) => x.status !== "ok").length;
  return { from: from, to: to, entries: W.length, reqs: reqs, upds: upds, extra: extra.slice(0, 60), bad: bad, plan_open: reqs.filter((x) => x.status === "plan_open").length };
}
// ---------- «📄 Из PDF (много УПД)»: фоновое чтение ----------
const job = (id) => require(`${__hooks}/lib18.js`).ocrJob("um" + id);
function multiStart(app, id) {
  const r = app.findRecordById("updday_src", id); const path = app.dataDir() + "/storage/" + r.collection().id + "/" + r.id + "/" + r.getString("file");
  const j = job(id);
  $os.cmd("sh", "-c", 'mkdir -p "$(dirname "$3")"; rm -f "$3" "$3.tmp" "$3.prog"; date +%s > "$3.start"; ( VS_OCR_PROGRESS="$3.prog" timeout 1800 nice -n 15 python3 "$1" "$2" > "$3.tmp" 2>/dev/null; mv "$3.tmp" "$3" ) </dev/null >/dev/null 2>&1 &', "sh", `${__hooks}/upd_multi.py`, path, j).run();
  return { id: id, started: true, pages: r.getInt("pages") };
}
const COLS = "УПД №\tДата УПД\tПоставщик\tМатериал\tКол-во\tЕд.\tПринял\tМесто\tФайл\tЗаметка";
const cl = (s) => String(s == null ? "" : s).replace(/[\t\r\n]+/g, " ").trim();
const qf = (v) => { const n = Number(v); return isFinite(n) ? String(Math.round(n * 1000) / 1000).replace(".", ",") : cl(v); };
function pg(a) { a = a.slice().sort((x, y) => x - y); const o = []; let s = a[0], p = a[0];
  for (let i = 1; i <= a.length; i++) { if (a[i] === p + 1) { p = a[i]; continue; } o.push(s === p ? String(s) : s + "-" + p); s = p = a[i]; } return o.join(","); }
function multiStatus(app, id) {
  const r = app.findRecordById("updday_src", id); const j = job(id); let txt = null; try { txt = toString($os.readFile(j)); } catch (_) {}
  if (txt === null) { let p = ""; try { p = toString($os.readFile(j + ".prog")); } catch (_) {} let st = 0; try { st = parseInt(toString($os.readFile(j + ".start")), 10) || 0; } catch (_) {}
    if (!st) throw new BadRequestError("Чтение не запущено — выберите PDF ещё раз.");
    return { done: false, prog: p, sec: Math.round(Date.now() / 1000 - st) }; }
  let res; try { res = JSON.parse(txt); } catch (_) { res = { error: "Чтение прервалось (больше 30 минут или сбой) — разделите PDF на части." }; }
  if (res.error) return { done: true, error: res.error };
  const name = r.getString("name"), L = [COLS];
  (res.upds || []).forEach((u) => { const note = (u.warn || []).join("; ");
    (u.items.length ? u.items : [{ name: "", qty: "", unit: "" }]).forEach((x, k) => L.push([cl(u.no), cl(u.date), cl(u.sup), cl(x.name), qf(x.qty), cl(x.unit), "", "", name + " стр. " + pg(u.pages), k === 0 ? cl(note) : (x.warn ? "⚠ проверьте строку" : "")].join("\t"))); });
  return { done: true, text: L.join("\n"), name: name, pages: res.pages, upds: (res.upds || []).map((u) => ({ no: u.no, date: u.date, sup: u.sup, pages: pg(u.pages), n: u.items.length, sum: u.sum, total: u.total, warn: u.warn })),
    skipped: res.skipped || [], dups: res.dups || [] };
}
module.exports = { parse, check, multiStart, multiStatus };
