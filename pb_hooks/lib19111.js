/// <reference path="../pb_data/types.d.ts" />
// VELESSTROY 1.9.111 — «✨ Очистить» файл из чата: фото / PDF с телефона → читаемая копия рядом (обрезать лист, убрать тень, контраст, поворот).
// Бесплатно, на сервере: pb_hooks/ocr_clean.py (OpenCV). Через общую очередь распознавания (1.9.108) — не грузит оба процессора.
function cleanChat(app, auth, L, b) {
  const r = app.findRecordById("chat_msgs", L.str(b.id)), f = L.str(b.file), rot = [0, 90, 180, 270].indexOf(+b.rot) >= 0 ? +b.rot : 0;
  const files = r.getStringSlice("files") || [];
  if (files.indexOf(f) < 0) throw new BadRequestError("Файла нет в сообщении.");
  if (files.length >= 10) throw new BadRequestError("В сообщении уже 10 файлов — удалите лишние.");
  const ext = (f.match(/\.(\w+)$/) || ["", ""])[1].toLowerCase();
  if (["pdf", "jpg", "jpeg", "png", "webp", "bmp", "tif", "tiff", "heic"].indexOf(ext) < 0) throw new BadRequestError("Очистить можно фото или PDF.");
  const src = app.dataDir() + "/storage/" + r.collection().id + "/" + r.id + "/" + f;
  const base = f.replace(/_[a-z0-9]{10}(\.\w+)$/i, "").replace(/\.\w+$/, "").replace(/^чисто_/, "").slice(0, 60);
  const tmp = $os.tempDir() + "/vsclean_" + r.id + "_" + Date.now() + (ext === "pdf" ? ".pdf" : ".jpg");
  let j = null, last = "";
  const py = ["python3", app.dataDir() + "/../venv/bin/python3"];
  for (let i = 0; i < py.length && !j; i++) {
    try { j = JSON.parse(toString($os.cmd("timeout", "900", py[i], `${__hooks}/ocr_clean.py`, src, tmp, String(rot)).output())); } catch (err) { last = String(err).slice(0, 150); }
  }
  if (!j) throw new BadRequestError("Очистка не запустилась на сервере — выполните команду обновления. " + last);
  if (j.error) throw new BadRequestError(j.error);
  const nf = $filesystem.fileFromPath(tmp); nf.name = "чисто_" + base + (rot ? "_" + rot : "") + (ext === "pdf" ? ".pdf" : ".jpg");
  r.set("files+", nf); app.save(r);
  try { $os.remove(tmp); } catch (_) {}
  const saved = r.getStringSlice("files"), name = saved[saved.length - 1];
  L.log(app, auth, "chat", "chat_msgs", r.id, "💬 Чат: ✨ очищенная копия «" + name + "» (стр. " + j.pages + (rot ? ", поворот " + rot + "°" : "") + ")", {});
  return { ok: true, name: name, pages: j.pages, warped: j.warped };
}
module.exports = { cleanChat };
