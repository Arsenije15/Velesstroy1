/// <reference path="../pb_data/types.d.ts" />
// 1.9.95: письмо «Чужая» (✉ Почта) — в папке как kind = "fgn": строки выдачи по чужим заявкам, ждут «Записать выдачу»
migrate((app) => {
  const c = app.findCollectionByNameOrId("inbox_files");
  const f = c.fields.getByName("kind");
  if (f && f.values.indexOf("fgn") < 0) { f.values = f.values.concat(["fgn"]); app.save(c); }
}, (app) => {
  const c = app.findCollectionByNameOrId("inbox_files");
  const f = c.fields.getByName("kind");
  if (f && f.values.indexOf("fgn") >= 0) { f.values = f.values.filter((x) => x !== "fgn"); app.save(c); }
});
