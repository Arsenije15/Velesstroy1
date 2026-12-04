/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.66 — выдача по снимку / тексту: «Заявка 7112: Геотекстиль500-1800м2 …» → предложение (заявка, позиция, сколько);
// выдаёт пользователь после проверки (обычная выдача /api/vs/request/issue), снимок прикладывается к заявкам как фото погрузки.
routerAdd("POST", "/api/vs/issue/parse", (e) => {
  const L = require(`${__hooks}/lib.js`); const a = L.requireRole(e, L.WRITE_ROLES);
  const b = e.requestInfo().body || {}; const X = require(`${__hooks}/lib1966.js`); const t0 = Date.now();
  let texts = [], src = "text", info = {};
  if (b.upload) {
    const rec = $app.findRecordById("request_ocr", L.str(b.upload));
    if (!L.isSuper(a) && rec.getString("uploaded_by") !== a.id) throw new ForbiddenError("Это не ваш файл.");
    const j = X.ocr($app, $app.dataDir() + "/storage/" + rec.collection().id + "/" + rec.id + "/" + rec.getString("file"), !!b.hand);
    texts = j.texts || []; src = j.src; info = { yandex: j.yandex || "", model: j.model || [], hand: !!b.hand, cropped: !!j.cropped, rot: j.rot || 0, warning: j.warning || "" };
  } else texts = [L.str(b.text).slice(0, 20000)];
  const p = X.proposal($app, texts, src);
  // 1.9.82: окно проверки открывается и без строк — с текстом снимка (можно исправить и разобрать заново) и причиной
  if (!p.rows && b.soft) {
    const best = texts.slice().sort((x, y) => String(y).length - String(x).length)[0] || "";
    const why = (src === "tesseract" && info.yandex ? "Yandex: " + info.yandex + ". " : "") + (src === "text" ? "Не нашёл строк вида «Заявка 7112: материал - 1800 м2»." :
      String(best).trim() ? "На снимке не нашёл строк вида «Заявка 7112: материал - количество» — исправьте текст ниже или добавьте заявку и строки вручную." : "Текст на снимке не прочитан — впишите его ниже или добавьте заявку и строки вручную.");
    return e.json(200, { src, groups: [], rows: 0, text: String(best).slice(0, 20000), info, warning: info.warning || "", reason: why, upload: L.str(b.upload), ms: Date.now() - t0 });
  }
  if (!p.rows && info.warning) throw new BadRequestError("📷 " + info.warning + " На снимке не нашёл строк вида «Заявка 7112: материал - количество».");
  if (!p.rows) throw new BadRequestError(src === "text" ? "Не нашёл строк вида «Заявка 7112: материал - 1800 м2»." : "На снимке не нашёл строк вида «Заявка 7112: материал - количество». Текст должен быть на снимке целиком.");
  p.ms = Date.now() - t0; p.info = info; if (info.warning) p.warning = info.warning; p.upload = L.str(b.upload);
  try { L.log($app, a, "issue_parse", "requests", "", "📷 Выдача " + (src === "text" ? "по тексту" : "по снимку (" + src + ")") + ": заявки " + p.groups.map((g) => g.no).join(", ") + ", строк " + p.rows, {}); } catch (_) {}
  return e.json(200, p);
}, $apis.requireAuth("users"));

// 1.9.82: окно проверки выдачи — заявка по номеру и одна строка заново
routerAdd("POST", "/api/vs/issue/req", (e) => {
  const L = require(`${__hooks}/lib.js`); L.requireRole(e, L.WRITE_ROLES);
  return e.json(200, require(`${__hooks}/lib1966.js`).findGroup($app, L.str((e.requestInfo().body || {}).no)));
}, $apis.requireAuth("users"));
routerAdd("POST", "/api/vs/issue/row", (e) => {
  const L = require(`${__hooks}/lib.js`); L.requireRole(e, L.WRITE_ROLES); const b = e.requestInfo().body || {};
  return e.json(200, require(`${__hooks}/lib1966.js`).matchRow($app, L.str(b.request), L.str(b.text).slice(0, 2000)));
}, $apis.requireAuth("users"));
