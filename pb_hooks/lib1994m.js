// VELESSTROY 1.9.94m — «✉ Почта для заявок»: письма из отдельного ящика → папка «Заявки» / «Поставки (УПД)».
// Сервер раз в N минут читает новые письма (pb_hooks/mail_in.py, IMAP, только чтение), вложения PDF / фото кладёт
// в папку, письмо без вложений — как «Заявка текстом». Дальше всё как в папке (1.9.65): чтение → «Ждут подтверждения»
// → человек проверяет и сохраняет. Ничего не создаётся без подтверждения.
// Отправитель не из списка — файл в папке со значком ⚠ и НЕ читается сам (предупреждение, не запрет: можно прочитать кнопкой).
// Пароль приложения — только в backup_state/mail.env (600), не в базе, не в git, не в копиях, в браузер не уходит.
const KEY = "mail_in";
const DEF = { on: false, host: "imap.yandex.ru", port: 993, user: "", every: 5, allow: "", first_days: 3, last_uid: 0, uidvalidity: "", last_check: "", last_error: "", log: [],
  wz: "заявка, zajavka", wu: "упд, upd", wf: "чужая" };   // 1.9.95: слова в теме — какие письма читать
const nowIso = () => new Date().toISOString().replace("T", " ");
const P = (app) => require(`${__hooks}/lib1946.js`).paths(app);
const envPath = (app) => P(app).state + "/mail.env";
function hasPass(app) { return !!require(`${__hooks}/lib1946.js`).readEnv(envPath(app)).MAIL_PASS; }
function rec(app) { try { return app.findFirstRecordByFilter("org_settings", "key = {:k}", { k: KEY }); } catch (_) { return null; } }
function cfg(app) {
  const r = rec(app); let d = {}; try { d = JSON.parse(r ? r.getString("data") || "{}" : "{}") || {}; } catch (_) {}
  return Object.assign({}, DEF, d);
}
function put(app, c) {
  let r = rec(app); if (!r) { r = new Record(app.findCollectionByNameOrId("org_settings")); r.set("key", KEY); }
  r.set("data", c); app.save(r); return c;
}
const isLocal = (h) => /^(127\.0\.0\.1|localhost)$/i.test(String(h || ""));
// «ivanov@firm.ru, @postavshik.ru» → кто считается своим; пустой список — все свои
function allowList(s) { return String(s || "").toLowerCase().split(/[\s,;]+/).map((x) => x.trim()).filter((x) => /@/.test(x)); }
function known(c, from) {
  const L = allowList(c.allow); if (!L.length) return true; const f = String(from || "").toLowerCase();
  return L.some((a) => (a[0] === "@" ? f.endsWith(a) : f === a));
}
function status(app) {
  const c = cfg(app);
  return { on: !!c.on, host: c.host, port: c.port, user: c.user, every: c.every, allow: c.allow, wz: c.wz, wu: c.wu, wf: c.wf, pass: hasPass(app), last_check: c.last_check, last_error: c.last_error, log: (c.log || []).slice(0, 30) };
}
function save(app, who, b) {
  const c = cfg(app);
  const user = String(b.user == null ? c.user : b.user).trim().toLowerCase();
  if (user && !/^[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,}$/.test(user)) throw new BadRequestError("Адрес почты указан неверно: " + user);
  if (user !== c.user) { c.last_uid = 0; c.uidvalidity = ""; }   // другой ящик — начать сначала (за последние дни)
  c.user = user;
  const host = String(b.host == null ? c.host : b.host).trim().toLowerCase() || DEF.host;
  if (!/^[a-z0-9.\-]{3,100}$/.test(host)) throw new BadRequestError("Сервер IMAP указан неверно.");
  c.host = host; c.port = Math.min(65535, Math.max(1, parseInt(b.port, 10) || c.port || 993));
  c.every = Math.min(120, Math.max(2, parseInt(b.every, 10) || c.every || 5));
  if (b.allow != null) c.allow = String(b.allow).slice(0, 2000);
  if (b.on != null) c.on = !!b.on;
  ["wz", "wu", "wf"].forEach((k) => { if (b[k] != null) c[k] = String(b[k]).replace(/\s+/g, " ").trim().slice(0, 300); });   // 1.9.95
  const pass = String(b.pass || "").trim();
  if (pass) {
    if (pass.length > 200 || /['\n\r]/.test(pass)) throw new BadRequestError("Пароль приложения выглядит неверно.");
    try { $os.mkdirAll(P(app).state, 0o700); } catch (_) {}
    $os.writeFile(envPath(app), "# ВЕЛЕССТРОЙ — пароль приложения почты для заявок (записано программой " + nowIso() + ")\nMAIL_PASS='" + pass + "'\n", 0o600);
    c.last_error = "";
  }
  if (c.on && (!c.user || !hasPass(app))) c.on = false;   // нечего включать — без адреса или пароля
  c.by = who; c.at = nowIso(); put(app, c);
  return status(app);
}
function forget(app, who) {
  try { $os.remove(envPath(app)); } catch (_) {}
  const c = cfg(app); c.on = false; c.by = who; c.at = nowIso(); put(app, c); return status(app);
}
// номер из темы письма: «Заявка № 7227», «УПД 83464 от …»
function subjNo(s) { const m = /(?:№|заявк\S*|упд|upd)\s*№?\s*:?\s*(\d[0-9A-Za-zА-Яа-яЁё\-\/]{0,15})/i.exec(String(s || "")); return m ? m[1] : ""; }
function kindOf(name, subj) {
  if (/^\s*(?:упд|upd|поставка|[PpПп](?=[-_\s№]))/i.test(name)) return "upd";
  if (/^\s*(?:заявка|zajavka|[ZzЗз](?=[-_\s№]))/i.test(name)) return "zay";
  return /упд|upd|накладн/i.test(subj) && !/заявк/i.test(subj) ? "upd" : "zay";
}
// один заход: прочитать ящик, разложить по папке. manual — кнопка «Проверить сейчас».
function check(app, manual) {
  const c = cfg(app);
  if (!manual && !c.on) return { skipped: "выключено" };
  if (!c.user || !hasPass(app)) throw new BadRequestError("✉ Почта не подключена: «Инструменты» → «✉ Почта для заявок» — адрес и пароль приложения.");
  const st = app.store(); const lk = parseInt(st.get("vs_mail_lock") || "0", 10) || 0;
  if (Date.now() - lk < 4 * 60000) return { skipped: "уже читается" };
  st.set("vs_mail_lock", String(Date.now()));
  const dir = P(app).state + "/mail_tmp/" + Date.now();
  try {
    $os.mkdirAll(dir, 0o700);
    $os.writeFile(dir + "/cfg.json", JSON.stringify({ host: c.host, port: c.port, ssl: !isLocal(c.host), user: c.user, env: envPath(app), last_uid: c.last_uid, uidvalidity: c.uidvalidity, first_days: c.first_days }), 0o600);
    let txt = "";
    try { txt = toString($os.cmd("timeout", "170", "nice", "-n", "10", "python3", `${__hooks}/mail_in.py`, dir + "/cfg.json", dir + "/out").output()); }
    catch (err) { txt = JSON.stringify({ error: "Чтение почты не запустилось: " + String(err).slice(0, 200) }); }
    let r = null; try { r = JSON.parse(String(txt).trim().split("\n").pop()); } catch (_) { r = { error: "Чтение почты: непонятный ответ — " + String(txt).slice(0, 200) }; }
    const c2 = cfg(app); c2.last_check = nowIso();
    if (r.error) { c2.last_error = r.error; put(app, c2); return { error: r.error }; }
    const out = imp(app, c2, r.mails || []);
    c2.last_uid = r.last_uid || c2.last_uid; c2.uidvalidity = r.uidvalidity || c2.uidvalidity; c2.last_error = "";
    put(app, c2);
    out.more = !!r.more; return out;
  } finally {
    try { $os.removeAll(dir); } catch (_) {}
    st.set("vs_mail_lock", "0");
  }
}
function imp(app, c, mails) {
  const L = require(`${__hooks}/lib.js`), X = require(`${__hooks}/lib1965.js`);
  const col = app.findCollectionByNameOrId("inbox_files"); const res = { mails: 0, files: 0, queued: 0, unknown: 0, skipped: [] };
  const t = Date.now(); let i = 0;
  const W = require(`${__hooks}/lib1995.js`);
  mails.forEach((m) => {
    res.mails++; const ok = known(c, m.from); const subj = String(m.subject || "");
    // 1.9.95: какие письма читать — по слову в теме («Заявка» / «УПД» / «Чужая»); без слова — только строка в журнале
    const sk = W.kindBySubj(c, subj);
    if (sk === null) {
      res.ignored = (res.ignored || 0) + 1;
      c.log = [{ at: nowIso(), from: m.from, subject: subj.slice(0, 120), files: 0, what: "", known: ok, ignored: 1, skipped: "пропущено — в теме нет слова " + W.wordsLabel(c) }].concat(c.log || []).slice(0, 30);
      return;
    }
    const tname = (p) => p + (subj ? " — " + subj.replace(/[\\\/:*?"<>|]+/g, " ").slice(0, 80) : "") + ".txt";
    let list = (m.files || []).map((f) => ({ path: f.path, name: f.name }));
    if (sk === "fgn") {   // «Чужая»: 1.9.116 — PDF / фото во вложении = чужая заявка (в папку «Заявки», с пометкой 🤝); текст — строки выдачи, если в нём есть № заявки
      list = list.map((f) => ({ path: f.path, name: f.name, fz: true }));
      let tx = ""; try { tx = m.text ? toString($os.readFile(m.text)) : ""; } catch (_) {}
      if (m.text && (!list.length || W.fgnNumbers(tx).length)) list.push({ path: m.text, name: tname("Чужая"), text: true });   // с вложением — текст только если в нём № заявки
    } else if (!list.length && m.text) list.push({ path: m.text, name: tname("Письмо"), text: true });
    const got = [];
    list.forEach((f) => {
      const kind = f.fz ? "zay" : sk === "any" ? (f.text ? "zay" : kindOf(f.name, subj)) : sk;
      let no = "";
      if (kind === "fgn") no = W.fgnNumbers(toString($os.readFile(f.path))).join(", ");
      else { no = f.text ? "" : X.parseName(kind, f.name); if (!/\d/.test(no)) no = subjNo(subj) || no; }
      if (kind === "upd" && f.text && !/\d/.test(no)) no = W.updBrief(toString($os.readFile(f.path))).number || no;
      const r = new Record(col);
      r.set("kind", kind); r.set("file", $filesystem.fileFromPath(f.path));
      r.set("name", (f.name + " · ✉ " + (m.from || "?") + (ok ? "" : " ⚠")).slice(0, 300));
      r.set("number", String(no).slice(0, 120)); r.set("number_norm", X.normNo(no).slice(0, 120));
      r.set("note", ((f.fz ? "🤝 Чужая · " : "") + "✉ " + (m.from_name ? m.from_name + " <" + m.from + ">" : m.from) + (subj ? " · «" + subj + "»" : "") + (ok ? "" : " · ⚠ отправитель не в списке — прочитайте кнопкой, если это заявка")).slice(0, 1000));
      r.set("by_name", "✉ Почта"); r.set("result", null); r.set("ref", ""); r.set("ref_no", "");
      if (kind === "fgn") { r.set("status", ok ? "ready" : "new"); r.set("read_at", nowIso()); if (ok) res.fgn = (res.fgn || 0) + 1; else res.unknown++; }   // 1.9.95: ждёт «Записать выдачу»
      else if (ok) { r.set("status", "queued"); r.set("queued_at", new Date(t + i++).toISOString().replace("T", " ")); r.set("queued_by", "✉ Почта"); res.queued++; }
      else { r.set("status", "new"); res.unknown++; }
      app.saveNoValidate(r); res.files++; got.push((kind === "upd" ? "УПД " : kind === "fgn" ? "чужая " : f.fz ? "🤝 чужая заявка " : "заявка ") + (no || f.name));
    });
    (m.skipped || []).forEach((s) => res.skipped.push(s));
    c.log = [{ at: nowIso(), from: m.from, subject: subj.slice(0, 120), files: got.length, what: got.join(", ").slice(0, 300), known: ok, skipped: (m.skipped || []).join(", ").slice(0, 300) }].concat(c.log || []).slice(0, 30);
    try { L.log(app, null, "mail_in", "inbox_files", "", "✉ Письмо от " + (m.from || "?") + (subj ? " «" + subj.slice(0, 80) + "»" : "") + ": " + (got.length ? got.join(", ") : "нет PDF / фото / текста") + (ok ? "" : " · ⚠ отправитель не в списке"), {}); } catch (_) {}
  });
  return res;
}
// раз в минуту: пора ли проверять (интервал из настроек)
function tick(app) {
  const c = cfg(app); if (!c.on) return null;
  const last = c.last_check ? new Date(String(c.last_check).replace(" ", "T") + (/Z$/.test(c.last_check) ? "" : "Z")).getTime() : 0;
  if (last && Date.now() - last < (c.every || 5) * 60000 - 20000) return null;
  return check(app, false);
}
module.exports = { cfg, status, save, forget, check, tick, known, kindOf, subjNo, allowList };
