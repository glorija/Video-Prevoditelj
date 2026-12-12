# ShiYiBao — tehnička analiza izvornog koda

**Datum pregleda:** 12. 12. 2026.  
**Pregledani repozitorij:** https://github.com/deijing/shiyibao  
**Pregledana grana:** `main`  
**Svrha:** izdvojiti arhitektonske obrasce i alate za vlastitu aplikaciju Video Prevoditelj HR. Ovo nije preporuka da koristimo ShiYiBao kao gotovu aplikaciju.

## 1. Sažetak

ShiYiBao je dobar uzor za organizaciju cjelovitog desktop/lokalnog web-proizvoda: React + TypeScript frontend, FastAPI backend, Tauri v2 desktop omotnica, FFmpeg medijski pipeline, zasebni servisi i trajni radni direktoriji s ponovnim korištenjem međurezultata.

Međutim, postoji značajna razlika između marketinškog opisa i pregledanog koda: README opisuje „izvorno kloniranje glasa”, ali trenutačni TTS kod koristi jedan odabrani MiMo model i unaprijed zadani voice ID. U pregledanim ASR/TTS/model/voice datotekama nema implementacije diarizacije ni kloniranja zasebnog izvornog glasa po govorniku. Voice Library sadrži fiksne kineske i engleske glasove. Zbog toga ne smijemo ShiYiBao uzeti kao dokaz da su te dvije funkcije riješene.

## 2. Stvarni tehnološki sastav

| Sloj | ShiYiBao implementacija | Naš zaključak |
|---|---|---|
| Frontend | React 19, TypeScript, Vite, Tailwind/shadcn stil komponenti | Dobar temelj za naš UI |
| Desktop | Tauri v2 + Rust | Dodati nakon stabilnog lokalnog web MVP-a |
| Backend | FastAPI + Uvicorn | Dobar temelj za naš API i orkestraciju |
| Pakiranje | PyInstaller sidecar, Tauri build | Kasnija faza, ne prvi korak |
| Media | FFmpeg / ffprobe | Preuzeti kao standardni medijski alat |
| ASR | BcutASR cloud servis | Ne usvajati bez provjere ruskog/hrvatskog i uvjeta servisa |
| Prijevod | Gemini/OpenAI/Anthropic i OpenAI-kompatibilni API adapteri | Preuzeti obrazac adaptera, proširiti pružatelje |
| TTS | Xiaomi MiMo `mimo-v2.5-tts` | Kandidat za adapter, ali kod trenutačno koristi preset glasove |
| Spremanje | lokalni workspace, task JSON, JSON međurezultati | Preuzeti projektni workspace, uvesti SQLite i verzionirane artefakte |
| Napredak | REST status/logovi, chunk manifest i preview | Dobar UX obrazac |
| Oporavak | provjera postojećih audio/ASR/translation/chunk/final datoteka | Preuzeti, ali dodati formalne checkpoint metapodatke i hash inputa |

## 3. Stvarni pipeline u kodu

1. Učitavanje lokalnog videa ili preuzimanje s URL-a.
2. FFmpeg ekstrakcija zvuka u AAC, mono, 16 kHz za ASR.
3. BcutASR upload, kreiranje cloud zadatka, polling, retry i pretvaranje rezultata u segmente s vremenima.
4. Detekcija izvornog jezika iz teksta kada je jezik postavljen na auto.
5. Prevođenje segmenata kroz LLM API; rezultati se poravnavaju prema ID-u segmenta, uz retry, ograničenje brzine i obradu 429.
6. Spajanje kratkih susjednih ASR segmenata u prirodnije TTS cjeline.
7. MiMo TTS generiranje WAV datoteka po cjelinama.
8. FFmpeg postavljanje generiranih isječaka na vremensku crtu.
9. Miješanje TTS-a s izvornim audio zapisom i titlovima; ASS/SRT export i MP4.
10. Po želji, renderiranje u vremenskim prozorima i kasnije spajanje.

Važno: njihov „streaming” preview je inkrementalno renderiranje već snimljenog videa u vremenskim prozorima. To nije simultano prevođenje govora uživo.

## 4. Što kod stvarno radi — i što ne radi

### ASR i govornici
- `server/services/asr.py` poziva BcutASR i vraća `index`, `start`, `end`, `source_text`.
- U pregledanom ASR kodu nema `speaker_id`, diarizacije, speaker embeddings ili grupiranja po govorniku.
- U `server/models.py` segment sadrži tekst i vrijeme, ali nema speaker polje.
- Naša aplikacija mora imati poseban diarization modul i stabilne speaker ID-jeve od prve verzije podatkovnog modela.

### TTS i kloniranje
- `server/services/tts.py` postavlja `MIMO_MODEL = "mimo-v2.5-tts"`.
- API payload sadrži tekst i `audio.voice` s odabranim preset glasom.
- `TaskStartRequest` sadrži jedno polje `voice`, koje se koristi za cijeli zadatak.
- `VoiceLibrary.tsx` definira fiksne preset glasove (kineski i engleski).
- `server/routers/voice.py` generira preview preset glasova; nema upload audio uzorka ni create/delete clone operacije.
- U pregledanim kodnim datotekama nema implementacije `mimo-v2.5-tts-voiceclone` ni mapiranja speaker ID → zaseban klon.

Zaključak: README-ova tvrdnja o izvornom kloniranju nije potvrđena pregledanim kodom glavne grane. To može biti plan, vanjska funkcija ili nedovršena značajka; ne smijemo je tretirati kao implementiranu.

### Izvorna glazba i govor
- Funkcija ekstrakcije samo izdvaja audio stream i pretvara ga u mono AAC 16 kHz. To nije source separation.
- Mixer po zadanim postavkama stišava izvorni audio (default 0,2) i miješa ga s TTS-om.
- Nema izdvajanja pozadinske glazbe/ambijenta iz govora u pregledanom pipelineu.
- Za naš kvalitetan dub potrebna je posebna opcionalna source-separation faza ili barem korisnička kontrola: izvorni audio zadržati, stišati ili ukloniti. Ako želimo očuvati samo glazbu/ambijent, treba testirati model za razdvajanje vokala od pozadine.

### Speech planning
- Njihov TTS planer spaja susjedne tekstualne segmente uz gap najviše 0,6 s, do 60 znakova i do 8 s, s ciljnom duljinom oko 5,5 s.
- Pravila ne uzimaju u obzir identitet govornika jer ASR segmenti nemaju speaker ID.
- Naš planer mora dodatno zabraniti spajanje različitih govornika, čuvati overlap i podržati ručno uređivanje grupa.

## 5. Što vrijedi preuzeti kao arhitektonsko rješenje

1. **Modularni backend:** odvojeni servisi za media, ASR, translation, TTS, mixer, retiming i export.
2. **Provider adapteri:** zamjenjivi API pružatelji; interni standardni format podataka.
3. **Projektni workspace:** svaki video dobiva vlastiti direktorij i izolirane međurezultate.
4. **Checkpoint/resume:** ako je audio već izvučen ili transkript/prevod/TTS gotov, ne plaćati i ne računati ponovno.
5. **TTS cache:** ključ cachea mora uključivati tekst, speaker/voice ID, model i parametre glasa.
6. **Progress + logs:** napredak po fazama i mogućnost nastavka/ponovnog pokušaja.
7. **Chunking za duge videe:** segmentirati obradu i renderiranje, ali sa stabilnom globalnom vremenskom crtom.
8. **FFmpeg:** standardizirati sve ulaze/izlaze i završni muxing.
9. **Local-first sigurnost:** backend vezan na loopback, tajne izvan Gita, provjera izvora zahtjeva.
10. **UI obrasci:** projekti, povijest, postavke, knjižnica glasova, pregled rezultata i izvoz.

## 6. Što ne treba kopirati

- Ne koristiti BcutASR kao naš zadani ASR dok se ne dokaže da pouzdano radi s ruskim i drugim jezicima koje želimo.
- Ne koristiti jedan preset glas za cijeli video.
- Ne pretpostavljati da TTS preset znači voice cloning.
- Ne izjednačavati chunk preview sa simultanim prijevodom uživo.
- Ne stišavati izvorni miks na 20% kao jedino rješenje za glazbu u pozadini.
- Ne oslanjati se na datoteka-postoji kao jedini dokaz da je checkpoint ispravan; provjeravati konfiguraciju, input hash, veličinu i izlazni artefakt.

## 7. Naš minimalni podatkovni model

Svaki projekt:
- `project_id`, source file, source language, target language, media metadata, status.
- `speaker_id` stabilan unutar projekta, vremenski intervali, sample path, voice profile ID i odobrenje.
- segment: stabilni ID, start/end, source text, translated text, speaker ID, confidence, ručne izmjene.
- utterance: lista segment ID-jeva, jedan speaker ID, vremenski prozor, text, voice profile, TTS artefakt.
- artifact: vrsta, path/object key, model/provider, konfiguracija, input hash, output hash, status i vrijeme stvaranja.
- pipeline checkpoint: faza, verzija konfiguracije, status, artefakti i greška/retry metadata.

Govorni profili moraju biti vezani uz projektni video prema našem dogovoru: svaki novi video radi novu analizu i stvara nove klonove; ne preslikavati glasove iz drugog videa bez izričite korisničke odluke.

## 8. Trenutačno stanje našeg repozitorija

Glavna grana `main` trenutno sadrži uglavnom dokumentaciju, registraciju projekta i manifest V5; nema dovršene aplikacijske implementacije u `src/`. To znači da je stvarno razumno započeti novi kostur aplikacije u odvojenoj grani, bez brisanja stare povijesti.

Grana `app/architecture-foundation` već sadrži `docs/APP_ARCHITECTURE_BLUEPRINT.md`. Ovaj audit je njezin prateći tehnički dokument.

V5 ostaje prihvaćeni regresijski primjer; njegovi veliki WAV/MP4 artefakti ne stavljaju se u Git.

## 9. Predloženi zaključak za naš dizajn

**Preuzeti:** React + TypeScript UI, FastAPI backend, FFmpeg media engine, projektni workspace, fazni pipeline, progress/logs, caching/checkpointing, provider adapters.

**Zamijeniti/proširiti:** BcutASR → multilingual ASR; dodati zasebnu diarizaciju; jedan voice preset → voice profile/clone po govorniku; simple original-audio mix → source separation i audio mixing strategije; task JSON-only → SQLite metapodaci + manifest/artefakti.

**Odvojiti u kasniju fazu:** Tauri desktop packaging i simultani streaming translation.

## 10. Sljedeći istraživački korak

Usporediti stvarne opcije za:
1. višejezični ASR (ruski i ostali jezici → tekst s vremenskim oznakama);
2. diarizaciju s neograničenim brojem govornika na razini naše aplikacije (uzimajući u obzir limite pojedinih servisa);
3. odvajanje govora od glazbe/ambijenta;
4. prijevod koji čuva kontekst i identitete govornika;
5. hrvatski TTS s kloniranjem glasa po govorniku;
6. kasniji streaming ASR/translation/TTS.

Za svaku opciju provjeriti hrvatski, ruski i druge potrebne jezike, API/opensource dostupnost, cijenu, licencu, privatnost, ograničenja i kvalitetu na našem V5 testnom materijalu.
