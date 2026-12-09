# VELESSTROY — skladišna aplikacija (Miloš)

Odgovaraj na **srpskom latinicom**, kratko, prvo odgovor. Tekst u samoj aplikaciji je na **ruskom**.

## Šta je ovo
- Server: PocketBase (JS hooks) — `pb_hooks/` (rute i hookovi `vNNNN.pb.js`, logika u `libNNNN.js`, Python čitači `ocr_*.py`, `to_md.py`), migracije `pb_migrations/`.
- Klijent: jedan fajl `pb_public/index.html` (plus `s.html`, `t.html`, `v.html`, `z.html`, `r.html` — stranice za linkove).
- **1.9.101: delovi van osnove su u `pb_public/m/<deo>.js`** (karta, pult, zadaci, Монтаж, ОМТС, kalkulator, prevodilac, Незакрытое, Дневник…). U `index.html` za njih stoje samo zamene `function X(){return modRun.call(this,"deo","X",arguments)}` — funkciju menjati u `m/<deo>.js`, ne u index.html. Novu funkciju za deo dodati u njegov fajl; ako je zove osnova — dodati i zamenu u index.html. Deo se učitava sam (`modNeed("deo")`) kad se otvori; uspavan deo (💤) se ne preuzima. Posle izmene: `node --check pb_public/m/<deo>.js`.
- Produkcija: Reg.ru VPS, https://194-67-116-206.sslip.io, folder `/root/velesstroy`, program u `/opt/velesstroy`.
- Komanda za ažuriranje (uvek u jednom redu):
  `cd /root/velesstroy && git pull && bash install.sh`

## Pravila rada (Miloševa, stalna)
- **Danju se u aplikaciji ništa ne menja.** Zahteve iz dana staviti na spisak; radi se uveče ili kad Miloš da komandu («kreni», «krećemo»).
- **Nikakve blokade** — upozorenje / podsetnik da, zabrana ne (osim gde je izričito traženo).
- Sve što se održava (spiskovi, polja, pravila) mora moći da se menja **u samoj aplikaciji**.
- Svaki izvoz — tabela u boji, uredna, za rukovodstvo («pregledno i jasno»).
- Ne raditi: Telegram monitor, uvoz arhive od 50 GB, zamenu GitHub tokena (odluka 04.12).
- Tajne: ključ Yandex API samo u fajlu na serveru (`backup_state/ai.env`, 0600), nikad u browser, chat ili repo. GitHub token se **nikad** ne upisuje u repo, CLAUDE.md ni u fajlove.

## Pre svake objave (obavezno, za svaku verziju)
1. Pun regresioni lanac testova — u poruci napisati prošlo/palo.
2. Za svaku novu funkciju bar jedan **test ukrštanja** sa postojećim (izvoz, štampa, pomoćnik, backup, osvežavanje…).
3. Kratak pregled izmena.
4. Eksplicitan red **«Nije testirano»** — šta zavisi od provere sa pravim podacima.
5. Ako nešto padne — **ne objavljivati**, nego reći.
Postupak: skill `objava-verzije` (`.claude/skills/objava-verzije/SKILL.md`). Testovi i lanac: folder `tests/` (uputstvo u `tests/README.md`).

## PocketBase JSVM — zamke
- Konstante na nivou modula u `*.pb.js` **nisu vidljive** u handlerima — pomoćne funkcije u `libNNNN.js`, učitavati sa `require(`${__hooks}/libNNNN.js`)`.
- `$app.runInTransaction(tx => …)`; `routerAdd(…, $apis.requireAuth("users"))`; uloge preko `L.requireRole(e, [...])`.
- Linkovi-odeljci (`scope`: zay, mz, skk…) prolaze kroz filter u `v1910.pb.js` — nova ruta za njih mora tamo u listu.
- `app.store()` — keš između zahteva čuvati kao **JSON string**.
- Izmena hook fajla restartuje PB u razvoju.

## Konvencije
- Nova verzija 1.9.NN → `pb_hooks/libNNNN.js` + `pb_hooks/vNNNN.pb.js` (+ migracija `pb_migrations/17000000xx_velesstroy_vNNNN.js` ako menja šemu); komentari u kodu na ruskom sa oznakom verzije.
- `pb_hooks/ai_guide.md` — priručnik za pomoćnika u aplikaciji: dopuniti za svaku novu funkciju.
- Pretraga materijala: reči u bilo kom redu, prečnik (f18 = ф18 = Ø18), opseg «25-60».
