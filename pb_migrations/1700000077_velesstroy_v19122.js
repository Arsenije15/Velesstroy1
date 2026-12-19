/// <reference path="../pb_data/types.d.ts" />
// 1.9.122: «📓 Дневник работы» — только сотрудники в программе; по ссылке «Поиск» (и любой другой) не виден (решение Арсы 19.12: отдельная тема).
const READ_OLD = '@request.auth.id != "" && @request.auth.active = true && @request.auth.role != "coord" && (@request.auth.scope = "" || @request.auth.scope = "find")';
const READ = '@request.auth.id != "" && @request.auth.active = true && @request.auth.role != "coord" && @request.auth.scope = ""';
migrate((app) => {
  const c = app.findCollectionByNameOrId("work_log"); c.listRule = READ; c.viewRule = READ; app.save(c);
}, (app) => {
  const c = app.findCollectionByNameOrId("work_log"); c.listRule = READ_OLD; c.viewRule = READ_OLD; app.save(c);
});
