/// <reference path="../pb_data/types.d.ts" />
// 1.9.89: код получателя для отгрузки (сам код скрыт от API), ссылка водителю, SMS (SMS.ru) — журнал и ссылки «история заявок»
const ADM = '@request.auth.id != "" && @request.auth.scope = "" && @request.auth.role = "admin"';
migrate((app) => {
  const s = app.findCollectionByNameOrId("request_shipments");
  if (!s.fields.getByName("pickup_code")) s.fields.add(new TextField({ name: "pickup_code", max: 10, hidden: true }));
  if (!s.fields.getByName("pickup_tries")) s.fields.add(new NumberField({ name: "pickup_tries", hidden: true }));
  if (!s.fields.getByName("pickup_on")) s.fields.add(new BoolField({ name: "pickup_on" }));
  if (!s.fields.getByName("received_name")) s.fields.add(new TextField({ name: "received_name", max: 200 }));
  if (!s.fields.getByName("received_via")) s.fields.add(new TextField({ name: "received_via", max: 20 }));
  app.save(s);
  const l = app.findCollectionByNameOrId("share_links");
  if (!l.fields.getByName("kind")) l.fields.add(new TextField({ name: "kind", max: 20 }));
  app.save(l);
  const r = app.findCollectionByNameOrId("requests");
  if (!r.fields.getByName("sms_order_at")) r.fields.add(new TextField({ name: "sms_order_at", max: 40 }));
  app.save(r);
  app.save(new Collection({
    type: "base", name: "sms_log", listRule: ADM, viewRule: ADM, createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "kind", type: "text", max: 20 }, { name: "phone", type: "text", max: 40 }, { name: "text", type: "text", max: 2000 },
      { name: "status", type: "text", max: 20 }, { name: "error", type: "text", max: 500 }, { name: "parts", type: "number" }, { name: "cost", type: "number" },
      { name: "request", type: "text", max: 40 }, { name: "shipment", type: "text", max: 40 }, { name: "month", type: "text", max: 7 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false },
    ],
    indexes: ["CREATE INDEX idx_sms_month ON sms_log (month)", "CREATE INDEX idx_sms_req ON sms_log (request)"],
  }));
  app.save(new Collection({
    type: "base", name: "hist_links", listRule: null, viewRule: null, createRule: null, updateRule: null, deleteRule: null,
    fields: [
      { name: "phone_key", type: "text", max: 20 }, { name: "token", type: "text", max: 40 }, { name: "views", type: "number" }, { name: "last_view", type: "text", max: 40 },
      { name: "created", type: "autodate", onCreate: true, onUpdate: false },
    ],
    indexes: ["CREATE UNIQUE INDEX idx_hist_phone ON hist_links (phone_key)", "CREATE UNIQUE INDEX idx_hist_token ON hist_links (token)"],
  }));
}, (app) => {
  ["sms_log", "hist_links"].forEach((n) => { try { app.delete(app.findCollectionByNameOrId(n)); } catch (_) {} });
  try { const s = app.findCollectionByNameOrId("request_shipments"); ["pickup_code", "pickup_tries", "pickup_on", "received_name", "received_via"].forEach((f) => s.fields.removeByName(f)); app.save(s); } catch (_) {}
  try { const l = app.findCollectionByNameOrId("share_links"); l.fields.removeByName("kind"); app.save(l); } catch (_) {}
  try { const r = app.findCollectionByNameOrId("requests"); r.fields.removeByName("sms_order_at"); app.save(r); } catch (_) {}
});
