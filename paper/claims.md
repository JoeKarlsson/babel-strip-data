# Claims ledger

Every number in `paper/draft.md`, where it appears and where it comes from. Rebuild the sources with:

- `.venv/bin/python analysis/confirm/confirm.py` → `analysis/confirm/results.json` (`results` below)
- `.venv/bin/python analysis/rq6/rq6.py` → `analysis/rq6/rq6.json` (summarized in `analysis/rq6/README.md`)
- `.venv/bin/python analysis/explore/explore.py` → `analysis/explore/findings.json` (summarized in `analysis/explore/README.md`)
- `python3 paper/headline.py` → `paper/headline.json` (`headline` below)
- `scripts/fold_judges.py` → `analysis/shares.csv`

Percentages are rounded from the fractions in the source.

## Intro and strips

| Number | Sentence (short) | Source |
|---|---|---|
| 28 films (Bleichenbacher); every NFR Western 1945-1976 (Hanes); 8,798 releases (Follows) | intro, prior evidence | `lists/bleichenbacher.csv`; Hanes 2020 abstract in `citation_map.json`; `paper/literature.md` (Follows2018) |
| 351 nominees, 1970-2025 | "all 351 Best Picture nominees" | `headline.films`; `lists/best-picture-nominees.csv` |
| about 298 hours | "about 298 hours of dialogue" | `headline.speech_hours` = 298.2 |
| more than 99.7% English | "median nominee is more than 99.7% English in every decade" | `results.H1["all / main"].by_decade[].median` = 0.0-0.25%, so 99.75-100% English |
| 14 min Italian, 3 Spanish | Godfather Part II | `analysis/shares.csv` row tt0071562 `languages`: it 14.4; es 2.6 |
| 38 min, more than half | Inglourious Basterds | `shares.csv` tt0361748: de 24.2 + fr 13.1 + it 1.1 = 38.4; `non_english` 0.533 |
| 1,016 min, 5.7% | all non-English speech | `headline.non_english_minutes` 1016.3; `non_english_share_of_all_speech` 0.0568 |
| 151, 126, 107, 104, 102, 96, 86 min | top languages | `headline.languages_top[].minutes` (it, fr, pt, ko, de, es, ja) |
| 21 named languages with 1+ min | | `headline.languages_1min_somewhere` = 23 labels (Somali added by the 2026-11-30 correction), minus `other:by-ear` and `other:lakota` |
| Lakota, Māori | | `shares.csv` Dances With Wolves `other:lakota 1.2`, `other:by-ear 6.2`; The Piano `other:by-ear 1.0` (Māori per `STATUS.md` item 11) |

## Plain-English roundings (2026-11-30 readability pass)

| Number in the post | Source |
|---|---|
| about 17 of 298 hours | `headline.non_english_minutes` 1016.4 / 60; `speech_hours` 298.2 |
| one and a half to two and a half hours each (it, fr, pt, ko, de) | `headline.languages_top` 151.2 to 101.6 min |
| twenty-one named languages | `headline.languages_1min_somewhere` 23 labels minus `other:by-ear`, `other:lakota` |
| more than 99% English | `results.H1["all / main"].by_decade[].median` max 0.25% |
| a few seconds per film | 0.1% of the median 49.2 speech minutes (`headline.median_speech_minutes`) = about 3 s |
| one in 30; one in eight | 9 / 258, 12 / 93 (`headline.mostly_non_english`) |
| 56 of 77 past 5% | 77 − 21 (`results.H2["main / 1+ min"]`) |
| a fifth to a third Hindi (Slumdog) | 18-32% (`hypotheses.md` changelog) |
| 2% vs under half a percent (1917) | 2.1% / 0.4% (`rq6.json`) |
| about a fifth in the first fifth | 20.4% (`results.H5.median_first_fifth`) |
| three in four | 75% / 73% (explore README row 5) |
| about two thirds | 70% / 62% (explore README row 1) |
| 16 to 20 points; 24 to 30 winners | explore README row 2 |
| about 85-90% | 89% / 85% (explore README row 3) |
| 12 to 16 scenes; under a third | 12.5 / 16; 29% / 27% (explore README row 4) |
| 18 war films | 7 + 11 (explore README row 8) |

## Narrative pass (2026-11-30)

| Number in the post | Source |
|---|---|
| five guesses: two mostly held, two wrong, one untestable | `analysis/findings.md` verdict table (trend and front-loading falsified; postcarding and IMDb 30% supported; subtitles not testable) |
| about two weeks of the GPU | `STATUS.md` Measuring: first films 2026-11-15, all 351 done 2026-11-29 |
| 275 of 288 clips | `results.hand_label_agreement_by_decade` sums of `agree` / `clear` |

## Phase 3 draft (2026-11-30)

| Number in the post | Source |
|---|---|
| the 21 mostly-foreign nominees, release year, main language, share | `analysis/shares.csv` rows with `non_english` > 0.5; main language = first in `languages` (Babel: ar 5.3, es 4.4, ja 2.9) |
| ceremony = release year + 1 | Academy eligibility by calendar year |
| three for the 2024 ceremony | 2023 releases in the table: Anatomy of a Fall, Past Lives, The Zone of Interest |
| a mostly-foreign nominee every ceremony since 2021 | table: 2020-2025 releases each have one |
| 2000s and 1970s about one in seven over 10% | `results.H1["all / main"].by_decade` 0.145, 0.14 |
| IMDb lists any language spoken, no minimum | IMDb Help Center, Languages (IMDb2026 in citation_map) |
| Hegarty 2024 argues membership | Hegarty2024 (competitor analyst read the page) |
| Red October scene description | George 2025 (Den of Geek), read by the source researcher |

## Joe's own lines (2026-11-30)

| Claim | Source |
|---|---|
| Bong quote "Once you overcome the one-inch tall barrier of subtitles..." | Deadline 2020 via Yahoo, checked on the page 2026-11-30 |
| Blank Check's Kundun episode | Check2026 in citation_map (episode page) |
| Why he went digging, his surprise, wanting films to sound like the US, phones and subtitles, his favorite recent nominees | Joe's own words, 2026-11-30 (opinions, stated as his) |

## Kundun and the why section (2026-11-30)

| Claim | Source |
|---|---|
| Kundun's cast is Tibetan, dialogue in English; hosts ask whether a Western movie could be fully subtitled; "maybe like 40% subtitled" (Basterds) | Blank Check, Kundun episode, YouTube g_fomu69NoE, auto-captions 54:42-55:38 |
| Basterds 53% foreign speech | `shares.csv` tt0361748 `non_english` 0.533 |
| Scorsese: many languages on set; made in English to be seen in the West; Tibetan with subtitles would have gone unseen (paraphrased) | same episode, 57:06-57:36, a host reading Scorsese's account |
| linguistic replacement definition | Bleichenbacher 2008a abstract (citation_map) |
| about two thirds of English-language nominees set abroad under a minute | `analysis/explore/README.md` row 1 (70% / 62%) |
| winners +16 to 20 points; a couple dozen winners per half | explore README row 2 (+20 / +16; 30 and 24 winners) |

## What broke (2026-11-30)

| Claim | Source |
|---|---|
| Gravity: stereo inside 5.1, silent center, no speech; fallback to front L/R; no-speech film fails | `DECISIONS.md` 2026-11-27 |
| Fellowship 228-min extended cut, re-measured | `DECISIONS.md` 2026-11-27 |
| Apocalypse Now first measured from the 196-min Redux | `DECISIONS.md` 2026-11-17 |
| paused for other jobs on the GPU; once waited behind another job for over four hours | project notes, 2026-11-18 and 2026-11-22 |

## H1

| Number | Sentence | Source |
|---|---|---|
| 0.1% both periods; 0-0.2%, 0-0.3% | H1 falsified | `results.H1["all / main"].early/late.median`, `.ci` |
| decade table (films, median, mean, over 10%) | | `results.H1["all / main"].by_decade` |
| a quarter of 2020-25 over 10% | | `by_decade[5].over_10pct` = 0.241 |
| 14%, 10%, 13% | English-original over 10% | `results.H1["English-original / main"].by_decade[5,0,3].over_10pct` = 0.137, 0.104, 0.13 |
| 8 films other cut | | `confirm.OTHER_CUT`; `results.H1["without other cuts / main"]` |
| sensitivity verdicts | "same every way" | `results.H1[*].supported` all False |
| 0.3-1.2% | high-bound decade medians | `results.H1["all / high"].by_decade[].median` |
| 98.8% or more; "about 99% or more" (description) | intro | 1 − max high-bound decade median (0.012) |
| 10%, 2%, 4%, 13%, 4%, 14%; 7 of 51 | English-original row | `results.H1["English-original / main"].by_decade[].over_10pct`, `.n`; titles in `headline.english_original_2020s_over_10pct` |

## H2

| Number | Sentence | Source |
|---|---|---|
| 152 of 208 (73%, 67-79%) | | `results.H2["main / any"]` |
| 133, 58% (50-66%) | 10 s or more | `results.H2["main / 10+ s"]` |
| 77, 27% (18-38%) | 1 min or more | `results.H2["main / 1+ min"]` |
| nearly three quarters past 5% | | 1 − 0.273 |
| 27%, 23%, 39% | 1+ min sensitivity | `results.H2["low / 1+ min"]`, `["high / 1+ min"]`, `["local only / 1+ min"]` `.share` |

## H4

| Number | Sentence | Source |
|---|---|---|
| 8,798 releases | Follows | `paper/literature.md` (Follows2018, FT) |
| 321 of 408, 79% | | `results.H4.h4a` (Filipino and Pashtu mapped 2026-11-30; Somali and Norwegian corrected via `analysis/language-corrections.json`) |
| Patton: only German over 1 min | | `data/film-details.csv` tt0066206 `imdb_languages`; `shares.csv` Patton: de 5.5, fr 0.7, ru 0.2 |
| 43 Whisper can't name | | `results.H4.h4a.listed_whisper_cannot_name` |
| Somali listed, under 1 min | Captain Phillips | `shares.csv` tt1535109 `languages` (ar 7.9; so 0.6); `film-details.csv` lists Somali |
| no H4b film | | `results.H4.h4b.films` = [] |
| 8.8 min, 7.9 min (before correction) | Sentimental Value, Captain Phillips | `results.json` before 2026-11-30 corrections (git 4759976: `H4.unlisted_heard_over_1_min`); now `[]` |

## Academy membership

| Number | Sentence | Source |
|---|---|---|
| 9 of 258 (3%) before 2016; 12 of 93 (13%) from 2016 | | `headline.mostly_non_english.before_2016`, `.from_2016` |
| at least one every year since 2018 | | `headline.mostly_non_english.per_year` |
| 2 of 63 in 2009-2015 | | `per_year` 2009-2015 sum (2009: 1, 2012: 1); nominees per year from `shares.csv` |
| 13% (2016) to 20% (2019); Muñoz quote | | Kay 2019 (Screen Daily), checked on the page 2026-11-30 |
| 22% in 2020; held at 21-22% since | | Kay 2020 ("22.17% of overall membership"), AP 2025 (21%), AP 2026 (22%), all checked on the page |
| Wikipedia lists 8 before 2016 (incl. Babel) | | en.wikipedia.org/wiki/List_of_foreign-language_films_nominated_for_Academy_Awards (fact-checker, 2026-11-30, raw wikitext); the audio adds Inglourious Basterds (53%), `shares.csv` |
| ten nominees from 2009 | | Wikipedia, Academy Award for Best Picture |
| Whisper heard The Piano's Māori as English | | `STATUS.md` item 11 |
| Bleichenbacher's 28 films, 1984-2003 | | Bleichenbacher 2012 (Multilingua), checked in its text by the source researcher |
| 55% of 2025 class; 21% international | | Associated Press 2025, checked on the page |
| 22% after 2026 class | | Associated Press 2026, checked on the page |

## RQ6

| Number | Sentence | Source |
|---|---|---|
| first 26 films; Slumdog 18-32% Hindi | | `hypotheses.md` changelog 2026-11-17 |
| 281 non-pilot films with a script; 29 aligned | | `analysis/rq6/README.md` steps 1-2, Result table |
| 28 of 29, 97%, 90-100% | | README Result, pre-registered row (96.6%, 89.7-100%) |
| under 1% vs 2-15% | | README opening paragraph and aligned table |
| Life of Pi 6.8% / 4.0% | | README, the exception |
| 24 of 25 | English-original | README Result row |
| Decade bars: under 1% / 1-10% / over 10% of nominees, 1970s to 2020-25: 70/16/14, 72/26/2, 76/16/8, 75/11/15, 74/19/7, 60/16/24 (%) | short article: decades chart | `paper/article/chart_decades_bars.py` over the blog figures' `data.json` `films`; nominee counts and over-10% counts asserted against the H1 decade table |
| 23 of 24 (short article: chart and text) | English-language films, split by the audio (measured share 50% or less) instead of TMDB | `paper/article/chart_scripts_dots.py` over the blog figures' `data.json` `scripts` (29 films); asserted in the script |
| 26 of 29 | generous markers | README Result row "Also carry a speaker's marker" |
| 101 of 110 | any non-English, aligned | `headline.rq6_selection.aligned_any_non_english` |
| 40 of 70 | scripts marking any line | `headline.rq6_selection.script_marks_any_line` |
| 1917: 2.1% vs 0.4% | | `analysis/rq6/rq6.json` films[1917] `planned_share` 0.0214, `measured_share` 0.004 |
| 16 for 16 | fallback | README Result, fallback row |
| Avatar's Na'vi, Dune (2021) Chakobsa | | `rq6.json` films[Avatar], films[Dune] `planned_languages` |
| Letters from Iwo Jima English-original | | `data/film-details.csv` tt0498380 `tmdb_original_language` en |
| 5 of 49 | 2020-25 without Zone and Minari | 7 − 2 of 51 − 2, from `headline.english_original_2020s_over_10pct` |

## H5

| Number | Sentence | Source |
|---|---|---|
| 77 films; median 20% (16-24%) | | `results.H5.n`, `.median_first_fifth` 0.204, `.median_ci` |
| 4 films over half | | `results.H5.over_half` 0.052 × 77 = 4 |
| 18% before 2000, 23% after | | `results.H5.before_2000.median` 0.182, `.from_2000.median` 0.226 |
| 19-23% in every rerun | | `results["H5 sensitivity"][*].median_first_fifth` 0.226, 0.191, 0.212 (main 0.204) |
| 75% and 73% more in first third | | `analysis/explore/README.md` row 5 |

## H3

| Number | Sentence | Source |
|---|---|---|
| 16 of 351 forced tracks | | `headline.releases_with_forced_subtitles` |
| 20 films, 5 before 2000 | | `results.H3.n`; `results.H3["1970-1999"].n` |
| 6% vs 37%; 0-100% | | `results.H3["1970-1999"].median_translated` 0.059, `.median_translated_ci`; `["2000-2025"]` 0.367 |
| Basterds 2.5% | | `results.H3.films` Inglourious Basterds `translated` 0.025 |
| 14% to 4%; 80% to 60% | tag share | `results.H3["1970-1999"/"2000-2025"].median_tagged` 0.141/0.036, `.any_tag` 0.8/0.6 |
| one frame every 10 s | | `DECISIONS.md` 2026-11-16 |

## Exploratory

| Number | Source |
|---|---|
| 176 / 175 films; nine candidates | `analysis/explore/README.md` intro and table (rows 1-9) |
| 70% / 62% | explore README row 1 |
| +20 / +16 points; 30 and 24 winners | explore README row 2 |
| 89% / 85% | explore README row 3; `findings.json` `top10_concentration` |
| 12.5 / 16 scenes; 29% / 27%; 60 s | explore README row 4; `findings.json` `one_scene` |
| +38 / +33; 7 and 11 war films | explore README row 8 |
| 12% voices | explore README row 7 (12% / 11%) |
| −0.04 / −0.15 | explore README, No relation |

## How I counted

| Number | Source |
|---|---|
| 8 other cuts and their lengths | `DECISIONS.md` 2026-11-18, 2026-11-23; `STATUS.md` item 9 (Star Wars) |
| windows 1-10 s | `analysis/DATA.md` `pipeline.min_window`, `max_window` |
| 50% agree threshold; 40% second pass; 10 s | `DATA.md` `pipeline.min_probability`, `min_agreed_seconds`; `DECISIONS.md` 2026-11-16 |
| 7,421 windows judged | `DATA.md` judged.json `windows` |
| about $200; 236 failed calls | `STATUS.md` Measuring, Judges |
| decade agreement table; 2 to 6 films; 20 to 122 clips | `results.hand_label_agreement_by_decade` (`films`, `clear`, `agree`) |
| 107 of 117 (91%) | sum of `caught_not_english` / `heard_not_english` |
| 9 of the 10 misses via judges | sum of `missed_via_judges` |
| 3 of 171 English clips called foreign | sum of `clear` (288) − `heard_not_english` (117) = 171 heard English; disagreements 288 − 275 `agree` = 13, minus the 10 misses |
| 17 of 21 | sum of `uncertain_not_english` / `uncertain_heard` over decades (1+2+6+5+3+0 / 3+2+6+6+4+0) |
| 0.2-0.4% uncertain | `results.accuracy_by_decade[].median_uncertain_share` 0.0021-0.0042 |
| 10,000 resamples | `results.bootstrap_reps` |
| dates 2026-11-15, -17, -18 | `hypotheses.md` header and changelog; git log of `hypotheses.md` |
| 2026-11-16 rule tuning | `DECISIONS.md` 2026-11-16 (Godfather II and Call Me by Your Name clips) |
| Bleichenbacher 28 films, 1984-2003 | `lists/bleichenbacher.csv` (from the book's Table 3, pp. 41-42) |

## Limitations

| Number | Source |
|---|---|
| French 3 of 8 heard, pipeline 1 | `STATUS.md` Known weaknesses |
| 69% median coverage; RotK 36% | `STATUS.md` Open work, loud scenes (139 films; RotK 36-40%) |
| Dune: Part Two 14% uncertain | `STATUS.md` Measuring |
| Cheng, the day after the win | Cheng's page dated March 13, 2023; the 95th Academy Awards were March 12, 2023 |

## Citations checked only against an abstract or a summary

- Sternberg 1981: the "two poles" description is from the literature review's reading (FT for the terms).
- Shohat and Stam 1985: "having the whole world speak English" paraphrases O'Sullivan 2007's quotation of them ("ventriloquizes the world"), checked in O'Sullivan's text.
- Wahl 2005: "postcarding" quoted via O'Sullivan 2007, checked in O'Sullivan's text.
- De Bonis 2025: abstract only, including the quoted "quantitatively reduced presence of secondary languages".
- Hanes 2020: abstract only (Portuguese): every National Film Registry Western 1945-1976, Spanish in 63%, "nenhum padrão diacrônico".
- Verga 2024: abstract; the claim is limited to grading text.
- Bleichenbacher 2008 (book): corpus size and years from the book's Table 3 as compiled in `lists/bleichenbacher.csv`. 2008a (article): abstract.
- Cheng 2023: quote checked on the page, 2026-11-30.

## Short article version (2026-11-30)

| Number in the article | Source |
|---|---|
| 10 of the 14 nominees from 2020-25 over 10% are mostly in another language | `analysis/shares.csv`: 14 films from 2020-2025 with `non_english` > 0.10; 10 of them > 0.5 (`headline.mostly_non_english.per_year` 2020-2025: 1+1+1+3+2+2) |
| English-language nominees (audio share 50% or less) over 10% non-English, by decade: 5/48, 1/50, 2/48, 4/51, 3/85, 4/48 (10%, 2%, 4%, 8%, 4%, 8%); 2020-25: Anora, Conclave, Everything Everywhere All at Once, The Brutalist; "about one in 12" | `analysis/shares.csv` `non_english`, grouped by release decade. Replaces the blog's TMDB-minus-two "5 of 49", which kept Past Lives (63% Korean) while dropping Minari and The Zone of Interest |
| middle film of every decade under 0.3% non-English; "a few seconds" | `results.H1["all / main"].by_decade[].median` max 0.25%; 0.25% of the median 49.2 speech minutes is about 7 s |
| Slumdog Millionaire "about a fifth" Hindi | `analysis/shares.csv` tt1010048 `non_english` 0.215 (Hindi 6.3 of 32.2 min); the blog's "a fifth to a third" is the pilot run's 18-32% |
| 107 of the 117 clips heard as foreign | sum of `caught_not_english` / `heard_not_english` (row in How I counted above) |
| about two thirds of the dialogue picked up against the subtitles | project notes: measured speech covers a median 69% of subtitled time (139 films) |
| Every Academy member can vote for Best Picture | Wikipedia (2026), Academy Award for Best Picture (`paper/draft.md` cites it) |
| Gravity no speech; Fellowship 228-minute extended cut | project notes, 2026-11-27 (rows in What broke above) |
