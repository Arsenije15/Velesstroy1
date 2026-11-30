/// <reference path="../pb_data/types.d.ts" />
// 1.9.70: фото отгрузки — копия в каждую заявку сборной машины (поле src = id исходного фото, чтобы не было повторов).
// Уже загруженные фото сборных отгрузок разносятся по заявкам один раз здесь же.
migrate((app) => {
  const c = app.findCollectionByNameOrId("request_files");
  if (!c.fields.getByName("src")) { c.fields.add(new TextField({ name: "src", max: 40 })); }
  c.indexes = (c.indexes || []).filter((x) => x.indexOf("idx_rf_src") < 0).concat(["CREATE INDEX idx_rf_src ON request_files (src)"]);
  app.save(c);
  const R = arrayOf(new DynamicModel({ id: "", request: "", requests: "" }));
  app.db().newQuery("SELECT id, COALESCE(request,'') AS request, COALESCE(requests,'') AS requests FROM request_shipments WHERE COALESCE(requests,'') NOT IN ('','[]','null') ORDER BY created DESC LIMIT 3000").all(R);
  const col = app.findCollectionByNameOrId("request_files");
  JSON.parse(JSON.stringify(R)).forEach((s) => {
    let ids = []; try { ids = JSON.parse(s.requests || "[]") || []; } catch (_) {}
    if (s.request && ids.indexOf(s.request) < 0) ids.unshift(s.request);
    let files = []; try { files = app.findRecordsByFilter("request_files", "shipment = {:s} && kind = 'shipment' && src = ''", "created", 0, 0, { s: s.id }); } catch (_) {}
    files.forEach((f) => {
      ids.filter((rid) => rid && rid !== f.getString("request")).forEach((rid) => {
        try {
          if (app.findRecordsByFilter("request_files", "request = {:r} && src = {:x}", "", 1, 0, { r: rid, x: f.id }).length) return;
          app.findRecordById("requests", rid);
          const n = new Record(col);
          n.set("request", rid); n.set("shipment", s.id); n.set("kind", "shipment"); n.set("src", f.id);
          n.set("uploaded_by", f.getString("uploaded_by")); n.set("comment", f.getString("comment"));
          n.set("file", $filesystem.fileFromPath(app.dataDir() + "/storage/" + f.baseFilesPath() + "/" + f.getString("file")));
          app.save(n);
        } catch (_) {}
      });
    });
  });
}, (app) => {});
