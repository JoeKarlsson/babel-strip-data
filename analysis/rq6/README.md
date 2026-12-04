# RQ6: page vs screen

**Do films carry more foreign language than their scripts planned?** Yes. In 28 of the 29 films that could be tested, the share of speech we measured as non-English is larger than the share the screenplay marked as non-English (97%, 95% bootstrap interval 90% to 100%). The prediction in `hypotheses.md` ("in most films with any non-English speech") holds.

The gap is usually large. Most scripts mark well under 1% of their dialogue as foreign, while the films run 2% to 15%, and the foreign-language films (*Amour*, *Parasite*, *The Zone of Interest*) are written entirely in English translation with nothing marked.

Rerun with `.venv/bin/python analysis/rq6/rq6.py` (about 4 minutes; needs `node` and the sibling `bechdel-test` repo). Results are in `rq6.json`.

## How it was done

1. **Scripts.** Bechdel Script Test's shelf has a script for 307 of the 351 nominees, matched by IMDb ID through that repo's hand-checked `scripts/manifest.json`. No title guessing was needed. *E.T.* and *The Artist* each have two scripts there, and the one Bechdel Script Test analyzed was used. `seabiscuit.txt` is on the shelf but is an interview, not a script, and the manifest leaves it unmatched.
2. **Pilot films left out (26).** These are the strips made on Joe's Mac before 2026-11-17, found in the data as the strips without `pipeline.qwen_weights`: 25 films, plus *Apocalypse Now*, whose pilot run was the Redux (`films/redux-tt0078788`). All 26 have scripts, which leaves 281 films.
3. **Markers.** Each script is searched for parentheticals that name a language ("(in German)", "(IN FRENCH; SUBTITLED)", "(SOMALI, SUBTITLED)", "(GERMAN V.O.)", a cue like "HANS (IN GERMAN)", or a note such as "(Note: they speak in Tamil throughout the following dialogue)"). Bare "(subtitled)" counts as non-English with no language named. "(in English)" counts as English. Sign language ("ASL - subtitled") is left out of both sides, because the audio can't hear it.
4. **Alignment.** Bechdel Script Test's page-vs-screen method (v1.0) runs unchanged through `align_lines.js`. It lines up each script's dialogue with up to 9 English subtitle versions and gives every subtitle line to the script line it came from. **Planned share** is the screen time of subtitle lines given to marked script lines, divided by the screen time of all subtitle lines given to any script line. Nothing was ported to Python. The one addition is a marker sentinel put into the script text before the method's own parser reads it. Lines are then mapped back to the unmarked parse, and every tested film kept 98% or more of its lines in place.
5. **Measured share** is `non_english` in `analysis/shares.csv`, which includes the judges and hand labels. A film is tested if it has at least 1 minute of measured non-English speech.

## Result

| | n | measured > planned | share | 95% CI |
|---|---|---|---|---|
| **Pre-registered test** (aligned films) | 29 | 28 | 96.6% | 89.7%–100% |
| Also count action prose ("She answers in German.") | 29 | 27 | 93.1% | 82.8%–100% |
| Also carry a speaker's marker through the scene | 29 | 26 | 89.7% | 75.9%–100% |
| Measured low bound (uncertain speech counted as English) | 29 | 28 | 96.6% | 89.7%–100% |
| Planned share by line count, not screen time | 29 | 28 | 96.6% | 89.7%–100% |
| English-original films only | 25 | 24 | 96.0% | 88.0%–100% |
| Fallback: films that couldn't be aligned, by line count | 16 | 16 | 100% | 100%–100% |

The bootstrap resamples films 10,000 times with seed 20261117.

The one exception is *Life of Pi*. Its script marks 29 lines as Tamil, Japanese or subtitled (6.8% planned). We measured 4.0% non-English, and at most 5.4% even counting all uncertain speech as non-English. We heard under a minute of Tamil and no Japanese, so the Japanese investigators' marked lines were apparently played in English.

### Films tested (aligned)

"Generous" adds action prose and carries a speaker's marker through the scene. The last two columns list languages with at least a minute measured but no marker in the script, and the reverse.

| Film | Measured | Planned | Generous | Marked lines | Measured > planned | On screen, not in script | In script, not on screen |
|---|---|---|---|---|---|---|---|
| The French Connection (1971) | 14.5% | 0.6% | 0.6% | 32 | yes | – | – |
| Julia (1977) | 3.6% | 0.7% | 6.2% | 16 | yes | – | de, fr, ru |
| Reds (1981) | 3.4% | 0.2% | 0.2% | 7 | yes | – | – |
| Out of Africa (1985) | 2.1% | 0.0% | 1.5% | 1 | yes | – | sv |
| Witness (1985) | 5.4% | 0.0% | 1.1% | 0 | yes | de | – |
| Moonstruck (1987) | 3.4% | 0.0% | 0.0% | 0 | yes | it | – |
| Schindler's List (1993) | 6.5% | 0.0% | 0.0% | 0 | yes | de, he | – |
| The Piano (1993) | 5.6% | 0.0% | 4.4% | 1 | yes | – | – |
| Braveheart (1995) | 3.4% | 0.0% | 3.0% | 11 | yes | – | la |
| The English Patient (1996) | 5.4% | 0.7% | 3.1% | 6 | yes | – | – |
| Crouching Tiger, Hidden Dragon (2000) | 99.2% | 0.0% | 0.0% | 0 | yes | zh | – |
| Traffic (2000) | 15.7% | 0.2% | 0.2% | 1 | yes | – | – |
| A Serious Man (2009) | 6.2% | 0.0% | 44.9% | 1 | yes | yi | he |
| Toy Story 3 (2010) | 2.3% | 0.0% | 0.0% | 0 | yes | es | – |
| Midnight in Paris (2011) | 3.4% | 0.0% | 0.6% | 0 | yes | fr | – |
| Amour (2012) | 99.0% | 0.0% | 0.0% | 0 | yes | fr | – |
| Django Unchained (2012) | 1.3% | 0.3% | 0.6% | 2 | yes | – | fr |
| Life of Pi (2012) | 4.0% | 6.8% | 9.1% | 29 | **no** | – | ja, ta |
| Zero Dark Thirty (2012) | 2.5% | 0.6% | 1.1% | 3 | yes | – | ar, ps |
| The Wolf of Wall Street (2013) | 0.8% | 0.0% | 0.0% | 0 | yes | – | – |
| Bridge of Spies (2015) | 5.3% | 0.0% | 3.8% | 2 | yes | – | – |
| The Revenant (2015) | 9.6% | 0.0% | 0.0% | 1 | yes | fr | other:lakota |
| Lion (2016) | 32.8% | 0.6% | 3.9% | 4 | yes | – | – |
| The Shape of Water (2017) | 8.0% | 0.1% | 0.1% | 20 | yes | – | – |
| Parasite (2019) | 99.5% | 0.6% | 1.7% | 2 | yes | – | – |
| All Quiet on the Western Front (2022) | 97.6% | 0.0% | 0.6% | 1 | yes | de | fr |
| Triangle of Sadness (2022) | 3.8% | 0.0% | 0.0% | 0 | yes | sv | – |
| Poor Things (2023) | 4.2% | 0.0% | 0.0% | 0 | yes | fr | – |
| The Zone of Interest (2023) | 97.3% | 0.0% | 0.0% | 0 | yes | de | – |

### Fallback: line-count share (not aligned)

| Film | Measured | Planned (lines) | Generous | Marked lines | Measured > planned | On screen, not in script | In script, not on screen | Why not aligned |
|---|---|---|---|---|---|---|---|---|
| M\*A\*S\*H (1970) | 1.7% | 0.1% | 0.1% | 1 | yes | ja | ko | no subtitles |
| Patton (1970) | 10.5% | 0.0% | 0.8% | 0 | yes | de | – | no subtitles |
| Cabaret (1972) | 5.2% | 0.0% | 1.0% | 0 | yes | de | – | no subtitles |
| Missing (1982) | 2.1% | 0.8% | 4.4% | 8 | yes | – | – | no subtitles |
| A Room with a View (1986) | 1.7% | 0.0% | 0.0% | 0 | yes | it | – | no subtitles |
| Munich (2005) | 10.2% | 5.9% | 9.4% | 57 | yes | – | el, he | no subtitles |
| Letters from Iwo Jima (2006) | 92.1% | 0.0% | 0.0% | 0 | yes | ja | – | no subtitles |
| Captain Phillips (2013) | 17.5% | 2.5% | 4.2% | 23 | yes | ar | so | no subtitles |
| Anatomy of a Fall (2023) | 61.1% | 0.0% | 0.0% | 0 | yes | fr | – | script unreadable by the parser |
| Anora (2024) | 28.7% | 19.2% | 35.3% | 217 | yes | – | hy | no subtitles |
| Conclave (2024) | 22.1% | 4.1% | 5.0% | 27 | yes | – | – | no subtitles |
| Emilia Pérez (2024) | 85.0% | 0.0% | 0.0% | 0 | yes | es | – | script unreadable by the parser |
| I'm Still Here (2024) | 99.5% | 0.0% | 0.0% | 0 | yes | pt | – | no subtitles |
| The Brutalist (2024) | 11.8% | 3.5% | 4.8% | 40 | yes | it | yi | no subtitles |
| Marty Supreme (2025) | 8.7% | 0.0% | 0.9% | 0 | yes | ja | – | no subtitles |
| Sentimental Value (2025) | 69.0% | 0.8% | 2.9% | 8 | yes | – | fr | no subtitles |

"No subtitles" means Bechdel Script Test never downloaded subtitles for the film. Every film in the table has a script that parses except *Anatomy of a Fall* and *Emilia Pérez*, whose text reads as a bad scan to Bechdel Script Test's parser.

## Caveats

- **Markers undercount by convention.** Writers often mark only the first line of a foreign exchange, or put one note at the top ("All scenes in which Germans speak will be shot in German", in *Patton*). Such notes can't be pinned to lines, so they are recorded in `rq6.json` (`script_notes`) but not applied. The two generous variants try to catch more, and the result still holds at 90%.
- **A whole-film translation reads as 0% planned.** The 4 foreign-language films in the aligned set win trivially. The English-original-only row (24 of 25) shows they don't drive the result.
- **Foreign lines can go unaligned.** Subtitle files often leave out foreign dialogue that is burned into the picture, which pulls the screen-time planned share down. For example, *The Shape of Water* marks 20 lines (3% of its lines) but they get only 0.1% of aligned time. Across the 222 aligned films, 191 of the 345 marked lines match no subtitle at all (`marked_lines_unmatched` in `rq6.json`). The line-count variant (28 of 29) shows this doesn't drive the result.
- **The denominators differ.** The measured share is a share of the audio's labeled speech time, and the planned share is a share of subtitle time. Both are shares of dialogue time, but from different sources and possibly different cuts.
- **The method was run, not copied.** For 159 films the recomputed alignment matches Bechdel Script Test's published `data/screen` record exactly. For 68 the subtitle version is the same, but the script word counts differ by about 1%, because those records predate the parser fixes of 2026-11-18 and 2026-11-22. 54 have no published record.
- **Parser false positives seen** (from reading marked lines in about a dozen scripts):
  - Character descriptions: "(Irish, 40's)" in *Conclave* and "(in German Nazi style uniforms)" in *Sentimental Value* were caught, and both are now rejected. A bare "(Irish)" describing a character in *Capote*, which is not tested, still counts as a marker.
  - "(fictitious character - no subtitle)" in *Patton*, across two lines, read as "subtitled". Fixed.
  - Action prose is the noisy part, which is why it's only a sensitivity. "Michener talks to the driver in German" (*Bridge of Spies*) and a song "In Italian" (*The Godfather*) each marked the next English line. In *A Serious Man*, "he mutters in Yiddish - the dialogue subtitled" marks its whole long first scene, which is why that film's generous share is 45%.
- **Not done:** the pre-registration's "third, independent label" for windows the audio left uncertain (from aligned, marked script lines). It needs subtitle times mapped onto each film's own cut, and this run doesn't do that.
