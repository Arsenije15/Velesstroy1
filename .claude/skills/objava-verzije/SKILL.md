---
name: objava-verzije
description: Postupak objave nove verzije VELESSTROY aplikacije (1.9.NN) — testovi, test ukrštanja, ceo regresioni lanac, commit, push i poruka Milošu sa komandom. Koristi pre svake objave.
---

# Objava verzije VELESSTROY

Važi za svaku verziju, bez obzira da li Miloš pita. Ako bilo šta padne — **ne objavljivati**, nego reći šta je palo.

## 1. Pre nego što počneš
- Danju se ne menja ništa: radi se uveče ili kad Miloš izričito kaže «kreni».
- Proveri da je radni folder čist i da je `main` na GitHub-u isti kao lokalni (niko nije gurnuo u međuvremenu).
- Verzija: `1.9.NN` — novi kod u `pb_hooks/libNNNN.js`, rute u `pb_hooks/vNNNN.pb.js`, šema u novoj migraciji.

## 2. Testovi za novu verziju
- Napiši `uiNNNN.py` (Playwright + API): svaka nova funkcija bar jednom, na pravim primerima koje je Miloš poslao (PDF, slika, tekst poruke).
- **Bar jedan test ukrštanja** sa postojećim: izvoz u Excel, štampa / PDF, pomoćnik, backup, brisanje pa vraćanje, osvežavanje stranice.
- Promena koja namerno menja izgled → ispraviti očekivanja u starim testovima i to napisati u poruci.

## 3. Pun lanac
- Snimak koda u poseban folder (lanac ne sme da gleda fajlove koji se menjaju dok traje), pa ceo regresioni lanac (~80 min), testovi jedan po jedan, nikad dva lanca istovremeno.
- Na kraju: svi testovi prošli → objava. Nestabilan test (npr. trka u Playwright-u) — popraviti test i ponovo pustiti lanac.

## 4. Objava
- Commit (autor «Claude»), poruka na srpskom: `1.9.NN: kratko šta je novo`.
- Push na `main` sa tokenom **samo preko HTTP zaglavlja** — token nikad u repo, u CLAUDE.md, u fajlove ni u istoriju komandi koja se čuva.

## 5. Poruka Milošu (srpski, latinica, kratko)
1. Komanda u jednom redu: `cd /root/velesstroy && git pull && bash install.sh`
2. Šta je novo — kratka lista.
3. Testovi: «Ceo lanac: prošlo N od N» + koji su testovi ukrštanja.
4. **Nije testirano:** šta zavisi od njegove provere sa pravim podacima (pravi server, telefon, prave tabele, Yandex).
