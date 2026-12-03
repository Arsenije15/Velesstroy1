/// <reference path="../pb_data/types.d.ts" />
// 1.9.78: флажок карты знает свою приёмку — материалы УПД, номер УПД и фото груза берутся из неё (и фото, добавленные позже)
migrate((app) => {
  const c = app.findCollectionByNameOrId("smap_flags"), rc = app.findCollectionByNameOrId("receipts");
  if (!c.fields.getByName("receipt")) c.fields.add(new RelationField({ name: "receipt", collectionId: rc.id, maxSelect: 1, cascadeDelete: false }));
  if (!c.fields.getByName("src_ph")) c.fields.add(new JSONField({ name: "src_ph", maxSize: 50000 }));   // какие фото приёмки уже скопированы (без повторов)
  const it = c.fields.getByName("items"); if (it) it.maxSize = 400000;   // УПД бывают на 150+ строк
  c.addIndex("idx_smap_flags_rcp", false, "receipt", "");
  app.save(c);
}, (app) => {
  const c = app.findCollectionByNameOrId("smap_flags");
  c.removeIndex("idx_smap_flags_rcp"); c.fields.removeByName("receipt"); c.fields.removeByName("src_ph"); app.save(c);
});
