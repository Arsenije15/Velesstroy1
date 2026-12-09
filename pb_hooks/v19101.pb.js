/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.101 — части программы в pb_public/m/*.js (грузятся, только когда раздел открывают).
// «no-cache»: телефон каждый раз спрашивает «не изменился ли файл?» — если нет, сервер отвечает коротко (304), файл берётся из памяти телефона.
routerUse((e) => {
  if (e.request.url.path.indexOf("/m/") === 0) e.response.header().set("Cache-Control", "no-cache");
  return e.next();
});
