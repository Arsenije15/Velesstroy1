/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.130 — «🧾 УПД → ЖВК»: спецификация в PDF («Печатная форма … Спецификация №… от …») читается сервером (spec_pdf.py).
// Тот же маршрут /api/vs/zhvk/pdf: поле kind=spec — сразу спецификация; PDF в зоне «УПД», где нет ни № УПД, ни позиций,
// но есть «Спецификация №» — тоже читаем как спецификацию (Кристина часто кладёт всё в одну зону).
function spec(path) {
  let txt = "";
  try { txt = toString($os.cmd("timeout", "120", "nice", "-n", "10", "python3", `${__hooks}/spec_pdf.py`, path).output()); }
  catch (err) { throw new BadRequestError("Чтение спецификации не запустилось на сервере: " + String(err).slice(0, 160)); }
  let j; try { j = JSON.parse(txt); } catch (_) { throw new BadRequestError("Спецификация не прочиталась — загрузите её Excel."); }
  if (j.error) throw new BadRequestError(j.error);
  if (!(j.rows || []).length) throw new BadRequestError("В PDF не нашёл таблицу спецификации (строка номеров колонок «1 2 3 …»). Загрузите Excel спецификации.");
  return j;
}
module.exports = { spec };
