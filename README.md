# Babel Strip data

Which language is spoken, every few seconds, in all 351 Best Picture nominees released from 1970 to 2025, measured from the films' audio. This repo holds the per-film measurements, the analysis code and the numbers behind the post [Is Hollywood going multilingual? I listened to every line of dialogue in every Best Picture nominee since 1970](https://www.joekarlsson.com/blog/best-picture-languages/).

The short version of the findings: the typical nominee is still more than 99% English in every decade. What changed is the list: before 2016 about one nominee in 30 was mostly in another language, since then about one in eight.

## How it was measured

1. **Speech.** A voice detector (Silero VAD) finds the speech in each film's dialogue channel (the center channel of the 5.1 mix), cut into windows of 1 to 10 seconds.
2. **Language.** Two models run on every window: Whisper large-v3's language identification and Qwen2.5-Omni-7B, asked which language it hears. When they agree (and Whisper is at least 50% sure), that's the label. Otherwise a second pass lets Whisper pick from the languages both models agreed on elsewhere in the film. Anything still unsettled is `uncertain` and is left out of the film's share.
3. **Judges.** The 7,421 uncertain windows went, blind, to three cloud audio models. A language at least two of them agree on replaces `uncertain`.
4. **Hand checks.** Clips sampled at random from every decade were labeled by ear (English or not), without seeing the pipeline's label: the pipeline agreed on 275 of 288.
5. **Corrections.** Two misnamed languages are renamed after the judges (`analysis/language-corrections.json`): Somali the models called Arabic in *Captain Phillips*, and Norwegian they called Swedish in *Sentimental Value*. A correction only swaps one non-English language for another.

A film's non-English share is its seconds of non-English speech over all its seconds with a language label.

## What's here

| Path | What it holds |
|---|---|
| `films/<imdb_id>/strip.json` | The measurement: every speech window with both models' answers and the final label, plus seconds per language per minute |
| `films/<imdb_id>/judged.json` | The three judges' answers for the uncertain windows |
| `films/<imdb_id>/enrich.json` | Per window: word counts, loudness and a voice cluster (transcripts removed) |
| `analysis/shares.csv` | One row per film: its non-English share with judges and hand labels folded in, its range, and minutes per language |
| `analysis/hand-labels-*.json` | The by-ear labels (film, window start, what was heard) |
| `analysis/confirm/` | The tests of the predictions, and `results.json` |
| `analysis/explore/` | The exploratory findings, found on half the films and checked on the other half |
| `analysis/rq6/` | Script vs screen: screenplays' marked foreign dialogue against the measured share |
| `analysis/DATA.md` | Every file and field |
| `data/film-details.csv`, `lists/best-picture-nominees.csv` | The sample and its metadata (IMDb, TMDB, Wikidata) |
| `hypotheses.md` | The predictions, written before any film was measured, with a dated changelog. The commit history that dates them is in the project's private working repo; this public repo starts from a single snapshot. |
| `paper/` | The ledger tracing every number in the post to a file (`claims.md`), the headline numbers and the verified citations |
| `scripts/` | The measuring code (`babel_strip.py`, `enrich.py`, `judge.py`) and the folding of judges and hand labels (`fold_judges.py`) |

Not included: the films, their audio, frames and subtitle tracks, the transcripts, and the original files' names and probe data. Three results need those to recompute: the subtitle comparison in `confirm.py` (`H3`), the speech-coverage check in `explore.py` (`speech_coverage`, `low_coverage`), and the forced-subtitle count in `paper/headline.py`. Rerunning those scripts here sets those values to null or zero; the published values are in the committed `analysis/confirm/results.json`, `analysis/explore/findings.json` and `paper/headline.json`, and `git checkout analysis/confirm/results.json analysis/explore/findings.json paper/headline.json` restores them. Some rows of `paper/claims.md` cite the project's private working notes.

## Rerunning the analysis

```
python3 -m venv .venv && .venv/bin/pip install numpy pycountry transformers   # transformers only for Whisper's language table
.venv/bin/python scripts/fold_judges.py          # rebuilds analysis/shares.csv from films/
.venv/bin/python analysis/confirm/confirm.py     # the prediction tests
.venv/bin/python analysis/explore/explore.py     # the exploratory findings
.venv/bin/python -m unittest discover -s tests   # tests
# Rerunning the measurement itself needs the films, a GPU, ffmpeg and requirements-measure.txt
```

`analysis/rq6/rq6.py` also needs node and the [Bechdel Script Test](https://github.com/JoeKarlsson/bechdel-test) repo next to this one. Rerunning the measurement itself (`scripts/babel_strip.py`) needs the films and a GPU.

## License and citation

MIT. If you use the data, please cite it (`CITATION.cff`).
