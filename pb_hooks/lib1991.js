// VELESSTROY 1.9.91 — сколько стоит помощник: цена каждого запроса к Yandex (по токенам из ответа), расход за день,
// дневной лимит в рублях (меняется в программе: «Инструменты» → «AI-помощник (Yandex)»), снимки — по числу распознанных страниц.
// И переключатель «копия в облако: вкл/выкл» (файл-флажок в backup_state — переживает обновления).
const KEY = "ai_cost", SPEND = "ai_spend";
// ₽ за 1000 токенов (синхронно, с НДС) и ₽ за страницу снимка — Yandex AI Studio / Vision OCR, декабрь 2026
const DEF = { limit: 30, prices: { "yandexgpt/latest": 1.2, "yandexgpt-lite/latest": 0.2, "aliceai-llm/latest": 0.6 }, other: 1.2, ocr_page: 0.13, ocr_hand: 1.5 };
const r2 = (v) => Math.round((+v || 0) * 100) / 100;
function getRec(app, k) { try { return app.findFirstRecordByFilter("org_settings", "key = {:k}", { k }); } catch (_) { return null; } }
function getObj(app, k) { const r = getRec(app, k); if (!r) return {}; try { const o = JSON.parse(r.getString("data") || "{}"); return o && typeof o === "object" ? o : {}; } catch (_) { return {}; } }
function putObj(app, k, o) { let r = getRec(app, k); if (!r) { r = new Record(app.findCollectionByNameOrId("org_settings")); r.set("key", k); } r.set("data", o); app.save(r); }
function cfg(app) {
  const o = getObj(app, KEY); const c = Object.assign({}, DEF, o); c.prices = Object.assign({}, DEF.prices, o.prices || {});
  c.limit = Math.max(0, +c.limit || 0); return c;
}
function saveCfg(app, b) {
  const c = cfg(app); const num = (v, d) => { const x = parseFloat(String(v).replace(",", ".")); return isFinite(x) && x >= 0 ? x : d; };
  if (b.limit !== undefined) c.limit = num(b.limit, c.limit);
  if (b.prices && typeof b.prices === "object") Object.keys(b.prices).slice(0, 12).forEach((m) => { const k = String(m).trim().slice(0, 60); if (k) c.prices[k] = num(b.prices[m], c.prices[k] || c.other); });
  ["other", "ocr_page", "ocr_hand"].forEach((k) => { if (b[k] !== undefined) c[k] = num(b[k], c[k]); });
  putObj(app, KEY, { limit: c.limit, prices: c.prices, other: c.other, ocr_page: c.ocr_page, ocr_hand: c.ocr_hand }); return c;
}
function day() { return require(`${__hooks}/lib.js`).todayLocal(); }
// расход: {days: {"2026-12-07": {rub, calls, tok, ocr}}} — храним 31 день
function spend(app) { const o = getObj(app, SPEND); o.days = o.days && typeof o.days === "object" ? o.days : {}; return o; }
function today(app) { const d = spend(app).days[day()] || {}; return { day: day(), rub: r2(d.rub), calls: d.calls || 0, tok: d.tok || 0, ocr: d.ocr || 0 }; }
function add(app, rub, tok, ocr) {
  try {
    const o = spend(app), k = day(); const d = o.days[k] || { rub: 0, calls: 0, tok: 0, ocr: 0 };
    d.rub = r2(d.rub + rub); d.calls += tok ? 1 : 0; d.tok += tok || 0; d.ocr += ocr || 0; o.days[k] = d;
    Object.keys(o.days).sort().slice(0, -31).forEach((x) => delete o.days[x]);
    putObj(app, SPEND, o);
  } catch (_) {}
}
function modelOf(body) { const m = String((body && body.model) || "").replace(/^gpt:\/\/[^/]+\//, ""); return m || "yandexgpt/latest"; }
function priceOf(app, model) { const c = cfg(app); const m = String(model || ""); if (c.prices[m] != null) return +c.prices[m]; const k = Object.keys(c.prices).find((x) => m.indexOf(x.split("/")[0]) === 0); return k ? +c.prices[k] : +c.other; }
function over(app) { const c = cfg(app); if (!c.limit) return null; const t = today(app); return t.rub >= c.limit ? { spent: t.rub, limit: c.limit } : null; }
// перед запросом к модели: лимит исчерпан — понятное сообщение (запрос не уходит, деньги не тратятся)
function check(app) {
  const o = over(app); if (!o) return;
  throw new BadRequestError("🤖 Дневной лимит помощника исчерпан: сегодня ≈" + o.spent + " ₽ из " + o.limit + " ₽. Завтра снова заработает. Изменить лимит: «Инструменты» → «AI-помощник (Yandex)».");
}
// после ответа модели: токены из ответа (usage), иначе оценка по длине текста; возвращает ₽ этого запроса
function account(app, body, j) {
  const u = (j && j.usage) || {}; let tok = +(u.total_tokens || u.totalTokens || 0);
  if (!tok) { const pin = +(u.prompt_tokens || u.inputTextTokens || 0), pout = +(u.completion_tokens || u.completionTokens || 0); tok = pin + pout; }
  if (!tok) { let ch = 0; try { ch = JSON.stringify(body || {}).length + JSON.stringify((j && j.choices) || []).length; } catch (_) {} tok = Math.ceil(ch / 3); }
  const rub = r2(tok / 1000 * priceOf(app, modelOf(body))); add(app, rub, tok, 0); return { rub, tok };
}
// снимок: распознанные страницы (page / handwritten)
function accountOcr(app, models) {
  const c = cfg(app); let rub = 0, n = 0; (Array.isArray(models) ? models : []).forEach((m) => { n++; rub += m === "handwritten" ? c.ocr_hand : c.ocr_page; });
  rub = r2(rub); if (n) add(app, rub, 0, n); return rub;
}
function report(app) {
  const c = cfg(app), o = spend(app); const days = Object.keys(o.days).sort().reverse().slice(0, 14).map((k) => ({ day: k, rub: r2(o.days[k].rub), calls: o.days[k].calls || 0, ocr: o.days[k].ocr || 0 }));
  const month = day().slice(0, 7); const m = Object.keys(o.days).filter((k) => k.indexOf(month) === 0).reduce((s, k) => s + (+o.days[k].rub || 0), 0);
  return { limit: c.limit, prices: c.prices, other: c.other, ocr_page: c.ocr_page, ocr_hand: c.ocr_hand, today: today(app), month: r2(m), days };
}
// ---------- копия в облако: вкл / выкл ----------
function offPath(app) { return require(`${__hooks}/lib1946.js`).paths(app).state + "/cloud.off"; }
function cloudOff(app) { try { $os.stat(offPath(app)); return true; } catch (_) { return false; } }
function setCloud(app, on) {
  const P = require(`${__hooks}/lib1946.js`).paths(app); try { $os.mkdirAll(P.state, 0o700); } catch (_) {}
  if (on) { try { $os.remove(offPath(app)); } catch (_) {} } else $os.writeFile(offPath(app), "выключено в программе " + new Date().toISOString() + "\n", 0o600);
  return !cloudOff(app);
}
module.exports = { cfg, saveCfg, today, check, account, accountOcr, over, report, priceOf, cloudOff, setCloud, DEF };
