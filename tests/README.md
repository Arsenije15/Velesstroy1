# Testovi VELESSTROY (regresioni lanac)

Ovo je ceo paket testova koji se pušta pre svake objave (vidi `CLAUDE.md` i `.claude/skills/objava-verzije/SKILL.md`).
Testovi rade nad lokalnim test serverom PocketBase (port 8099) koji svaki put počinje od prazne baze.

## Šta je unutra
- `restart.sh` — briše test bazu, pušta migracije, pravi superusera `root@t.local` i pokreće PocketBase sa hookovima iz repoa (`R=…`).
- `regress.py` — osnovni test; pravi korisnike i upisuje njihove tokene u `ctx.json` (ne ide u repo).
- `ui*.py` — po jedan test za svaku verziju (Playwright + API). `ui1991.py`, `ui1992.py` — 1.9.91–1.9.93. `ui1994m.py` — ✉ Počta za zajavke (lažni IMAP na 127.0.0.1, ne traži fajlove sa strane). `ui1995.py` — pošta po reči u temi («Заявка» / «УПД» / «Чужая»), 🔔. `ui1996.py` — «📝 Текст из файла» i smanjivanje fotografija. `ui1997.py` — tabela u pismu iz Yandex/Outlook, «→ Заявка текстом» za PDF/foto. `ui1998.py` — «⚡ Быстро закрыть» (lažni AI na 127.0.0.1:8096). `ui1999.py` — «🕳 Незакрытое» i «🧠 Дневник». `ui19100.py` — 1.9.100 «💤 Функции» (spavanje i buđenje; osnova i link-korisnik dok sve spava). Test server se pokreće sa `VS_SLEEP_NONE=1` (restart.sh): u testu «po defaultu» ništa ne spava, jer stari testovi otvaraju sve delove; pravi server bez te promenljive — po defaultu spava 17 funkcija. `ui19101.py` — 1.9.101 podela programa (delovi u `pb_public/m/`, učitavanje tek kad se otvore, uspavano se ne preuzima, Монтаж). Čita fajlove iz `$R` (podrazumevano /home/claude/vs_snap). `ui19102.py` — 1.9.102 tuđe zajavke odvojeno, PDF 7431 (kolona dobavljača, 4 cifre, dobavljač), МПЗ tent, zatvaranje bez lažnog «Нужно фото», flažice u kartici. `ui19103.py` — 1.9.103 brzi unos tuđih zajavki (paste iz Excel-a, nove zajavke/pozicije), čist Excel i «📋 Копировать». `ui19104.py` — 1.9.104 «Только завести», svoje se ne dupliraju, 🔎 izdavanje po broju, tabela u starom prozoru, limit 2000, pošta po korenu reči. `ui19105.py` — 1.9.105 «📄 Из PDF»: 3 spojena PDF-a (zmix43/31/28.pdf, FIXTURES.txt), poređenje sa ručno proverenim zmix_expected.json. `ui19106.py` — 1.9.106 skenovi u «📄 Из PDF»: provera okom sa slikom reda (z7227scan.pdf), precrtana poz. 25. `ui19107.py` — 1.9.107 posle pada servera: nemoguće količine (>10 000 000) se ne upisuju nijednim putem, memorija pod opterećenjem < 800 MB, install.sh swap/vs-diag/ograničenja službe. `ui19108.py` — 1.9.108 teško prepoznavanje (OCR) jedno po jedno, u jednoj niti (omotač $APP/bin/python3), laki skriptovi ne čekaju. `ui19109.py` — 1.9.109 «📥 Вечерний отчёт» (izdato kod kolega → žurnal sa «Откуда»; nema zajavke → «⏳ Ждут заявки», upisuje se samo kad se zajavka zavede), bez dupliranja pri ponovnom lepljenju. `ui19110.py` — 1.9.110 «💬 Чат склада» (lepljenje prepiske WhatsApp iOS/Android i Telegram, izdavanje → 📥 sa autorom kao «кто выдал», zadaci → 📌 dnevnik, fajlovi → folderi, reči-zadaci u app, Excel). `ui19111.py` — 1.9.111: «пропуск 7401 поз 1,2» iz chata → черновик, ✨ čišćenje foto/PDF (kopija pored, okretanje), «📤 Для Claude» za dan, skenovi: više zajavki u jednom paketu → svaka svoja grupa (fixture ztwoscan.pdf), ⟲ ⟳. `ui19112.py` — 1.9.112 `/sverka.html` sverka UPD EKO ↔ Входной контроль u browseru (sintetički fajlovi, bez fixture-a). `ui19113.py` — 1.9.113 treće okno «1С» na `/sverka.html` (1С ↔ ВК, «Пройден ВК», 1С ↔ ЕСО), podrazumevano bez isključenih materijala; «📥 Вечерний отчёт»: «выдано» = ukupno na listu, upisuje se razlika (i za «⏳ Ждут заявки»); ЕСО/ВК fajlove pravi kodom iz `ui19112.py`. `ui19114.py` — 1.9.114 «📥 УПД за день» (tekst → PDF A/B → «Принять»: prijemke, stranice PDF, mesto/primio, kratka prijemka) + sverka: «Не считать поставщиков», «✕ убрать», odgovorni iz ЖВК. `ui19115.py` — 1.9.115 «📥 УПД за день» posle greške 016/33546: kolone po zaglavlju (tabela «| … |», «—» = prazno), ⚠ provera reda (ne ulazi u «Принять всё», prima se drugim klikom), materijali na tap, «📂 Файлы» (.txt + PDF odjednom, PDF po imenu), «↻ Принять заново». `ui19116.py` — 1.9.116: zajavka drugog obrasca (НЭЛТ, dve kolone naziva) — «＋ Чужая заявка» / «Заполнить со скана» pada na čitač «📄 Из PDF»; pismo «Чужая» sa PDF-om → zajavka u fasciklu (🤝, kladovac u formi); tekst bez № zajavke ne ide u izdavanje. `ui19120.py` — 1.9.120: link «Поиск» (scope find, samo čitanje: pretraga bez otvaranja kartica, «📝 Заявка по ПИД» → PDF bez broja i potpisa, svi УПД po PID-u na izbor; «📓 Дневник» — piše admin, link samo čita i gleda slike), dugme «🔄 Обновить программу» (fajl-zahtev update.request, status iz update.done/version.txt). `ui19121.py` — 1.9.121 «🕳 Пропущено» za N dana: УПД bez slike tereta (ni u prihodu ni u prijemci), zajavke sa izdavanjem bez propuska / bez slike / ostatak po poziciji, tuđe se ne broje, Excel 2 lista. `ui19116z.py` — 1.9.116 «🧾 УПД → ЖВК» (zhvk.html): УПД Excel ЭДО (2 lista), specifikacija → šifra, ЖВК → bez duplikata, kolone ЖВК, kopiranje/Excel, PDF samo sa ulazom.
- `chain.sh` — ceo lanac, test po test (~80 min), rezultati u `chain.out`; `chk_chain.py` — sažetak (koji test nije prošao sve).
- `FIXTURES.txt` — fajlovi koje neki testovi čitaju (prave zajavke, UPD, slike) a **nisu** u repou.

## Novi nalog / novi razgovor — najkraće
Uploadovati zip sa test fajlovima, raspakovati u `/home/claude/fixtures`, pa `bash tests/setup_novi_nalog.sh` (sve ispod radi sam).
Očekivano: sve prolazi osim regress 2 (foto UPD 6232 je zamena), 1.9.32 (nema СИЗ tabele), 1.9.33 3 (posledica 1.9.32; sam prolazi), 1.9.63 (fale 2 zajavke).

## Priprema (jednom, u radnom prostoru u oblaku)
```
mkdir -p /home/claude/pbtest /home/claude/bk && cp tests/* /home/claude/pbtest/
cd /home/claude/pbtest && curl -fsSLo pb.zip https://github.com/pocketbase/pocketbase/releases/download/v0.39.10/pocketbase_0.39.10_linux_amd64.zip && unzip -o pb.zip pocketbase && chmod +x pocketbase
pip install --break-system-packages playwright openpyxl xlrd requests "moto[server]" && python3 -m playwright install --with-deps chromium
```
- `rclone` (isti kao na serveru, v1.68.2) u `/home/claude/bk/rclone` — lanac pravi lažni S3 (moto, port 5000) i lažni Yandex Disk (WebDAV, port 5001) za testove kopije.
- Čitači PDF / skenova traže `tesseract-ocr` (rus+eng), `poppler-utils`, `opencv-python`, `pdfplumber` — isto što `install.sh` stavlja na server.

## Pokretanje
```
cd /home/claude/pbtest && rm -rf /home/claude/vs_snap && cp -r <repo> /home/claude/vs_snap && rm -rf chain.out backup_state o_*.txt && R=/home/claude/vs_snap bash chain.sh; python3 chk_chain.py
```
Lanac uvek nad **snimkom** koda (`vs_snap`), da se fajlovi ne menjaju dok traje. Jedan test: `bash restart.sh && python3 regress.py && python3 ui1992.py`.

## Pravila
- Nikad ključevi ni tokeni u testovima: Yandex / SMS / S3 su lažni serveri na 127.0.0.1.
- `ctx.json`, `pb_data/`, `backup_state/`, `o_*.txt`, `chain.out` se ne čuvaju u repou.
- Nova verzija → nov `uiNNNN.py` + dodati ga na kraj spiska u `chain.sh`.
