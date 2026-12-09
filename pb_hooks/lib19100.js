// VELESSTROY 1.9.100 — 💤 «Спящие функции»: что не нужно каждый день — спит (не видно в меню, не работает в фоне).
// Данные не удаляются. Будится одним нажатием. Основа (заявки, приёмка, поиск, почта, пропуск, дашборд, «Быстро»,
// все ссылки для людей вне программы, копия) не спит никогда — её здесь просто нет в списке.
// FN: ключ → [название, значок, маршруты, будет ли спать по умолчанию]
const FN = [
  ["pult", "Пульт", "⚡", ["pult"], 1],
  ["resources", "Ресурсы", "⚙", ["resources"], 1],
  ["history", "История операций", "☰", ["history"], 1],
  ["rules", "Инструкции и поставщики", "⚑", ["rules"], 1],
  ["topics", "Задачи и согласования", "☑", ["topics", "topic"], 1],
  ["stask", "Задачи (доска)", "📋", ["stask"], 1],
  ["report", "Отчёт дня", "☰", ["report"], 1],
  ["map", "Карта склада", "🗺", ["map"], 1],
  ["tables", "Таблицы", "📂", ["tables"], 1],
  ["aged", "Лежит дольше N дней", "🕰", ["aged"], 1],
  ["walk", "Обход склада", "🚶", ["walk"], 1],
  ["uchet", "Папка «Учёт»", "📗", ["uchet"], 1],
  ["aidocs", "Документы для помощника", "📚", ["aidocs"], 1],
  ["bc", "Сообщение всем", "📣", ["bc"], 1],
  ["fields", "Поля форм", "🧩", ["fields"], 1],
  ["calc", "Калькулятор металлопроката", "🧮", [], 1],
  ["lang", "Переводчик", "🗣", [], 1],
  ["holes", "Незакрытое", "🕳", ["holes"], 0],
  ["diary", "Дневник мыслей", "🧠", ["diary"], 0],
  ["totext", "Текст из файла", "📝", [], 0],
];
const KEYS = FN.map((f) => f[0]);
const DEF = FN.filter((f) => f[4]).map((f) => f[0]);

function rec(app) { try { return app.findFirstRecordByFilter("org_settings", "key = 'sleep'"); } catch (_) { return null; } }
// список спящих; пока никто ничего не менял — по умолчанию
// VS_SLEEP_NONE=1 — только тестовый сервер: старые тесты лазят по всем разделам, им «по умолчанию» = никто не спит
function def0() { return $os.getenv("VS_SLEEP_NONE") === "1" ? [] : DEF.slice(); }
function list(app) {
  const r = rec(app); if (!r) return def0();
  let d = {}; try { d = JSON.parse(r.getString("data") || "{}") || {}; } catch (_) {}
  if (!Array.isArray(d.sleep)) return def0();
  return d.sleep.filter((k) => KEYS.indexOf(k) >= 0);
}
function asleep(app, key) { try { return list(app).indexOf(key) >= 0; } catch (_) { return false; } }
function save(app, arr, who) {
  let r = rec(app); if (!r) { r = new Record(app.findCollectionByNameOrId("org_settings")); r.set("key", "sleep"); }
  const s = KEYS.filter((k) => arr.indexOf(k) >= 0);
  r.set("data", { sleep: s, by: who || "", at: new Date().toISOString() }); app.save(r);
  return s;
}
// b: {key, sleep:true|false} | {all:"wake"} | {all:"default"}
function set(app, b, a) {
  b = b || {}; let s = list(app);
  const who = a ? (a.getString("name") || a.getString("username")) : "";
  if (b.all === "wake") s = [];
  else if (b.all === "default") s = DEF.slice();
  else {
    const k = String(b.key || "");
    if (KEYS.indexOf(k) < 0) throw new BadRequestError("Эта функция не может спать");
    s = s.filter((x) => x !== k); if (b.sleep) s.push(k);
  }
  s = save(app, s, who);
  try {
    const L = require(`${__hooks}/lib.js`), f = FN.find((x) => x[0] === b.key);
    const sum = b.all === "wake" ? "💤 Разбудить всё" : b.all === "default" ? "💤 Спящие — как по умолчанию" : "💤 «" + (f ? f[1] : b.key) + "» — " + (b.sleep ? "усыплена" : "разбужена");
    L.log(app, a, "sleep_set", "org_settings", "", sum, { key: b.key || "", all: b.all || "" });
  } catch (_) {}
  return s;
}
// сколько раз открывали за 30 дней (все пользователи, из учёта открытий дашборда)
function hits(app) {
  const out = {}, lim = new Date(Date.now() - 30 * 864e5).toISOString().slice(0, 10);
  let R = []; try { R = app.findRecordsByFilter("dash_prefs", "user != '_global'", "", 500, 0); } catch (_) {}
  R.forEach((r) => {
    let u = {}; try { u = JSON.parse(r.getString("usage") || "{}") || {}; } catch (_) {}
    Object.keys(u).forEach((d) => { if (d < lim) return; const D = u[d] || {}; Object.keys(D).forEach((k) => { out[k] = (out[k] || 0) + (Number(D[k]) || 0); }); });
  });
  const res = {};
  FN.forEach((f) => { const ks = f[3].length ? f[3] : (f[0] === "calc" || f[0] === "lang" || f[0] === "totext" ? [] : [f[0]]); if (!ks.length) { res[f[0]] = null; return; } res[f[0]] = ks.reduce((t, k) => t + (out[k] || 0), 0); });
  return res;
}
function info(app, withHits) {
  const o = { sleep: list(app), fn: FN.map((f) => ({ k: f[0], t: f[1], i: f[2], r: f[3], d: !!f[4] })) };
  if (withHits) o.hits = hits(app);
  return o;
}
module.exports = { FN, KEYS, DEF, list, asleep, set, info, hits };
