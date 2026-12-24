/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.133 — ссылки для наклеек (плотный QR → ссылка /l.html?k=…)
function byToken(tok) {
  tok = String(tok || "").replace(/[^A-Za-z0-9]/g, "");
  if (tok.length < 12) return null;
  try { return $app.findFirstRecordByFilter("label_links", "token = {:t}", { t: tok }); } catch (_) { return null; }
}
// создать или обновить текст (тот же token — тот же QR, наклейку перепечатывать не надо)
function save(a, b) {
  const text = String(b.text || "").slice(0, 20000);
  if (!text.trim()) throw new BadRequestError("Пустой текст наклейки.");
  let r = b.token ? byToken(b.token) : null;
  if (!r) {
    r = new Record($app.findCollectionByNameOrId("label_links"));
    r.set("token", $security.randomString(20));
    r.set("created_by", a && a.id ? a.id : "");
  }
  r.set("text", text); r.set("upd", String(b.upd || "").slice(0, 40));
  if (b.on === true) r.set("off", false);
  $app.save(r);
  return { token: r.getString("token"), off: r.getBool("off") };
}
module.exports = { byToken, save };
