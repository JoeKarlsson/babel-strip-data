# Hypotheses

Written 2026-11-15, before any film was measured. This file's first commit is the record of what was predicted. Later edits go in a dated changelog at the bottom; the predictions above it don't change.

The sample is the Best Picture nominees for films released 1970-2025 (`lists/best-picture-nominees.csv`), plus Bleichenbacher's 28 films and the 50% rule films (`lists/`). "Share" means seconds of speech in a language divided by all seconds of speech the pipeline labels, per film. Medians are taken over films, with bootstrap intervals from resampling films.

## H1. Hollywood is getting more multilingual

Andrew Cheng (The Conversation, March 2023) argued for a trend toward "linguistic realism."

- Prediction: the median non-English share of speech rises by decade, and the 2010-2025 median is at least double the 1970-1989 median.
- Falsified if the bootstrap intervals for those two periods overlap.

## H2. Most foreign language is decoration

Chris Wahl (2005) called token use of a foreign language "postcarding."

- Prediction: among nominees with any non-English speech, most have that speech under 5% of their total speech.

## H3. Subtitles replaced "[speaking German]"

- Prediction: the share of non-English speech covered by a forced-subtitle track rises over time.
- Prediction: the share left untranslated (tagged in captions but not subtitled) falls over time.

## H4. The official language lists are wrong

- Prediction: at least 30% of the secondary languages IMDb lists for these films add up to under one minute of speech.
- Prediction: at least one nominee with more than 10% non-English speech lists only English.

## H5. Foreign language comes first, then the film switches to English

This is the convention in *The Hunt for Red October*, where the Russian dialogue turns into English partway through a scene.

- Prediction: in films with non-English speech, a larger share of it falls in the first 20% of the runtime than in the remaining 80%.
- Prediction: this front-loading is weaker in films released after 2000.

## Changelog

- **2026-11-17: Added RQ6, page vs screen.** Added after the 26 pilot films were measured. The idea came from one of them: Slumdog Millionaire's script has no Hindi markers, but its audio measures 18-32% Hindi. The pilot films are therefore excluded from the test of this prediction.

  **RQ6. Do films carry more foreign language than their scripts planned?** Scripts write foreign dialogue in English and mark it ("(in German)", "SUBTITLED", a note at the top). Each nominee's script on Bechdel Script Test's shelf is parsed for those markers. Its lines are aligned to subtitle timings with Bechdel Script Test's page-vs-screen method, which gives the script's planned non-English share of dialogue. That share is then compared with the measured share.
  - Prediction: in most films with any non-English speech, the measured non-English share exceeds the script's planned share.
  - Also reported: which languages appear on screen with no marker in the script, and the reverse. Aligned script lines marked with a language serve as a third, independent label for windows the audio models leave uncertain.

- **2026-11-18: Added a sensitivity analysis for H1 and an accuracy check by decade.** Both were added while the full run was under way (30 of about 350 films measured, none of them analysed for H1), after a literature review (`paper/literature.md`). Neither changes a prediction or its test.

  **H1, split by original language.** More recent nominees are foreign-language films (*Roma*, *Minari*, *Parasite*). H1 could come out true only because such films joined the list, while English-language films stayed as they were, which is not what the trend's proponents mean. H1 is tested as written on all nominees, and also reported for nominees whose original language is English (`tmdb_original_language` in `data/film-details.csv`). This split is a sensitivity analysis, not a new prediction.

  **Accuracy by decade.** The hand labels so far cover 2003-2009 and the 1970s. If the pipeline is less accurate on older mixes, or leaves more windows uncertain in some decades, part of a trend could come from the measurement itself. So: hand-label films from every decade (`media/labeling/decades.html`), report English-vs-not agreement with the pipeline by decade, and report the uncertain share of speech by decade next to H1. If agreement or the uncertain share differs clearly between decades, the H1 result is reported with that caveat.
