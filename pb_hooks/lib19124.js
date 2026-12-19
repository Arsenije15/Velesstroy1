// VELESSTROY 1.9.124 — «📨 Замечания»: сообщения Арсению со страницы «УПД → ЖВК» (СКК, склад), скриншот / видео до 50 МБ.
// Видео старше 90 дней удаляется (текст и картинки остаются). Без нейросети, бесплатно.
const VIDEO = /\.(mp4|mov|webm|m4v|avi|3gp|mkv)$/i;
const iso = (ms) => new Date(ms).toISOString().replace("T", " ").slice(0, 19);
function save(app, e) {
  const a = e.auth; if (!a || !a.getBool("active")) throw new ForbiddenError("Войдите в программу.");
  const info = e.requestInfo(), b = info.body || {};
  const kind = b.kind === "idea" ? "idea" : "remark", text = String(b.text || "").trim().slice(0, 5000);
  let fs = []; try { fs = e.findUploadedFiles("files") || []; } catch (_) { fs = []; }
  if (!text && !fs.length) throw new BadRequestError("Напишите текст или добавьте скриншот / видео.");
  if (fs.length > 5) throw new BadRequestError("Не больше 5 файлов.");
  fs.forEach((f) => { if (f.size > 52428800) throw new BadRequestError("Файл «" + (f.originalName || f.name) + "» больше 50 МБ — обрежьте видео или снимите короче."); });
  const r = new Record(app.findCollectionByNameOrId("feedback"));
  r.set("kind", kind); r.set("text", text); r.set("by", a.id);
  let nm = a.getString("name") || a.getString("username");
  try { const k = app.findFirstRecordByFilter("skk_links", "user = {:u}", { u: a.id }); if (k.getString("label")) nm = k.getString("label"); } catch (_) {}
  const sc = a.getString("scope"); r.set("by_name", (nm + (sc ? " (" + ({ skk: "СКК", sklad: "Склад", zay: "Склад: заявки", find: "Поиск" }[sc] || sc) + ")" : "")).slice(0, 200));
  r.set("page", String(b.page || "").slice(0, 200)); r.set("done", false);
  if (fs.length) r.set("files", fs);
  app.save(r);
  require(`${__hooks}/lib.js`).log(app, a, "feedback", "feedback", r.id, "📨 " + (kind === "idea" ? "Предложение" : "Замечание") + " от " + r.getString("by_name") + ": " + text.slice(0, 120) + (fs.length ? " · файлов " + fs.length : ""), {});
  return { ok: true, id: r.id };
}
// видео старше 90 дней — удалить (картинки и текст остаются)
function cleanup(app, days) {
  let n = 0; days = days == null || isNaN(days) ? 90 : Math.max(0, Math.min(3650, days));
  const L = app.findRecordsByFilter("feedback", "created < {:d} && files != '[]' && files != ''", "created", 500, 0, { d: iso(Date.now() - days * 864e5 + (days ? 0 : 60e3)) });
  L.forEach((r) => {
    const all = r.getStringSlice("files"), keep = all.filter((f) => !VIDEO.test(f)), del = all.length - keep.length;
    if (!del) return;
    r.set("files", keep); r.set("video_removed", r.getInt("video_removed") + del); app.save(r); n += del;
  });
  return n;
}
// для «📤 Для Claude»
function forClaude(app, since) {
  let L = []; try { L = app.findRecordsByFilter("feedback", "created >= {:s} || done = false", "created", 300, 0, { s: since }); } catch (_) { return []; }
  return L.map((r) => (r.getBool("done") ? "✔ " : "☐ ") + (r.getString("kind") === "idea" ? "[предложение] " : "[замечание] ") + r.getString("by_name") + ": " + r.getString("text").replace(/\s*\n\s*/g, " / ").slice(0, 400) + (r.getStringSlice("files").length ? " · файлов " + r.getStringSlice("files").length : ""));
}
module.exports = { save, cleanup, forClaude, VIDEO };
