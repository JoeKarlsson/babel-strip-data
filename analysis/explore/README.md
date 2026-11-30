# Exploration (Phase 2)

Everything here is **exploratory**. Each candidate was measured on the exploration half (176 films) and then checked on the held-out half (175 films), with the same code (`explore.py`) on both. The split is fixed and balanced by decade (`split.csv`). Decade trends (H1) are left to Phase 3 on purpose. Numbers use the frozen data (`dataset-v1`) plus the judges and hand labels, as in `shares.csv`. Rerun: `.venv/bin/python analysis/explore/explore.py` (writes `findings.json`).

"1+ min" means a film has at least one minute of non-English speech. Most films have almost none, so comparing medians tells groups apart badly. Group comparisons use how often a film has 1+ min instead.

## Candidate findings, ranked

Ranked by how interesting and how solid they are. **Holds** means the held-out half points the same way at a similar size.

| # | Finding | Explore | Held out | Holds? | How solid |
|---|---|---|---|---|---|
| 1 | **Films set abroad mostly stay in English.** Of English-original films set partly outside the US, the share with under 1 min of non-English | 70% | 62% | yes | Solid: 64 and 63 films. Setting from Wikidata (35 films have none). |
| 2 | **Winners carry foreign speech more often than other nominees.** Films with 1+ min, winners minus the rest, English-original only | +20 pts | +16 pts | yes | Medium: only 30 and 24 English-original winners per half. All films: +18 and +10. |
| 3 | **Foreign speech is concentrated in a few films.** Share of all non-English minutes held by the top 10% of films | 89% | 85% | yes | Solid. Driven by non-English-original films (Parasite, Drive My Car, The Emigrants). |
| 4 | **It comes in many short scenes, not one long one.** Median number of non-English scenes per film with 1+ min (windows under 60 s apart join one scene) | 12.5 | 16 | yes | Medium: the 60 s rule is a choice. The biggest scene holds a median 29% / 27% of a film's non-English speech. |
| 5 | **Foreign speech comes early** (touches H5). Films with 1+ min having more non-English in the first third than the last | 75% | 73% | yes | Solid here, but H5 is pre-registered: Phase 3 tests it properly. Not counted as a finding of this phase. |
| 6 | **IMDb's language lists overstate** (touches H4a). Listed non-English languages heard for under 1 min | 79% | 78% | yes | Solid, but H4a is pre-registered: Phase 3. |
| 7 | **Foreign lines mostly come from characters who don't speak English on screen.** Share of non-English speech by voices also heard 10+ s in English | 12% | 11% | yes | Weak: voice clusters are approximate, and one cluster can merge two people. |
| 8 | **War films carry foreign speech far more often.** Films with 1+ min, War minus the rest | +38 pts | +33 pts | yes | Weak: only 7 and 11 films carry IMDb's War genre. |
| 9 | Films set partly outside the US vs only in the US, films with 1+ min | +29 pts | +37 pts | yes | Solid, but expected. Row 1 is the more interesting way to say it. |

**No relation (also worth knowing):**

- **Box office:** rank correlation with non-English share is −0.04 and −0.15. Box office says nothing either way; the held-out half leans weakly negative.
- **Loudness:** non-English windows are not quieter than English ones in the same film (+1.0 and +0.4 dB). Foreign speech isn't mixed as background.

**Baselines (for context, not findings):** 21% / 23% of films have 1+ min of non-English (17% / 20% of English-original films). 10% / 13% are over 10% non-English. A median 0.2% / 0.3% of speech stays uncertain. Measured speech covers a median 76% / 79% of English-subtitled time.

## Languages heard (exploration half)

Minutes over all films, films with 1+ min, and the top films:

| Language | Minutes | Films | Most in |
|---|---|---|---|
| Korean | 81 | 3 | Parasite, Past Lives, Drive My Car |
| Swedish | 64 | 3 | The Emigrants, Cries & Whispers, Sentimental Value |
| Japanese | 61 | 6 | Drive My Car, Marty Supreme, Lost in Translation |
| Italian | 57 | 5 | Il Postino, The Godfather, Ford v Ferrari |
| Portuguese | 47 | 1 | I'm Still Here |
| Russian | 27 | 2 | Anora, The Shape of Water |
| Arabic | 19 | 4 | Captain Phillips (really Somali), Babel, The Hurt Locker |
| Norwegian | 17 | 1 | Sentimental Value |
| Chinese | 12 | 2 | Everything Everywhere All at Once, Drive My Car |
| Spanish | 11 | 3 | Babel, Il Postino, One Battle After Another |
| French | 10 | 2 | Poor Things, Elizabeth |
| German | 9 | 3 | Tár, The Pianist |

The held-out half's table is in `findings.json`.

## Surprises

- **Sentimental Value** (a Norwegian film) comes out with 8.6 min of Swedish next to 17.2 min of Norwegian. That's probably Norwegian heard as Swedish: another misnamed language, like Somali heard as Arabic. It still counts as non-English. Worth a judge pass or a hand check before any per-language number is shown.
- **Little speech:** The Tree of Life (9.7 min), Dunkirk (12.8), Cries & Whispers (15.6), The Mission and Black Swan (about 19). These look real: sparse dialogue, not broken files.
- **Low speech coverage:** Hacksaw Ridge (32% of subtitled time) and The Return of the King (37%). This is the known loud-scene undercount.
- **Heard but not listed by IMDb:** Dances with Wolves has 6.2 min labeled non-English by ear (Lakota, which Whisper has no code for).

## For Joe

Pick which candidates go on to Phase 3, where they're reported as exploratory next to H1-H5. My recommendation: 1, 2, 3 and 4. They're the most interesting, and they hold on the held-out half. Leave 5 and 6 to their pre-registered tests. Report 7 and 8 only as hints, given their small or fuzzy groups.
