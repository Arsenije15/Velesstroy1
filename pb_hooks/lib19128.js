/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.128 — чужие заявки: PID, поставщик и УПД из бланка («Приложение №1 к приказу №П-897» и похожие).
// pb_hooks/zay_layout.py читает текст с раскладкой (pdftotext -layout) — бесплатно, на сервере.
//  • «📄 Из PDF»: позиции как раньше (zay_multi.py, по ячейкам), к ним — PID / поставщик / УПД из раскладки той же заявки.
//  • вставили ТЕКСТ (пакет «📎 Файлы для Claude» или текст бланков) — строки для «⚡ Быстрый ввод» из раскладки.
const COLS = "№ заявки\tPID\tМатериал\tКол-во\tЕд.\tКому\tПоставщик\tУПД\tНаименование в 1С\tДата заявки";
const clean = (s) => String(s || "").replace(/[\t\r\n]+/g, " ").trim();
function layout(app, args) {
  const py = ["python3", app.dataDir() + "/../venv/bin/python3"];
  let last = "";
  for (let i = 0; i < py.length; i++) {
    try { const j = JSON.parse(toString($os.cmd("timeout", "180", "nice", "-n", "15", py[i], `${__hooks}/zay_layout.py`, ...args).output())); if (j.error) { last = j.error; continue; } return j; }
    catch (err) { last = String(err); }
  }
  return { error: last || "чтение не запустилось" };
}
// к строкам zay_multi (["материал","кол-во","ед."]) — поля из раскладки той же заявки: по порядку, если строк столько же; иначе по количеству+слову
function enrich(app, path, Z, pages) {
  if (!Z.length) return { n: 0 };
  const st = Z.map((z) => z.page), rg = st.map((p, i) => p + "-" + (i + 1 < st.length ? Math.max(p, st[i + 1] - 1) : pages)).join(",");
  const j = layout(app, [path, rg]); if (j.error) return { n: 0, error: j.error };
  let n = 0;
  (j.zayavki || []).forEach((lz, k) => {
    const z = Z[k]; if (!z) return; const LR = lz.rows || [];
    if (!z.who && lz.who) z.who = lz.who;
    z.date = lz.date || "";
    const qn = (q) => String(q || "").replace(/\s/g, "").replace(",", ".").replace(/\.0+$/, "").replace(/(\.\d*?)0+$/, "$1");
    const w1 = (s) => String(s || "").toLowerCase().replace(/[^a-zа-яё0-9]+/g, " ").trim().split(" ")[0] || "";
    z.ext = (z.rows || []).map((r, i) => {
      let x = LR.length === z.rows.length ? LR[i] : null;
      if (!x) x = LR.find((y) => qn(y.qty) === qn(r[1]) && w1(y.name) === w1(r[0])) || null;
      if (x && (x.pid || x.sup || x.doc)) n++;
      return x ? { pid: x.pid || "", sup: x.sup || "", doc: x.doc || "", c1: x.name1c || "" } : null;
    });
    if (!(z.rows || []).length && LR.length) {   // zay_multi не нашёл позиций — берём из раскладки
      z.rows = LR.map((x) => [x.name, x.qty, x.unit]); z.ext = LR.map((x) => ({ pid: x.pid || "", sup: x.sup || "", doc: x.doc || "", c1: x.name1c || "" })); z.fromLayout = 1; n += LR.length;
    }
    if (LR.some((x) => x.merged)) (z.notes = z.notes || []).push("Поставщик/УПД в общей ячейке на несколько строк — проверьте.");
  });
  return { n: n };
}
function lines(Z) {
  const L = [COLS];
  Z.forEach((z) => (z.rows || []).forEach((r, i) => { const x = (z.ext && z.ext[i]) || {};
    L.push([z.no, clean(x.pid), clean(r[0]), clean(r[1]), clean(r[2]), clean(z.who), clean(x.sup), clean(x.doc), clean(x.c1), clean(z.date)].join("\t")); }));
  return L;
}
// текст (пакет «📎» или скопированные бланки) → строки быстрого ввода
function fromText(app, auth, L, b) {
  const text = String((b && b.text) || "");
  if (text.length < 50) throw new BadRequestError("Вставьте текст заявок (пакет «📎 Файлы для Claude» или текст бланков).");
  if (text.length > 3000000) throw new BadRequestError("Текст слишком большой (больше 3 млн знаков) — вставьте частями.");
  const tmp = $os.tempDir() + "/vs_zay_text_" + Date.now() + "_" + Math.floor(Math.random() * 1e6) + ".txt";
  $os.writeFile(tmp, text, 0o600);
  let j; try { j = layout(app, [tmp]); } finally { try { $os.remove(tmp); } catch (_) {} }
  if (j.error) throw new BadRequestError("Не удалось прочитать текст заявок: " + String(j.error).slice(0, 200));
  const Z = (j.zayavki || []).filter((z) => (z.rows || []).length);
  if (!Z.length) throw new BadRequestError("В тексте не нашлось таблиц заявок (строка номеров колонок «1 2 3 … 12»). Сканы читаются через «📄 Из PDF».");
  const R = Z.map((z) => ({ no: z.no, rows: z.rows.map((x) => [x.name, x.qty, x.unit]), ext: z.rows.map((x) => ({ pid: x.pid, sup: x.sup, doc: x.doc, c1: x.name1c })), who: z.who, date: z.date }));
  const bad = []; Z.forEach((z) => { if (!z.no) bad.push("заявка без номера (" + z.rows.length + " поз.) — впишите номер в первую колонку");
    z.rows.forEach((x) => { if (!/[а-яёa-z]{3}/i.test(x.name) || !x.qty || !x.unit) bad.push("№ " + (z.no || "?") + " поз. " + x.n + ": проверьте — «" + clean(x.name).slice(0, 40) + "» " + (x.qty || "без кол-ва") + " " + (x.unit || "без ед.")); }); });
  L.log(app, auth, "foreign_text", "requests", "", "📄 Чужие заявки из текста: заявок " + Z.length + ", строк " + Z.reduce((s, z) => s + z.rows.length, 0), {});
  return { text: lines(R).join("\n"), zayavki: Z.map((z) => ({ no: z.no, who: z.who, date: z.date, rows: z.rows.length, notes: z.notes || [] })), check: bad.slice(0, 60) };
}
module.exports = { layout, enrich, lines, fromText, COLS };
