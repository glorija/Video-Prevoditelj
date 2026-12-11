# Eksperimentalni planer govorne sinkronizacije

Ovaj modul je neovisni eksperiment inspiriran arhitekturom otvorenog projekta
[ShiYiBao](https://github.com/deijing/shiyibao). Ne preuzima njihov izvorni kod.
Prije bilo kakvog izravnog preuzimanja koda potrebno je zasebno potvrditi licencu.

## Što radi

- čita postojeći format `turns[].sentences[]` iz projekta Video Prevoditelj HR;
- spaja samo susjedne rečenice istog govornika kada je vremenski razmak malen
  i kada su ograničenja duljine i trajanja zadovoljena;
- čuva indekse izvornih rečenica radi praćenja i povratka na izvor;
- raspoređuje generirane audio-isječke na izvorne početke;
- označava preklapanje s idućim govorom ili krajem videa kao `REVIEW`.

## Namjerno izvan opsega

Ovo nije spojeno s produkcijskim Kaggle notebookom. Ne poziva TTS, ne mijenja
postojeće V5 rezultate, ne ubrzava govor i ne usporava video. Ne obrađuje ni
pozadinski zvuk. Time se izbjegava automatsko prikrivanje problema sinkronizacije.

## Pokretanje testova

Iz korijena repozitorija:

```bash
python -m unittest discover -s tests -v
```

## Početne, konzervativne granice

- spajanje: najviše 0,35 s razmaka;
- najviše 180 znakova po iskazu;
- najviše 12 s izvornog trajanja po iskazu.

To su eksperimentalne zadane vrijednosti, ne potvrđene produkcijske postavke.
Prije uključivanja u pipeline treba ih provjeriti na stvarnim WAV isječcima
i poslušati rezultat.
