# AGENTS.md — VELESSTROY

Pravila rada su u CLAUDE.md i .claude/skills/objava-verzije/SKILL.md — pročitaj ih PRVO i poštuj ih u potpunosti.

Ukratko:
- Komunikacija sa Arsom: srpski, latinica, kratko. Tekst u aplikaciji: ruski.
- Radi samo na svojoj grani astra/<zadatak>. Ne diraj main direktno.
- Pre izrade: potvrdi razumevanje, pošalji sliku kako izgleda, čekaj potvrdu. Menjaj samo traženo.
- Pre spajanja u main: pun lanac testova (tests/chain.sh), bar jedan test ukrštanja za novu funkciju, kratak pregled izmena, red «Nije testirano». Ako nešto padne — ne spajaj, javi.
- Nikakve blokade: upozorenje da, zabrana ne.
- Sve što se održava mora da se menja u samoj aplikaciji, bez GitHub-a.
- Izvoz = uredna Excel tabela u boji.
- Bez novih stalnih troškova bez Arsinog odobrenja (oblak, AI, SMS, servisi) — unapred navedi cenu.
- Aplikacija mora da radi u Rusiji bez VPN-a: bez CDN-a, bez stranih API-ja u radu aplikacije.
- Tajne (ključevi, tokeni) nikad u repo, commit ili poruku.
- Na spisku (projekat) uz svaku stavku piše ko radi: [Claude] / [Astra]. Ne radi tuđe stavke.
- Komande za server: jedan red, spojene sa &&.
- Pravilo izviđača: ekran se izdvaja u modul (pb_public/m/) samo kad se ionako radi na njemu. sw.js ne kešira module — ne izdvajati ono što mora da radi offline.
