# Zamjena ugrađenih ruskih natpisa hrvatskima — Kaggle rezultat 2026-12-15

## Status

Uspješno dovršena obrada videa **LJUDI_IGRAJU_U_ZIVOT_A_KO_IGRA_LJUDIMA_shorts.mp4.mp4** u Kaggleu. Korisnik je pregledao završni video i potvrdio: **„odličan 5”**.

Ovo je zaseban korak projekta Video Prevoditelj HR: prevode se ugrađeni natpisi na slici, a ne govor i ne titlovi.

## Hrvatski natpisi

- Gornji natpis, u dva retka: **„Ljudi su zaboravili / tko su zapravo...”**
- Donji natpis, u dva retka: **„Audio isječak emisije / „Vitez Duha””**
- Gornji grafički element ulazi s lijeva tijekom prve sekunde kao cijela grafika, ne slovo po slovo.
- Nakon prve sekunde gornji natpis ostaje statičan. Donji natpis je statičan tijekom cijelog videa.
- Zadržan je izgled izvornog dizajna: ljubičasti element i bijele podloge gore; bijela podloga s crvenim rubom, smeđi panel i bijeli tekst dolje.

## Izvor i parametri obrade

- Izvorni video: 1080 × 1920, 30 fps, 2.986 kadrova, AV1.
- AV1 izvor pretvoren je u H.264 datoteku `/kaggle/working/izvorni_video_H264.mp4` radi pouzdanog čitanja OpenCV-om.
- Kadrovi su obrađeni u 10 zasebnih MP4 segmenata, zatim spojeni FFmpeg concat demuxerom bez ponovnog kodiranja.
- Uklanjanje izvornog teksta: OpenCV `cv2.inpaint`, gornja maska `[25:210, 20:840]`, donja maska `[1540:1710, 100:1030]`.
- Gornji font: LiberationSans-Bold, 43 px.
- Donji font: LiberationSans-Bold, 68 px.
- Donji tekst postavljen je na koordinate (165, 1545) i (165, 1625).

## Segmenti i kontrola

| Segment | Kadrovi |
|---|---:|
| 0000–0299 | 300 |
| 0300–0599 | 300 |
| 0600–0899 | 300 |
| 0900–1199 | 300 |
| 1200–1499 | 300 |
| 1500–1799 | 300 |
| 1800–2099 | 300 |
| 2100–2399 | 300 |
| 2400–2699 | 300 |
| 2700–2985 | 286 |
| **Ukupno** | **2.986** |

Svi segmenti prošli su provjeru broja kadrova. Spojeni nijemi video potvrđen je s 2.986 kadrova, 1080 × 1920 i trajanjem 99,534 s.

## Završni video

Datoteka izrađena u Kaggleu:

`/kaggle/working/Video_PrevoditeljHR_HR_natpisi_i_audio.mp4`

- Veličina: 87,65 MB
- Video: MPEG-4, 1080 × 1920, 2.986 kadrova
- Audio: AAC
- Trajanje: 99,534 s

U završni video dodan je već odobreni hrvatski audio iz datoteke `combined_fish_final_timing_test_v3.wav`, bez ponovnog generiranja ili promjene njegove brzine/tajminga. Izvorni audio je izostavljen iz završnog muxa.

## Važna napomena o datotekama

Završni MP4 i WAV ostaju Kaggle izlazne/dataset datoteke i nisu uključeni u Git. Ovaj zapis dokumentira postupak i potvrđeni rezultat. Velike medijske datoteke ne treba spremati izravno u obični Git repozitorij.

## Sljedeći korak

Nastaviti razvoj u grani `experiment/kaggle-klonaudio-clean-v3`. Grana `main` nije mijenjana. Prije eventualnog ažuriranja glavne Kaggle bilježnice treba izvesti aktualni `.ipynb` iz Kagglea i usporediti ga s verzijom u repozitoriju.
