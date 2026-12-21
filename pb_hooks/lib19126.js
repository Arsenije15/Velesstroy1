// VELESSTROY 1.9.126 — «📎 Файлы для Claude»: несколько файлов (PDF, фото, Word, Excel) → текст на сервере (тот же чтец, что «📝 Текст из файла»,
// 1.9.96) → один пакет текста: «Копировать» / «Поделиться» с телефона в Claude. Бесплатно, без нейросети, ничего никуда не отправляется само.
// На компьютере файлы добавляют, на телефоне тот же человек открывает свой список и делится пакетом. Каждый видит только свои файлы.
const MAXCH = 200000;   // 1.9.127: было 2 000 000 — больше одного чата Claude и съедает недельный лимит; дальше «отправьте частями»
function mine(app, a, days) {
  const L = require(`${__hooks}/lib.js`); const d = Math.max(1, Math.min(60, days || 14));
  const since = new Date(Date.now() - d * 86400000).toISOString().replace("T", " ");
  const R = app.findRecordsByFilter("totext_jobs", (L.authId(a) ? "by = {:u} && " : "") + "created >= {:s}", "-created", 200, 0, { u: L.authId(a) ? a.id : "", s: since });
  return R.map((r) => ({ id: r.id, fname: r.getString("fname"), pages: r.getInt("pages"), how: r.getString("how"), warn: r.getString("warn"),
    chars: r.getString("text").length, created: r.getString("created") }));
}
function pack(app, a, ids) {
  const L = require(`${__hooks}/lib.js`); ids = String(ids || "").split(",").map((s) => s.trim()).filter(Boolean).slice(0, 200);
  if (!ids.length) throw new BadRequestError("Отметьте хотя бы один файл.");
  const recs = [];
  ids.forEach((id) => { try { const r = app.findRecordById("totext_jobs", id); if (L.authId(a) && r.getString("by") !== a.id) return; recs.push(r); } catch (_) {} });
  if (!recs.length) throw new BadRequestError("Файлы не найдены — обновите список.");
  recs.sort((x, y) => (x.getString("created") < y.getString("created") ? -1 : 1));
  const d = new Date(); const p2 = (n) => String(n).padStart(2, "0");
  let out = "=== ПАКЕТ ДЛЯ CLAUDE · " + p2(d.getDate()) + "." + p2(d.getMonth() + 1) + "." + d.getFullYear() + " · файлов: " + recs.length + " ===\n";
  let cut = 0;
  recs.forEach((r, i) => {
    const head = "\n--- " + (i + 1) + "/" + recs.length + " · " + r.getString("fname") + (r.getInt("pages") ? " · стр.: " + r.getInt("pages") : "") +
      (r.getString("how") ? " · " + r.getString("how") : "") + (r.getString("warn") ? " · ⚠ " + r.getString("warn") : "") + " ---\n";
    let t = r.getString("text").trim() || "(текст не найден)";
    // 1.9.127: что не влезло — не теряется молча: файл обрезан с пометкой, а следующие перечислены «не вошёл — отправьте отдельно»
    const room = MAXCH - out.length - head.length;
    if (room < 200) { out += "\n--- " + (i + 1) + "/" + recs.length + " · " + r.getString("fname") + " · НЕ ВОШЁЛ (пакет полный) — отправьте отдельным пакетом ---\n"; cut++; return; }
    if (t.length > room) { t = t.slice(0, room) + "\n… [обрезано: пакет больше " + MAXCH + " знаков]"; cut++; }
    out += head + t + "\n";
  });
  try { L.log(app, a, "toclaude", "totext_jobs", recs[0].id, "📎 Файлы для Claude: пакет из " + recs.length + " файлов, " + out.length + " знаков", {}); } catch (_) {}
  return { text: out, n: recs.length, chars: out.length, cut: cut };
}
module.exports = { mine, pack };
