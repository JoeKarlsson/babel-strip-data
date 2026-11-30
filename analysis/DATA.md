# Babel Strip data dictionary

What every file in the Babel Strip dataset holds: spoken languages in the 351 Best Picture nominees released 1970-2025. The site and the research post both read from this file, so every field here is checked against the script that writes it and against the files themselves (surveyed on the measuring machine, 2026-11-29). Where the code doesn't make a field's meaning clear, it says "unclear".

Conventions used below:

- **Seconds** are seconds from the start of the film's saved audio, rounded to 2 decimals unless stated.
- **Share** is a fraction from 0 to 1 (not a percent), rounded to 3 decimals. It is `null` (empty in CSV) when its denominator is 0.
- **Language codes** are Whisper's codes: ISO 639-1 (`en`, `de`, `zh`) plus a few of Whisper's own (`haw`, `yue`). `uncertain` is not a language: it means the local models didn't settle the window.
- **Window**: one stretch of speech, at most 10 s long and at least 1 s, cut from what Silero VAD found. A film's windows are the same in `strip.json`, `enrich.json` and `speakers.npy`, in the same order. `judged.json` holds a subset of them. Windows are matched across files by `start`.
- `pipeline.commit` fields name the git commit of this repo that produced the file.

## Where things are

**What this public dataset includes.** Of the per-film files below, only `strip.json`, `judged.json` and `enrich.json` are published, under `films/<imdb_id>/`, and `enrich.json` without its `transcript`, `translation` and `transcript_language` fields. The audio, frames, subtitle tracks, scene cuts and probe files are not included. They stay with the measuring machine, because they are copies of or derived from the films.


| Path | Count | Written by |
|---|---|---|
| `films/<imdb_id>/strip.json` | 351 | `scripts/babel_strip.py`  |
| `films/<imdb_id>/enrich.json` | 351 | `scripts/enrich.py` |
| `films/<imdb_id>/speakers.npy` (not published) | 351 | `scripts/enrich.py` |
| `films/<imdb_id>/judged.json` | 351 | `scripts/judge.py` |
| `films/<imdb_id>/probe.json` | 351 | the capture step (not published) |
| `films/<imdb_id>/dialogue.opus` | 351 | the capture step (not published) |
| `films/<imdb_id>/subtitles/` | 351 (143 of them empty) | the capture step (not published) |
| `films/<imdb_id>/frames/` | 351 | the capture step (not published) |
| `films/<imdb_id>/surround.opus` | 345 | the capture step (not published) |
| `films/<imdb_id>/cuts.json` | 345 | the capture step (not published) |
| `films/<imdb_id>/strip.server.json` (not published) | 3 | a `babel_strip.py` rerun on a second machine |
| `films/<imdb_id>/judged.json.key-limit-2026-11-29` (not published) | 2 | `scripts/judge.py` (superseded runs) |
| `films/redux-tt0078788/`, `films/extended-tt0120737/` (not published) | 2 | alternate cuts, see below |
| `analysis/shares.csv` | 1 row per film | `scripts/fold_judges.py` |
| `analysis/hand-labels-*.json` | 6 files | the hand-labeling page (`scripts/make_labeling.py`, `scripts/labeling.html`) |
| `lists/best-picture-nominees.csv` | 351 rows | `scripts/fetch_best_picture.py` (not published) |
| `lists/bleichenbacher.csv`, `lists/fifty-percent-rule.csv` (not published) | 28 and 7 rows | compiled by hand |
| `data/film-details.csv` | 351 rows | `scripts/fetch_film_details.py` (not published) |
| `data/caption-tags.csv`, `data/layer1-films.csv` (not published) | 3,137 and 253 rows | `scripts/caption_tags.py` |

`<imdb_id>` is the film's IMDb ID (`tt0099348`), the key that joins every file and CSV.

### Films that differ from the rest

- **The 6 pilot films** (`tt0253474`, `tt0449467`, `tt1010048`, `tt1193138`, `tt13238346`, `tt6710474`) were captured on 2026-11-15, before capture saved more. They have no `surround.opus` and no `cuts.json`, their `enrich.json` has `mix_db_per_minute: null`, their `probe.json` has no `chapters`, their `frames/` hold one frame a minute named `001.jpg`, and their `subtitles/` hold text tracks only.
- **Films without `pipeline.qwen_weights` (25 films, plus the Redux)**: strips made before 2026-11-17, the Mac pilot runs with full-precision Qwen. Every later strip has it.
- **Alternate cuts**, kept for comparison and not part of the 351: `redux-tt0078788` is Apocalypse Now Redux (no `judged.json`); `extended-tt0120737` is a 228-minute extended cut of The Fellowship of the Ring, measured by mistake and replaced by the theatrical cut on 2026-11-28. `scripts/fold_judges.py` reads only `tt*` folders, so neither reaches `analysis/shares.csv`. Hand labels can name these folders as their `film`.
- **The Deer Hunter** (`tt0077416`) was judged with `--also zh`, so its `judged.json` also holds 4 windows labeled `zh`, not only uncertain ones.

## strip.json

The measurement: which language each speech window is in, from two local models (Whisper large-v3 language ID and Qwen2.5-Omni-7B asked which language it hears). Written by `scripts/babel_strip.py`, run by the batch runner (not published) on `dialogue.opus`. Never changed by later steps (`--relabel` can redo `label`, `film_languages`, `totals`, `non_english` and `minutes` in place, from `agreed`).

| Field | Type | Unit | Meaning |
|---|---|---|---|
| `film` | string | | Basename of the audio file measured. Always `dialogue.opus`. |
| `duration` | number | seconds | Length of the decoded audio (`dialogue.opus`). |
| `pipeline` | object | | What produced the numbers. |
| `pipeline.commit` | string | | Short git commit of the run; `-dirty` suffix if the repo had uncommitted changes (1 film). 30 different commits across the films. Not updated by `--relabel`. |
| `pipeline.whisper` | string | | Whisper model, always `large-v3`. |
| `pipeline.qwen` | string | | Qwen model, always `Qwen/Qwen2.5-Omni-7B`. |
| `pipeline.qwen_weights` | string | | `int8` (CUDA, torchao int8 weight-only) or `bf16` (a Mac). **Absent** on the 25 films' strips (and the Redux's) made before 2026-11-17; all of them were Mac runs. |
| `pipeline.min_probability` | number | probability 0-1 | Whisper's minimum probability for a window the two models agree on: 0.5. |
| `pipeline.min_pause_ms` | integer | ms | Silero VAD's minimum silence that splits speech: 1000. |
| `pipeline.max_window` | number | seconds | Longest window: 10.0. |
| `pipeline.min_window` | number | seconds | Shortest window; a shorter speech span is dropped, a shorter leftover joins the previous window: 1.0. |
| `pipeline.min_agreed_seconds` | integer | seconds | A language joins `film_languages` once both models agreed on it for this long: 10. |
| `pipeline.restricted_min_probability` | number | probability 0-1 | Minimum Whisper probability for the second-pass label: 0.4. |
| `audio_track` | object | | The ffprobe entry of the audio stream measured. Because the pipeline runs on `dialogue.opus`, this describes `dialogue.opus` (always `index` 0, `channels` 1), not the film's original track; tags are carried over from the original track. The original track is in `probe.json` (`babel_strip_audio_stream`). |
| `audio_track.index` | integer | | Stream index in the measured file. |
| `audio_track.channels` | integer | | Channel count (1 for every film). |
| `audio_track.tags.language` | string | | The track's language tag, ISO 639-2 (`eng`). Spelled `LANGUAGE` in 4 films (`tt0082846`, `tt0104036`, `tt0117589`, `tt0375063`); absent in 15. |
| `audio_track.tags.title` | string | | The track's title tag, when it had one (177 films; `TITLE` in 1). |
| `audio_track.disposition.default` | integer | 0/1 | Whether the track was flagged default. **Absent** on 43 films' strips made before 2026-11-18. |
| `film_languages` | array of strings | | The film's own languages: every language both models agreed on for at least `min_agreed_seconds`, plus `en`. Sorted. The second pass may only pick from these. |
| `totals` | object | seconds | Seconds of speech per final `label` (`en`, `uncertain`, `de`, ...). A key is present only if the label occurs. |
| `non_english` | object | | Non-English share of the speech, as a range, from the final labels. |
| `non_english.low` | number | share | Labeled non-English seconds / all speech seconds (uncertain counted as English). |
| `non_english.high` | number | share | (Labeled non-English + all uncertain seconds) / all speech seconds. |
| `non_english.labeled_non_english` | number | share | Labeled non-English seconds / labeled seconds (uncertain left out). The headline local share. |
| `non_english.uncertain_whisper_non_english` | number | share | Share of uncertain seconds where Whisper's top guess is not English; `null` with no uncertain speech. A high value means the uncertain windows lean non-English. |
| `minutes` | array of objects | seconds | One object per started minute of the film (`ceil(duration / 60)` entries); each maps a final label to its seconds in that minute. `{}` for a minute with no speech. A window crossing a minute boundary is split between the two. |
| `segments` | array of objects | | One per speech window, in time order. |
| `segments[].start` | number | seconds | Window start. |
| `segments[].end` | number | seconds | Window end. |
| `segments[].label` | string | | **The final label**, after the second pass: Whisper's best guess among `film_languages` if that guess's probability is at least 0.4, else `uncertain`. Every share and total uses this. |
| `segments[].agreed` | string | | The two-model label before the second pass: Whisper's language if Qwen gave the same code and Whisper's probability was at least 0.5, else `uncertain`. Can differ from `label` either way. |
| `segments[].whisper` | [string, number] | [code, probability 0-1] | Whisper's top language and its probability. |
| `segments[].whisper_top3` | array of [string, number] | [code, probability 0-1] | Whisper's three most likely languages, most likely first. |
| `segments[].qwen` | string | | Qwen's raw answer: the first word of its reply, punctuation stripped, not normalized. Usually a lowercase ISO 639-1 code, but free text in places (`EN`, `English`, `itl`, `heb`, `he-il`); can be empty. 50 distinct values across the films. |

## strip.server.json

3 films only (`tt0071562` The Godfather Part II, `tt0099348` Dances with Wolves, `tt0361748` Inglourious Basterds). A rerun of `babel_strip.py` on the measuring machine over the same `dialogue.opus`, written by the batch runner (not published) (`rerun_one`) to check the server against the earlier Mac run. Same fields as `strip.json`, with `pipeline.qwen_weights: int8`. The comparison results (`scripts/compare_strips.py`) are in the worker's state, not in the film folder. Not read by `scripts/fold_judges.py`: `strip.json` stays the measurement for these films.

## enrich.json

What was said in each window, how loud, and by which voice cluster. Written by `scripts/enrich.py` from `strip.json`, `dialogue.opus` and `surround.opus`. Transcripts are machine output on short clips: good for counting words and spotting phrases, not for quoting.

| Field | Type | Unit | Meaning |
|---|---|---|---|
| `pipeline.strip_commit` | string | | `pipeline.commit` of the `strip.json` it read (matches in all films). |
| `pipeline.whisper` | string | | `large-v3`. |
| `pipeline.speaker_model` | string | | `speechbrain/spkrec-ecapa-voxceleb` (ECAPA speaker embeddings). |
| `pipeline.speaker_distance` | number | cosine distance | Clustering cutoff: two voices closer than this join one cluster (0.6, marked provisional in the code). |
| `speakers` | integer | count | Number of voice clusters in the film (9 to 378, median 192). Approximate: clusters are not people. |
| `mix_db_per_minute` | array of numbers, or `null` | dBFS | RMS level of the whole soundtrack (`surround.opus` downmixed to mono at 16 kHz), one value per 60 s, same length as `strip.json` `minutes`. A value is `null` for a fully silent minute (10 films have at least one). `null` for the 6 pilot films (no `surround.opus`). |
| `windows` | array of objects | | One per `strip.json` segment, same order. |
| `windows[].start`, `windows[].end` | number | seconds | Same as the strip segment. |
| `windows[].label` | string | | The strip's `label` when enrich ran. |
| `windows[].transcript_language` | string | | Language Whisper transcribed in: the `label`, or Whisper's top guess when the label is `uncertain`. |
| `windows[].transcript` | string | | Whisper large-v3 transcript in that language (greedy, no previous-text conditioning). May be empty or hallucinated (a filter is unfinished work in `STATUS.md`). |
| `windows[].translation` | string | | Whisper's English translation. **Present only** on windows labeled a language other than `en` (not on `en` or `uncertain`); 107 films have at least one. |
| `windows[].words` | integer | count | Whitespace-separated tokens in `transcript`. |
| `windows[].chars` | integer | count | Characters in `transcript` minus spaces (for speech rate in languages written without spaces: ja, zh). |
| `windows[].dialogue_db` | number, or `null` | dBFS | RMS level of the window in `dialogue.opus`; `null` if the clip is digital silence (no film has one). |
| `windows[].speaker` | integer | | Voice cluster number, numbered by first appearance from 0. Approximate: one window can hold two voices. |

## speakers.npy

A NumPy array, float32, shape `(number of windows, 192)`: one ECAPA speaker embedding per window, rows in `strip.json` segment order. Written by `scripts/enrich.py` so speakers can be re-clustered without rerunning the model.

## judged.json

A check layer, not the measurement: the windows the local models left `uncertain`, each sent blind (no film context) to three cloud audio models through OpenRouter. Written by `scripts/judge.py`; `--retry-errors` re-asks failed calls in place.

| Field | Type | Unit | Meaning |
|---|---|---|---|
| `judges` | array of strings | | Model IDs, in order: `~google/gemini-pro-latest`, `thinkingmachines/inkling`, `meta/muse-spark-open` (the tie-breaker). Same in every film. |
| `windows` | array of objects | | One per window sent to the judges (7,421 across the 351 films). |
| `windows[].start`, `windows[].end` | number | seconds | Same as the strip segment. |
| `windows[].label` | string | | The strip `label`: `uncertain`, or a label added with `--also` (4 `zh` windows in The Deer Hunter). |
| `windows[].judges` | object | | Model ID -> that model's answer. |
| `windows[].judges.<model>` | string or `null` | | The answer, lowercased: an ISO 639-1 code; `other:<name>` for a language with no code, in the model's own words (`other:lakota`, `other:sindarin`, also `other:unknown`, `other:audio_not_accessible`); `mixed` (two languages); `none` (no speech); `error:<HTTP status or Python exception name>` (`error:429`, `error:403`, `error:TimeoutError`, `error:JSONDecodeError`) when the call failed after retries; `null` when not asked. |
| `windows[].judges.meta/muse-spark-open` | string or `null` | | The tie-breaker. Since 2026-11-24 it is asked only where the first two judges don't agree, so it is `null` in the rest **by design** (133 films have such nulls). Films judged earlier have an answer in every window. |
| `windows[].judged` | string or `null` | | The verdict: the answer at least two judges gave, errors ignored; `null` when no two agree (unresolved). Can be `en`, `none`, `mixed`, a code or `other:<name>`. |

The judges are also asked for a confidence; it is not stored. Cost is not stored.

## judged.json.key-limit-2026-11-29

2 films: Dune: Part Two (`tt15239678`, 79 windows) and Sinners (`tt31193180`, 23 windows, every call `error:403`). Their first judge runs, cut short when the judges' key hit its limit, before 403 was treated as out of credit. Same fields as `judged.json`. Superseded by each film's `judged.json`; kept as a record. Don't read them for results.

## probe.json

ffprobe's `-show_format -show_streams -show_chapters` output for the original video file, plus two fields capture adds. Written by the capture step (not published). The proof of which audio track was measured.

| Field | Type | Unit | Meaning |
|---|---|---|---|
| `format` | object | | ffprobe's container info (`format_name`, `duration` in seconds as a string, `size` in bytes as a string, `bit_rate`, `nb_streams`, `tags`...). `format.tags` can carry release metadata: check before publishing. |
| `streams` | array of objects | | ffprobe's entry for every stream (video, audio, subtitle, attachment, data), with ffprobe's own fields (`index`, `codec_type`, `codec_name`, `channels`, `tags.language`, `tags.title`, `disposition.forced`, ...). See the ffprobe docs. |
| `chapters` | array of objects | | Chapters: `id`, `start`/`end` (in `time_base` units), `start_time`/`end_time` (seconds, as strings), `tags.title`. Empty in 161 films with no chapters; **absent** in the 6 pilot films. |
| `babel_strip_audio_stream` | integer | | `index` (in `streams`) of the audio track measured. |
| `babel_strip_dialogue_filter` | string | | The ffmpeg audio filter that made `dialogue.opus`: `pan=mono\|c0=FC` (center channel of 5.1/7.1) or `pan=mono\|c0=0.5*c0+0.5*c1` (stereo, or a 5.1 track whose center is silent, as in Gravity); `anull` for mono. **Present only** on the 35 films captured since 2026-11-27. |

## cuts.json

Scene cuts from ffmpeg's scene detection on the 320 px frames. Written by the capture step (not published). An array of `[seconds, score]`: `seconds` (number, 2 decimals) is the cut's time in the video, `score` (number, 0-1, 3 decimals) is ffmpeg's scene score, always above the 0.3 threshold. Absent for the 6 pilot films.


## Audio files

- `dialogue.opus`: the measured track's dialogue, 16 kHz mono Opus at 24 kbps, made with `babel_strip_dialogue_filter` (the center channel of 5.1/7.1, else a mono downmix). Everything in `strip.json`, `enrich.json` and `judged.json` was measured on this file, so its timeline is theirs. Written by the capture step (not published).
- `surround.opus`: the same track whole, every channel, Opus at 32 kbps a channel (at least 96 kbps; 192 for 5.1). Layout mono, stereo, 5.1 or 7.1; any other channel count is saved as stereo. Source of `mix_db_per_minute`. Absent for the 6 pilot films. Written by the capture step (not published).

## subtitles/

The video file's subtitle tracks, copied before the video was deleted. Written by the capture step (not published). 143 films have none. 165 films have at least one `.srt`, 66 at least one `.mks`.

- **File name**: `<stream index>-<language tag>[-forced][-sdh].<ext>`, e.g. `2-eng.srt`, `5-eng-forced.srt`, `7-eng-sdh.mks`. The stream index matches `probe.json` `streams[].index`. The language tag is the file's own ISO 639-2 tag (`eng`, `chi`, `fre`), or `und` when untagged. `-forced` and `-sdh` come from the track's forced and hearing-impaired flags.
- **`.srt` (text tracks)**: every text subtitle track. SubRip tracks are copied byte for byte (since 2026-11-23), so their character encoding is whatever the source used, not always UTF-8. ASS/SSA, mov_text and WebVTT tracks are converted to SRT by ffmpeg (styling dropped).
- **`.mks` (image tracks)**: Blu-ray PGS and DVD bitmap subtitles, copied into a Matroska subtitle file for OCR later. Kept only when tagged English or untagged, or flagged forced; other languages' image tracks are not saved. Not yet OCR'd. The 6 pilot films have no image tracks saved.

## frames/

One JPEG, 320 px wide, every 10 seconds of the video. Written by the capture step (not published). Named `0001.jpg`, `0002.jpg`, ... (4 digits, numbered from 1): frame `n` is at about `(n - 1) * 10` s, so a film has about `duration / 10` frames. **The 6 pilot films differ**: one frame per minute, named with 3 digits (`001.jpg`), frame `n` at about `(n - 1) * 60` s.

## analysis/shares.csv

One row per film: the non-English share from the local models alone, and with the judges' verdicts and hand labels folded in. Written by `scripts/fold_judges.py`, which reads every `films/tt*/strip.json` and `judged.json`, `analysis/hand-labels-*.json` and `lists/best-picture-nominees.csv`. Sorted by `non_english`, highest first.

How the folding works: a window the local models labeled `uncertain` takes the judges' verdict. A verdict of `none` drops the window from the speech total. If the verdict is `mixed` or there is none, a hand label is used when there is one (`en` -> English, `other` -> non-English named `other:by-ear`, `none` -> dropped; `mixed` and `unsure` leave it uncertain); otherwise it stays `uncertain` and widens the range. Windows the local models labeled are never overridden. Judges' `other:<name>` verdicts count as non-English.

The copy in the repo covers all 351 films, built at tag `dataset-v1` (2026-11-29).

| Column | Type | Unit | Meaning |
|---|---|---|---|
| `imdb_id` | string | | IMDb ID. |
| `year` | integer | | `release_year` from `lists/best-picture-nominees.csv`. |
| `title` | string | | Title from the nominee list. |
| `won` | string | | `yes` if the film won Best Picture, else `no`. |
| `speech_minutes` | number | minutes, 1 decimal | All speech after folding, uncertain included, windows judged `none` left out. |
| `local_non_english` | number | share | `strip.json` `non_english.labeled_non_english`: local models only. |
| `local_low` | number | share | `strip.json` `non_english.low`. |
| `local_high` | number | share | `strip.json` `non_english.high`. |
| `non_english` | number | share | **The headline figure**: non-English seconds / labeled seconds, after folding (uncertain left out). |
| `low` | number | share | After folding: non-English / all speech (remaining uncertain counted as English). |
| `high` | number | share | After folding: (non-English + remaining uncertain) / all speech. |
| `uncertain_minutes` | number | minutes, 1 decimal | Speech still uncertain after folding. |
| `languages` | string | minutes, 1 decimal | Non-English languages after folding, most first, `code minutes` separated by `; ` (`sv 14.2; de 0.1`). Can include `other:<name>` from the judges and `other:by-ear` from hand labels. Empty for an all-English film. |

## analysis/hand-labels-*.json

Joe's labels by ear on blind clips, downloaded from the hand-labeling page that `scripts/make_labeling.py` builds from `scripts/labeling.html`. Each file is an array of objects. The date and name in the file name say which round (`-server`: server-measured films; `-wolves`: Dances with Wolves; `-suspect`: windows still uncertain after the judges plus the least-sure English windows; `-review`: a second listen to disagreements, which wins over the first in `fold_judges.py`).

| Field | Type | Unit | Meaning |
|---|---|---|---|
| `id` | string | | `<film>-<start>`. |
| `film` | string | | Film folder name: an IMDb ID, or `redux-tt0078788`. |
| `start`, `end` | number | seconds | The window, matching a `strip.json` segment's `start`/`end`. |
| `clip` | string | | Path of the audio clip, relative to the labeling page's folder (`media/labeling/`). |
| `heard` | string | | What the labeler heard: `en` (English), `other` (not English), `mixed` (both in one clip), `none` (no speech), `unsure` (can't tell). |
| `note` | string | | Only in `-review` files: the earlier hand label and the pipeline's label, shown to the labeler. |

By ear the labeler can tell only English from not English; `other` never names the language (`DECISIONS.md`, 2026-11-16).

## lists/best-picture-nominees.csv

The sample: every Best Picture nominee for films released 1970-2025 (351 films, 56 winners). Written by `scripts/fetch_best_picture.py` from Wikipedia's nominee tables, with IMDb IDs from Wikidata.

| Column | Type | Meaning |
|---|---|---|
| `release_year` | integer | The film year of the ceremony table it sits in (Wikipedia's "YYYY in film" row), not the ceremony year. |
| `title` | string | Title as displayed on Wikipedia. |
| `imdb_id` | string | IMDb ID. |
| `won` | string | `yes` (winner, bold italic on Wikipedia) or `no`. |
| `wikipedia_title` | string | The English Wikipedia page the row links to. |

## lists/bleichenbacher.csv

The 28 films in Lukas Bleichenbacher's *Multilingualism in the Movies* (2008), Table 3 (pp. 41-42), compiled by hand. No IMDb IDs yet.

| Column | Type | Meaning |
|---|---|---|
| `title`, `year` | string, integer | The film. |
| `genre` | string | Bleichenbacher's genre. |
| `major_other_languages` | string | His major languages other than English, `; `-separated. |
| `further_languages` | string | His further languages; may be empty. |
| `main_strategy` | string | `Replacement` (other languages shown as English) or `Presence` (actually spoken). |
| `source` | string | Page citation. |

## lists/fifty-percent-rule.csv

7 films that awards bodies sorted by how much English they had, compiled by hand. No IMDb IDs yet.

| Column | Type | Meaning |
|---|---|---|
| `title`, `release_year` | string, integer | The film. |
| `award_body` | string | Which awards body. |
| `what_happened` | string | What the rule did to the film. |
| `also_best_picture_nominee` | string | `yes` or `no`. |
| `source` | string | URL of the source. |

## data/film-details.csv

What's known about each film before measuring it, one row per nominee. Written by `scripts/fetch_film_details.py` from OMDB (IMDb's fields), TMDB and Wikidata. An empty cell means the source had no value (OMDB's `N/A`, or TMDB's 0 for budget and revenue).

| Column | Type | Unit | Source | Meaning |
|---|---|---|---|---|
| `imdb_id` | string | | | IMDb ID. |
| `title` | string | | OMDB | IMDb's title. |
| `year` | string | | OMDB | IMDb's year. |
| `runtime_min` | integer | minutes | OMDB | IMDb's runtime (used by the runtime check). |
| `imdb_languages` | string | | OMDB | IMDb's language list, comma-separated names in IMDb's order (hypothesis H4). |
| `tmdb_original_language` | string | ISO 639-1 | TMDB | Original language; picks the audio track (the pipeline overrides it for The Zone of Interest and Emilia Perez). |
| `tmdb_spoken_languages` | string | ISO 639-1 | TMDB | Spoken languages, `, `-separated. |
| `countries`, `genres`, `director`, `rated` | string | | OMDB | As IMDb lists them. |
| `imdb_rating` | string | 0-10 | OMDB | IMDb user rating. |
| `metascore` | string | 0-100 | OMDB | Metacritic score. |
| `box_office_us` | integer | US dollars | OMDB | US box office. |
| `budget` | integer | US dollars | TMDB | Budget. |
| `revenue_worldwide` | integer | US dollars | TMDB | Worldwide revenue. |
| `narrative_locations` | string | | Wikidata | Where the story is set (P840), English labels, `; `-separated, sorted. |
| `narrative_countries` | string | | Wikidata | The countries of those places (P17), sorted, `; `-separated; empty for a fictional place or no setting (35 films). Added 2026-11-29 for the exploration. |
| `awards` | string | | OMDB | IMDb's awards summary text. |

## data/caption-tags.csv

Layer 1, the captioner's view: one row per caption tag naming a spoken language ("[Speaking Russian]", "(replies in Japanese)") in a film's OPUS OpenSubtitles file. Written by `scripts/caption_tags.py`. No subtitle text is kept. For each film it reads the file with the most tags.

| Column | Type | Unit | Meaning |
|---|---|---|---|
| `imdb_id` | string | | IMDb ID. |
| `seconds` | number | seconds, 1 decimal | Time of the last subtitle timestamp before the tag; empty if none came before it. Times are the subtitle file's, not this dataset's audio. |
| `language` | string | | The language named, title case (`Russian`), or `unspecified` for "foreign language" / "native language". |
| `kind` | string | | `singing` if the tag mentions singing, else `speech`. |

## data/layer1-films.csv

One row per nominee that has OPUS OpenSubtitles files (253). Written by `scripts/caption_tags.py`.

| Column | Type | Meaning |
|---|---|---|
| `imdb_id`, `title`, `release_year` | | From the nominee list. |
| `subtitle_files` | integer | Number of OPUS subtitle files for the film. |
| `files_with_tags` | integer | How many of them have at least one language tag. |
| `chosen_file` | string | The file with the most tags, which `caption-tags.csv` comes from; empty if no file has a tag. |
| `speech_tags` | integer | Tags of kind `speech` in the chosen file. |
| `tagged_languages` | string | `Language count` per language in those speech tags, most first, `; `-separated. |
| `imdb_languages` | string | IMDb's language list from the subtitle files' metadata (`<original>`), the most common value across them. |
