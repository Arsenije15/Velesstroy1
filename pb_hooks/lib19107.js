/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.107 — защита от невозможных количеств (после падения сервера 12.12: память кончилась после ручного ввода огромных чисел).
// Любое сохранение (форма, быстрый ввод, выдача, импорт, API) — до записи: больше MAX или не число → отказ с понятным текстом.
// Большое, но возможное (от WARN) — только предупреждение в просмотре быстрого ввода. Старые записи не трогаем, если число не меняли.
const MAX = 10000000, WARN = 100000;
const FIELDS = { request_items: ["qty_ordered", "qty_issued"], foreign_issues: ["qty", "ordered", "issued_after"], leftovers: ["qty", "issued"], reservations: ["qty"], smap_takes: ["qty"] };
const fmt = (v) => (isFinite(v) ? String(Math.round(v * 1000) / 1000).replace(/\B(?=(\d{3})+(?!\d))/g, " ") : String(v));
function bad(v) { return typeof v !== "number" || !isFinite(v) || Math.abs(v) > MAX; }
function guard(e) {
  const r = e.record, fs = FIELDS[r.collection().name] || [], o = r.isNew() ? null : r.original();
  fs.forEach((f) => {
    const v = r.getFloat(f);
    if (!bad(v)) return;
    if (o && o.getFloat(f) === v) return;   // старое значение не меняли — не мешаем работать с записью
    throw new BadRequestError("Количество «" + fmt(v) + "» — невозможно большое (больше " + fmt(MAX) + "). Проверьте число — ничего не записано.");
  });
}
module.exports = { MAX, WARN, FIELDS, bad, guard, fmt };
