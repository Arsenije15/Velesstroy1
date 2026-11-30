/// <reference path="../pb_data/types.d.ts" />
// 1.9.69: заявки, уже переданные в учёт, у которых не указан «Сформированный расходный документ», — ставим «номер заявки от дата передачи в учёт».
// Заполненные вручную не трогаем, завершённый учёт не трогаем.
migrate((app) => {
  app.db().newQuery(
    "UPDATE request_items SET issue_doc = (SELECT q.number || ' от ' || strftime('%d.%m.%Y', q.uchet_at, '+180 minutes') FROM requests q WHERE q.id = request_items.request) " +
    "WHERE COALESCE(issue_doc, '') = '' AND request IN (SELECT id FROM requests WHERE uchet_status = 'in_uchet' AND COALESCE(uchet_at, '') != '' AND COALESCE(number, '') != '')"
  ).execute();
}, (app) => {});
