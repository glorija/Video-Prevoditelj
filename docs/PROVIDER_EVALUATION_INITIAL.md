# Početna evaluacija AI komponenti — Video Prevoditelj HR

**Datum:** 12. 12. 2026.  
**Status:** istraživački shortlist; nijedan pružatelj još nije zaključen kao produkcijski izbor.

## 1. Sažetak odluke

Za prvi stvarni test najviše smisla ima sljedeća kombinacija:

- **ASR + diarizacija + prijevod teksta:** Soniox async API.
- **TTS + kloniranje glasa:** Soniox TTS v2 kao prvi kandidat; Fish Audio S2 Pro kao neovisni usporedni kandidat.
- **Dodatni LLM prijevod:** odvojeni provider adapter (npr. Gemini/OpenAI-kompatibilni) za kontekstualno uređivanje i prirodnost hrvatskog, jer ASR prijevod nije nužno konačan prijevod za sinkronizirani dub.
- **Audio source separation:** zasebni zamjenjivi modul; Demucs je kandidat za kvalitetni test, ali nije automatski odabran zbog statusa održavanja i licence modelskih težina.
- **Medijska obrada:** FFmpeg/ffprobe.

To je početni smjer za testiranje, ne tvrdnja da su kvaliteta hrvatskog glasa, očuvanje identiteta ili kvaliteta dijarizacije već potvrđeni na našem materijalu.

## 2. Soniox — najkompletniji kandidat za govorni sloj

Službeni izvori:
- STT jezici: https://docs.soniox.com/stt/concepts/supported-languages
- Diarizacija: https://docs.soniox.com/stt/concepts/speaker-diarization
- STT prijevod: https://docs.soniox.com/translation/stt-translation
- TTS jezici: https://docs.soniox.com/tts/concepts/supported-languages
- TTS kloniranje: https://docs.soniox.com/tts/concepts/voice-cloning
- API create voice: https://docs.soniox.com/api-reference/tts/voices/create_voice
- TTS API: https://docs.soniox.com/api-reference/tts/generate_tts
- Cijene: https://soniox.com/pricing

Potvrđeno u dokumentaciji:
- Ruski (`ru`) i hrvatski (`hr`) navedeni su među podržanim STT jezicima.
- Diarizacija radi u svim podržanim jezicima, s oznakom govornika na svakom tokenu; podržano je do 15 govornika po transkripcijskoj sesiji.
- Za snimljene datoteke preporučen je async postupak radi veće preciznosti.
- STT prijevod podržava više od 3.600 jezičnih parova; hrvatski i ruski su na popisu.
- TTS podržava hrvatski i ruski.
- Klonirani glas iz kratkog referentnog uzorka može se koristiti u svim podržanim TTS jezicima.
- API podržava create/list/get/recompute/delete glasovnih profila.
- Referentni uzorak: do 2 minute i 35 MB; najbolji je čist uzorak jednog govornika.
- Ograničenje: do 20 kloniranih glasova po organizaciji, preko svih projekata; dokumentacija dopušta traženje povećanja limita.
- Objavljene orijentacijske cijene: oko 0,10 USD/sat za async STT, 0,12 USD/sat za streaming STT, oko 0,70 USD/sat generiranog TTS-a. Prije produkcije ponovno provjeriti cijene i obračun prijevoda.

Ocjena: najbolji kandidat za objedinjeni govorni API i prvi test. Ograničenja 15 diariziranih govornika po sesiji i 20 voice clone profila po organizaciji moraju biti vidljiva u aplikaciji kao provider quota, a ne kao umjetna granica našeg podatkovnog modela.

## 3. Fish Audio — snažan alternativni TTS/voice-cloning kandidat

Službeni izvori:
- TTS API: https://fish.audio/text-to-speech-api/
- Voice cloning: https://fish.audio/voice-clone/
- API billing: https://fish.audio/app/developers/billing/
- Jezični pregled: https://github.com/fishaudio/docs/blob/main/agents/build/voice-language.mdx
- S2 Pro license: https://huggingface.co/fishaudio/s2-pro/blob/main/LICENSE.md

Potvrđeno u dostupnim službenim materijalima:
- Fish Audio opisuje zero-shot voice cloning s kratkim uzorkom i cross-lingual generiranje.
- Njihova jezična tablica uključuje hrvatski (`hr`) i ruski (`ru`).
- S2 Pro navodi instant voice cloning i punu višejezičnu podršku; S3 Pro nudi native multi-speaker dialogue, ali ne smijemo poistovjetiti S3 Pro značajke sa S2 Pro kloniranjem.
- API naplaćuje po UTF-8 bajtovima; javno objavljena cijena za S2 Pro/S2.1 Pro/S3 Pro je oko 15 USD za milijun UTF-8 bajtova.
- Hosted API plaćeni planovi uključuju komercijalnu uporabu prema objavljenim uvjetima.
- S2 Pro model weights podliježu Research License i nisu komercijalno dopušteni bez zasebne licence. Ne koristiti lokalne S2 Pro weights za komercijalni proizvod bez odgovarajuće licence.
- API ima konkurentne limite po planu; početni pay-as-you-go limit naveden je kao 5 paralelnih zahtjeva.

Ocjena: najbolja neovisna TTS alternativa za A/B usporedbu s Sonioxom, osobito za kvalitetu kloniranog hrvatskog govora. Potrebno je testirati API stvarnim ruskim referentnim uzorkom i hrvatskim tekstom.

## 4. Xiaomi MiMo — zasad nije prvi izbor za naš ruski izvor

Službeni izvori:
- TTS API: https://mimo.mi.com/docs/en-US/api/audio/tts-post
- TTS upute: https://mimo.mi.com/platform/docs/usage-guide/speech-synthesis-v2.5
- VoiceClone model: https://mimo.mi.com/models/en-US/mimo-v2.5-tts-voiceclone

MiMo ima tri zasebna modela: preset TTS, voice design i voice clone. Voice clone prihvaća audio uzorak kao base64. Međutim, službena stranica VoiceClone navodi kineski i engleski referentni audio kao podržane jezike uz cross-language cloning. Naš izvorni materijal je ruski, pa nema dovoljno potvrde da će prihvatiti ruski referentni glas i prenijeti ga u hrvatski. Zato ga ne birati za prvi pipeline bez izravne provjere kompatibilnosti.

ShiYiBaoov trenutačni kod koristi `mimo-v2.5-tts` s preset glasovima; nije implementiran poziv `mimo-v2.5-tts-voiceclone`.

## 5. OpenAI custom voices — ne kao primarni izbor

Službeni izvori:
- Custom voices: https://developers.openai.com/api/docs/guides/custom-voices
- TTS jezici: https://developers.openai.com/api/docs/guides/text-to-speech

TTS navodi hrvatski među jezicima, ali custom voice iz snimke ograničen je na eligible customers i zahtijeva zasebnu consent snimku i sample. Dokumentacija ograničava broj custom voices na 20 po organizaciji; trenutačna uputa za korištenje snimljenih custom voices naglašava GPT-Live/Realtime workflow i engleske akcente. Ne izgleda kao najjednostavniji batch dubbing izbor za naš slučaj.

## 6. ASR/diarizacija — preporučeni početni redoslijed

1. Soniox async STT + diarizacija: prvi API kandidat; ruski jezik, token timestamps, speaker labels i opcionalni prijevod.
2. ElevenLabs Scribe batch: neovisna usporedba; 90+ jezika uključujući hrvatski i ruski; dokumentacija pokazuje diarizaciju i speaker library, ali treba usporediti cijenu i rezultate.
3. Lokalni diarization fallback: pyannote/DiariZen ili drugi model koji podržava proizvoljan broj speaker cluster-a, kako provider limit od 15 ne bi postao granica proizvoda.

Aplikacija mora normalizirati rezultate u vlastiti format: word/token → start/end → speaker_id → text → confidence/language. Segmenti i utterance grupe čuvaju stabilne ID-jeve neovisno o provideru.

## 7. Prevođenje

Ne zaključavati se uz Soniox STT translation. Za dub je potrebno:
- transkribirati izvorni govor na izvornom jeziku;
- sačuvati speaker ID i vremenske oznake;
- prevesti cijeli razgovor u kontekstu, uz terminološki rječnik;
- dopustiti ručnu korekciju prije TTS-a;
- odvojeno sačuvati doslovni prijevod i govorljiv/sinkronizirani tekst.

Soniox translation može biti brzi prijedlog ili live putanja. Za finalni dub zadržati LLM Translation Adapter kao samostalan sloj.

## 8. Source separation i miksanje

ShiYiBao samo izdvaja audio stream i stišava ga pri miješanju; to nije odvajanje govora od glazbe.

Demucs može razdvojiti vocals i accompaniment, ali:
- službeni GitHub repozitorij je arhiviran (read-only od 1. 1. 2025.);
- kod je MIT, ali komercijalni status naučenih težina nije jednako jasan kao licenca koda;
- odvajanje može ostaviti artefakte ili ukloniti dio glazbenih elemenata.

Zato ga koristiti samo kao testni baseline. Prije odluke usporediti s aktualno održavanim separatorima i provjeriti licencu koda i težina zasebno. U aplikaciji zadržati tri načina: original audio unchanged/ducked, vocal removal + instrumental, ili mute original.

## 9. Predložena arhitektura adaptera

- `ASRProvider.transcribe(audio, language_hints) -> words/segments`
- `DiarizationProvider.diarize(audio) -> speaker_turns`
- `TranslationProvider.translate(segments, context, target_language) -> translated_segments`
- `VoiceProvider.create_voice(project_id, speaker_id, reference_audio) -> voice_ref`
- `TTSProvider.synthesize(text, language, voice_ref, style, speed) -> audio_artifact`
- `SeparationProvider.separate(audio) -> vocals, accompaniment`
- `MediaProvider.render(video, tracks, subtitles, settings) -> final_video`

Orchestrator ne smije znati koji je konkretan provider aktivan. Provider adapter prijavljuje jezike, funkcije, limite, cijene, concurrency, mogućnost brisanja i status privatnosti.

## 10. Sljedeća provjera na našem materijalu

Koristiti postojeći odobreni V5 video samo kao referentni/regresijski uzorak; ne mijenjati ga. Prije produkcijskog odabira napraviti kontrolirani A/B test:
- isti ruski izvorni audio;
- ista dva poznata govornika;
- isti hrvatski prijevod;
- isti čisti referentni uzorci po govorniku;
- Soniox Voice Clone + TTS nasuprot Fish Audio voice cloning + TTS;
- usporediti izgovor hrvatskih glasova, identitet glasa, intonaciju, brzinu, trajanje, artefakte i konzistentnost kroz više rečenica.

Ne pokretati punih 17 govornih cjelina dok se ne potvrdi hrvatski izgovor i cross-lingual cloning na istom uzorku.
