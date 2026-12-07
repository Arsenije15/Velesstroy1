/// <reference path="../pb_data/types.d.ts" />
// 1.9.93: при закрытии заявки (своей и чужой) — откуда взят материал: партия (флажок) / приход, по позиции; можно несколько с количеством
migrate((app) => {
  const c = app.findCollectionByNameOrId("request_items");
  if (!c.fields.getByName("src")) c.fields.add(new JSONField({ name: "src", maxSize: 20000 }));
  if (!c.fields.getByName("src_text")) c.fields.add(new TextField({ name: "src_text", max: 2000 }));
  app.save(c);
}, (app) => {
  const c = app.findCollectionByNameOrId("request_items");
  ["src", "src_text"].forEach((n) => { const f = c.fields.getByName(n); if (f) c.fields.removeById(f.id); });
  app.save(c);
});
