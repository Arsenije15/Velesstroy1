/// <reference path="../pb_data/types.d.ts" />
// 1.9.75: «барабан» ОМТС — заявки Монтажа из программы (без PDF): вид записи и ссылка на заявку
migrate((app) => {
  const c = app.findCollectionByNameOrId("omts_docs");
  c.fields.add(new SelectField({ name: "kind", maxSelect: 1, values: ["pdf", "app"] }));
  c.fields.add(new TextField({ name: "request", max: 40 }));
  c.addIndex("idx_omts_req", false, "request", "");
  app.save(c);
}, (app) => {
  const c = app.findCollectionByNameOrId("omts_docs");
  c.removeIndex("idx_omts_req"); c.fields.removeByName("kind"); c.fields.removeByName("request"); app.save(c);
});
