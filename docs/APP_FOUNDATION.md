# Video Prevoditelj HR — temelj aplikacije

## Svrha

Prvi cilj aplikacije je jednostavan korisnički tijek:

1. Korisnik učita video i odabere izvorni i ciljni jezik.
2. Sustav prihvati datoteku i otvori zaseban posao obrade.
3. Korisnik prati status obrade.
4. Nakon završetka preuzima gotov MP4.

Korisnik ne treba otvarati Kaggle, pokretati notebook ćelije ni ručno spajati audio i video.

## Razdvajanje sustava

- **Web sučelje:** postojeći statični višejezični projekt `glorija/Video-Prevoditelj-web`, objavljen preko Vercela. Njegov posao je prikaz sučelja, učitavanje datoteke, odabir jezika i prikaz statusa/preuzimanja.
- **API i upravljanje poslovima:** zaseban backend. Prima zahtjev, provjerava datoteku, kreira posao, vraća njegov ID i izlaže status.
- **GPU worker:** zaseban proces/servis za dugotrajnu obradu. Vercel nije mjesto za MuseTalk/GPU obradu niti za višeminutne video-zadatke.
- **Pohrana:** ulazni i izlazni video te privremeni artefakti pohranjuju se izvan Git repozitorija.
- **Red poslova i metapodaci:** posao mora preživjeti prekid web zahtjeva i restart web sučelja. Status i reference na datoteke pohranjuju se trajno.

Konkretan pružatelj GPU-a, pohrane i reda poslova još nije odabran. Ne dodavati plaćenu infrastrukturu bez dogovora.

## Predloženi API ugovor

### Kreiranje posla

`POST /api/v1/jobs`

Multipart polja:
- `video` — izvorna video datoteka
- `source_language` — kod izvornog jezika ili `auto`
- `target_language` — kod ciljnog jezika

Odgovor: `202 Accepted` s `job_id`, `status` i URL-om za provjeru statusa.

### Status

`GET /api/v1/jobs/{job_id}`

Odgovor treba sadržavati:
- `job_id`
- `status`
- `stage`
- `progress` (0–100, kada je poznat)
- `message` (kratka poruka za korisnika)
- `created_at`, `updated_at`
- `error_code` i siguran opis pogreške ako je posao neuspješan
- `output` tek kada je posao dovršen

### Preuzimanje

`GET /api/v1/jobs/{job_id}/download`

Dostupno samo nakon uspješne obrade. Backend vraća sigurnu, vremenski ograničenu poveznicu ili stream datoteke.

## Standardni statusi posla

- `queued`
- `validating`
- `analyzing`
- `transcribing`
- `diarizing`
- `translating`
- `voice_generation`
- `aligning`
- `lipsync`
- `rendering`
- `quality_check`
- `completed`
- `failed`
- `cancelled`

Stvarni koraci mogu se preskočiti ovisno o odabranim mogućnostima i vrsti videa. Status mora uvijek biti istinit; ne prikazivati lažni postotak napretka.

## Obradni pipeline

Pipeline treba biti podijeljen u male, zamjenjive module:

1. Provjera videa, trajanja, kodeka, rezolucije i zvuka.
2. Izdvajanje izvornog zvuka i analiza govora.
3. Prepoznavanje jezika i diarizacija govornika.
4. Transkripcija i prijevod.
5. Pregled/odobravanje prijevoda kada je uključeno u korisnički tijek.
6. Generiranje zasebnog hrvatskog glasa za svakog govornika.
7. Vremensko usklađivanje govora i priprema završnog audiozapisa.
8. Lip-sync za kadrove/osobe gdje je podržan.
9. Miksanje govora s očuvanim izvornim ambijentom/glazbom prema pravilima projekta.
10. Završno kodiranje MP4-a i automatske provjere trajanja, zvuka i sinkronizacije.

Svaki korak treba zapisati svoj status i male reproduktivne metapodatke. Ne treba ponovno generirati već potvrđene korake ako su njihovi ulazi i konfiguracija nepromijenjeni.

## Potvrđeno u dosadašnjim testovima

- MuseTalk V1.5 uspješno je pokrenut na Kaggle Tesla T4 GPU-u za kratki video od približno 32 sekunde.
- Za taj test generirani hrvatski govor je vremenski poravnat, MuseTalk je izradio izlaz, a završni MP4 je pregledan i odobren.
- Fish Audio `s3-pro-free` dao je glas koji je korisnik prihvatio u tom testu.
- To je dokaz da se pojedini dijelovi mogu povezati, ali još nije integrirani, ponovljivi servis.
- Postojeći notebook u ovom repozitoriju je stariji KlonAudio/Kaggle razvojni notebook; nije gotov MuseTalk backend.
- MuseTalk kod/modeli i veliki WAV/MP4 artefakti nisu dio ovog repozitorija i ne smiju se slučajno dodavati u Git.

## Pravila implementacije

- Prvo raditi na ovoj zasebnoj grani; ne mijenjati `main` izravno.
- Ne mijenjati postojeći web repozitorij ni njegovu Vercel granu bez zasebne provjere.
- Nikada ne spremati API ključeve, tokene, privatne URL-ove ili korisničke videozapise u Git.
- Velike datoteke, modeli, cache i privremeni rezultati ostaju izvan Git-a.
- Zabilježiti točne verzije modela, paketa i konfiguracije za svaki reproducibilni test.
- Poznate dobre rezultate sačuvati; eksperimentalni model ili glas ne smije automatski zamijeniti potvrđenu varijantu.
- Ograničenja trajanja, veličine i broja govornika ne smiju se obećavati prije mjerenja na odabranom GPU servisu.
- Prvi integracijski test treba biti video od 15–20 minuta, uz bilježenje vremena, VRAM-a, RAM-a, veličine privremenih datoteka i kvalitete izlaza.

## Sljedeći implementacijski koraci

1. Izabrati GPU izvršno okruženje i provjeriti njegovu cijenu, trajanje zadataka, pohranu i mogućnost pokretanja MuseTalk-a.
2. Izraditi backend API i red poslova bez vezivanja uz web framework.
3. Izdvojiti MuseTalk inference u worker modul i dodati adaptere za STT, prijevod i TTS.
4. Povezati web obrazac s API-jem na razvojnoj grani web repozitorija.
5. Dodati status, greške, otkazivanje i sigurno preuzimanje.
6. Testirati cijeli tijek na kratkom videu, zatim na videu od 15–20 minuta.
7. Tek nakon uspješnog testa razmotriti produkcijsko objavljivanje.

## Što ovaj dokument ne znači

Ovaj commit priprema arhitekturu i dogovoreni API; ne znači da je backend već implementiran, da su GPU resursi rezervirani ili da web aplikacija već obrađuje video.
