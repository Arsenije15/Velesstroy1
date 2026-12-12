/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.107 — невозможные количества не записываются (любой путь сохранения)
onRecordCreate((e) => { require(`${__hooks}/lib19107.js`).guard(e); e.next(); }, "request_items", "foreign_issues", "leftovers", "reservations", "smap_takes");
onRecordUpdate((e) => { require(`${__hooks}/lib19107.js`).guard(e); e.next(); }, "request_items", "foreign_issues", "leftovers", "reservations", "smap_takes");
