/// <reference path="../pb_data/types.d.ts" />
// 1.9.72: ОМТС — «барабан» PDF заявок Монтажа: исходный PDF, результат (вписаны поставщик/УПД/дата, № заявки, подпись), строки по PID
migrate((app) => {
  app.save(new Collection({
    type: "base", name: "omts_docs", listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "file", type: "file", maxSelect: 1, maxSize: 52428800, mimeTypes: ["application/pdf"] },
      { name: "out", type: "file", maxSelect: 1, maxSize: 104857600, mimeTypes: ["application/pdf"] },
      { name: "name", type: "text", max: 300 }, { name: "number", type: "text", max: 100 },
      { name: "status", type: "select", maxSelect: 1, values: ["new", "checked", "signed", "error"] }, { name: "err", type: "text", max: 1000 },
      { name: "rows", type: "json", maxSize: 2000000 }, { name: "geom", type: "json", maxSize: 200000 },
      { name: "by_name", type: "text", max: 200 }, { name: "created_by", type: "text", max: 40 },
      { name: "signed_by", type: "text", max: 200 }, { name: "signed_at", type: "date" },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false }, { name: "updated", type: "autodate", onCreate: true, onUpdate: true },
    ],
  }));
}, (app) => { try { app.delete(app.findCollectionByNameOrId("omts_docs")); } catch (_) {} });
