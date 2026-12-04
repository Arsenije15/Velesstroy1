/// <reference path="../pb_data/types.d.ts" />
// 1.9.80: «Быстро» — тоннель погрузки с телефона, пропуск ждёт печати на компьютере; общее фото заявки (на все её позиции на машине)
migrate((app) => {
  const rf = app.findCollectionByNameOrId("request_files");
  const k = rf.fields.getByName("kind");
  if (k && k.values.indexOf("general") < 0) { k.values = k.values.concat(["general"]); app.save(rf); }
  const p = app.findCollectionByNameOrId("passes"), sh = app.findCollectionByNameOrId("request_shipments");
  if (!p.fields.getByName("print_wait")) p.fields.add(new BoolField({ name: "print_wait" }));        // ждёт печати на компьютере
  if (!p.fields.getByName("printed_at")) p.fields.add(new TextField({ name: "printed_at", max: 40 }));
  if (!p.fields.getByName("printed_name")) p.fields.add(new TextField({ name: "printed_name", max: 200 }));
  if (!p.fields.getByName("shipment")) p.fields.add(new RelationField({ name: "shipment", collectionId: sh.id, maxSelect: 1, cascadeDelete: false }));
  if (!p.fields.getByName("src")) p.fields.add(new TextField({ name: "src", max: 20 }));
  p.addIndex("idx_pass_pw", false, "print_wait", "");
  app.save(p);
}, (app) => {
  const p = app.findCollectionByNameOrId("passes");
  p.removeIndex("idx_pass_pw");
  ["print_wait", "printed_at", "printed_name", "shipment", "src"].forEach((n) => { try { p.fields.removeByName(n); } catch (_) {} });
  app.save(p);
});
