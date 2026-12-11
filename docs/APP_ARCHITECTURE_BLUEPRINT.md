# Video Prevoditelj HR — arhitektura aplikacije

**Status:** početni arhitekturni nacrt  
**Datum:** 11. 12. 2026.  
**Referentni projekt:** [ShiYiBao](https://github.com/deijing/shiyibao) — proučavati arhitekturu i tijek rada, ne vezati naš proizvod uz njegove pružatelje usluga.

## 1. Cilj proizvoda

Izgraditi vlastitu aplikaciju za prevođenje i sinkronizaciju videa, s hrvatskim kao prvim ciljnim jezikom. Aplikacija mora raditi s jednim ili proizvoljnim brojem govornika, stvarati zaseban glasovni profil za svakog govornika unutar pojedinog video-projekta, omogućiti ručnu korekciju transkripta/prijevoda/vremena te izvesti sinkronizirani video i titlove.

Prvi proizvodni način rada je **obrada već snimljenog videa**. Arhitektura treba omogućiti kasnije dodavanje **simultanog prevođenja uživo**, ali to nije preduvjet za prvu verziju.

## 2. Što preuzimamo kao ideju iz ShiYiBaoa

ShiYiBao je koristan uzor zbog organizacije u cjelovit radni tijek:
- React korisničko sučelje s učitavanjem, zadacima, napretkom, poviješću, postavkama i pregledom rezultata;
- FastAPI Python backend;
- zasebni servisi za ASR, prijevod, TTS, obradu zvuka, sinkronizaciju i izvoz;
- FFmpeg za ekstrakciju, spajanje, miksanje, titlove i završni video;
- trajno spremanje stanja zadatka i checkpointa kako se posao može nastaviti nakon prekida;
- prilagodnici za više AI API-ja umjesto vezivanja cijele aplikacije uz jednog pružatelja.

### Važan nalaz iz pregledanog izvornog koda ShiYiBaoa

U pregledanoj verziji:
- ASR servis koristi BcutASR i pretvara rezultat u rečenice s vremenskim oznakama, ali u tom modulu nisam našao diarizaciju govornika.
- TTS servis postavlja model `mimo-v2.5-tts`; sučelje VoiceLibrary nudi unaprijed zadane glasove, a postavke šalju jedan odabrani glas za zadatak.
- Zato ne smijemo pretpostaviti da je reklamirano kloniranje izvornog glasa u toj verziji stvarno implementirano kao zasebno kloniranje svakog govornika. Naš zahtjev za per-speaker kloniranje ostaje zasebna funkcija koju moramo izgraditi i provjeriti.

## 3. Predložena arhitektura

Početna isporuka: lokalna web-aplikacija koja radi na korisnikovu računalu. React frontend komunicira s FastAPI backendom. Tauri desktop omotnica može se dodati nakon što web-radni tijek bude stabilan.

```text
React UI
  ├─ Projekti / video upload / URL import
  ├─ Player + transkript + prijevod + timeline editor
  ├─ Speaker & Voice Library
  ├─ Job progress / logs / history
  └─ Export settings
        │ HTTP + WebSocket progress
        ▼
FastAPI Application
  ├─ Project & Job Manager (SQLite + workspace)
  ├─ Pipeline Orchestrator + resumable checkpoints
  ├─ Media Adapter (FFmpeg / ffprobe)
  ├─ ASR Adapter
  ├─ Diarization Adapter
  ├─ Translation Adapter (LLM providers)
  ├─ Voice Profile / Cloning Adapter
  ├─ TTS Adapter
  ├─ Alignment & Retiming Engine
  └─ Subtitle / Audio / Video Export
        │
        ├─ Local tools: FFmpeg, optional source separation
        └─ Cloud APIs: configurable providers, keys stored locally
```

## 4. Pipeline — obvezni redoslijed

1. **Import i analiza medija** — kopirati izvor u projektni workspace, provjeriti trajanje, FPS, rezoluciju, audio-kanale i kodeke.
2. **Ekstrakcija zvuka** — napraviti radni WAV i sačuvati izvornu datoteku neizmijenjenu.
3. **ASR** — dobiti izvorni tekst, vremenske oznake i jezik.
4. **Diarizacija** — otkriti sve govornike i vremenske intervale; omogućiti ručnu korekciju pogrešno razdvojenih ili spojenih govornika.
5. **Speaker samples** — izdvojiti čiste uzorke po govorniku; provjeriti trajanje/kvalitetu i zatražiti korisnikovu potvrdu prije kloniranja.
6. **Voice profiles** — napraviti zaseban klon za svakog govornika u tom projektu; čuvati provider, voice reference, parametre i status. Ne prenositi glasove automatski u drugi video.
7. **Transkript i prijevod** — prevesti u kontekstu cijelog razgovora, uz očuvanje redoslijeda, značenja, imena i oznaka govornika. Korisnik može uređivati tekst.
8. **Speech planning** — spojiti prikladne susjedne rečenice, planirati govorne cjeline, pauze i vremenske prozore; ne rezati tekst mehanički po rečenicama.
9. **TTS** — generirati govor odabranim glasom govornika, uz hrvatski izgovor, stil i kontrolu brzine.
10. **Alignment / retiming** — uklopiti generirani govor u vremensku liniju; prvo prilagoditi tekst i raspored, a ubrzavanje koristiti oprezno i ograničeno.
11. **Mixing** — zamijeniti ili stišati izvorni govor, po mogućnosti očuvati glazbu i ambijent kroz odvajanje izvora zvuka kada je potrebno.
12. **Subtitles & export** — izvesti SRT/VTT/JSON i MP4; provjeriti sinkronizaciju, trajanje, audio-kanale i odsutnost neželjenog izvornog govora.

Svaka faza mora spremiti rezultat i checkpoint. Ponovno pokretanje zadatka treba nastaviti od posljednje uspješne faze, a ne ponovno generirati cijeli video.

## 5. Moduli i odgovornosti

| Modul | Ulaz | Izlaz | Napomena |
|---|---|---|---|
| Media | video | metadata, audio, frames | FFmpeg/ffprobe |
| ASR | audio | riječi/rečenice + timestamps | zamjenjivi provider |
| Diarization | audio + ASR | speaker IDs + intervals | zasebno od ASR-a |
| Voice profiles | speaker samples | per-project voice refs | kloniranje po govorniku |
| Translation | source segments + context | Croatian segments | LLM adapter |
| Speech planner | translated segments | utterance groups + timeline | trajanje, stanke, overlap |
| TTS | text + voice ref | audio clips | provider adapter |
| Alignment | clips + timeline | fitted clips | čuvati prirodnu prozodiju |
| Mixer/export | clips + source media | final MP4 + subtitles | FFmpeg |

## 6. Pravila za više pružatelja usluga

Ne hardkodirati Soniox, MiMo, Gemini, ElevenLabs ili KlonAudio u orkestrator. Svaka kategorija treba zajednički interni ugovor (interface) i zasebne adaptere.

- ASR provider mora vratiti normalizirane segmente s vremenima.
- Diarization provider mora vratiti stabilne oznake govornika i intervale.
- TTS/voice-cloning provider mora podržati hrvatski ili proći naš test hrvatskog; mora prihvatiti referentni uzorak i vratiti audio.
- Translation provider mora vratiti strukturirane rezultate vezane uz ID-jeve segmenata.
- Adapter mora izložiti mogućnosti, limite, cijenu/usage, retry ponašanje i podržane jezike.

Prije odabira produkcijskog pružatelja obvezno provjeriti: hrvatski TTS, hrvatski s kloniranim glasom, više od dva govornika, uvjete čuvanja audio uzoraka, cijenu, rate limits, API dostupnost iz Hrvatske i mogućnost izvoza/brisanja glasovnih profila.

## 7. Korisničko sučelje — prva verzija

1. **Novi projekt** — video datoteka ili podržani URL, izvorni jezik, ciljni jezik.
2. **Obrada** — jasan prikaz koraka, napretka, logova i mogućnosti pauze/nastavka.
3. **Uređivanje** — player, izvorni tekst, hrvatski prijevod, speaker labels i vremenska crta.
4. **Govornici** — popis svih otkrivenih govornika, uzorak glasa, preslušavanje, ponovno snimanje/odabir klona i dodjela glasa.
5. **Izvoz** — MP4, hrvatski SRT, izvorni SRT, dvojezični SRT i projektni JSON.

## 8. Tehnološki redoslijed izgradnje

### Faza A — temelj aplikacije
React + TypeScript frontend, FastAPI backend, SQLite, projektni workspace, upload, task queue, statusi, logovi, checkpointi i FFmpeg media probe.

### Faza B — kvalitetan tekstualni tijek
ASR + diarizacija + prijevod + editor segmenata. Prvo osigurati ispravne govornike i tekst prije generiranja glasa.

### Faza C — višeglasni govor
Voice profile manager, kloniranje po govorniku, TTS adapteri, preslušavanje i generiranje po govornim cjelinama.

### Faza D — sinkronizacija i završni video
Speech planner, alignment/retiming, miksanje, titlovi i MP4 export.

### Faza E — stabilnost i distribucija
Testovi, crash recovery, sigurnost ključeva, instalacija, Tauri desktop paket i automatska ažuriranja.

### Faza F — simultani prijevod
Odvojeni streaming pipeline: live audio capture → streaming ASR/translation → incremental TTS → audio output. Ne miješati ga s batch pipelineom za video.

## 9. Što sačuvati iz postojećeg projekta

- Sačuvati prihvaćeni V5 audio/video i njegov manifest kao referentni testni slučaj; binarne datoteke ostaju izvan običnog Gita.
- Sačuvati hrvatski prijevod, 17 potvrđenih govornih cjelina i vremenske oznake kao regresijski fixture.
- Sačuvati provjerene KlonAudio rezultate i bilješke o kvaliteti.
- Sačuvati Kaggle notebook kao eksperimentalni/legacy materijal; ne koristiti ga kao novu aplikacijsku strukturu.
- Ne brisati niti prepisivati povijest. Novi kod ide u novu strukturu, a stari materijali se kasnije mogu premjestiti u jasno označenu arhivu zasebnim pregledanim commitom.

## 10. Sigurnost i privatnost

- API ključevi samo u lokalnom secret store / environment variables; nikada u Git, notebook outputs ili logove.
- Lokalni backend po zadanim postavkama sluša samo na loopback adresi.
- Korisnik mora potvrditi pravo korištenja uzoraka za kloniranje glasa.
- Svaki projekt izolira video, transkript, glasovne profile i generirane artefakte.
- Omogućiti brisanje projekta i povezanih glasovnih uzoraka.
- Ograničiti veličine datoteka, trajanje zadataka, concurrency i privremenu pohranu.

## 11. Kriteriji prihvaćanja prve uporabne verzije

- Radi s 1, 2 i najmanje 5 govornika u testnim snimkama.
- Svaki govornik ima odvojeni voice profile i ispravno mapiranje na segmente.
- Hrvatski TTS s kloniranim glasom prolazi slušnu provjeru.
- Segmenti zadržavaju stabilne ID-jeve i vremenske oznake kroz prijevod i TTS.
- Prekinuti zadatak može se nastaviti bez ponavljanja već dovršenih skupih faza.
- Završni video ima sinkroniziran govor, titlove i kontrolu izvornog zvuka.
- V5 referentni video može se reproducirati kao regresijski test bez gubitka već prihvaćene kvalitete.

## 12. Prva konkretna implementacija

Ne počinjati s instalacijom velikog TTS modela. Prvo izgraditi kostur aplikacije i stabilan format projekta/segmenta. Zatim provesti jedan usporedni test hrvatskog TTS-a s istim izvornim uzorkom i istim tekstom kroz nekoliko API adaptera. Tek nakon toga zaključati početni provider.

---
Ovaj dokument je početni plan, ne tvrdnja da su svi pružatelji već tehnički potvrđeni. Podržani jezici, kloniranje, cijene i limiti moraju se provjeriti na stvarnim API-jevima prije produkcijske integracije.
