"""Per-film sanity flags on a finished strip.json, checked against the film's IMDb language list.

Flags only, never changes: each is a reason for a person to look.
  listed_not_heard     a language IMDb lists, with 0 s detected
  unlisted_language    a language IMDb doesn't list, with more than 60 s
  uncertain            more than 10% of speech uncertain
  unlikely_language    more than 30 s of a language that is almost always a mishearing
                       (Whisper hears French as Breton, Norwegian as Nynorsk, ...)
  english_only_mismatch  IMDb lists English only, but more than 10% of speech is another language
  runtime              measured length more than 5% off IMDb's runtime (another cut, or a broken file;
                       a 4% PAL speed-up stays inside the margin)
"""

UNLIKELY = {"br", "cy", "nn"}  # Breton, Welsh, Nynorsk
NOT_LANGUAGES = {"uncertain", "none", "mixed"}
# IMDb's names where Whisper's differ: Crouching Tiger was flagged for "unlisted" zh because IMDb says Mandarin.
# Serbo-Croatian stays unmapped: Whisper splits it three ways (sr, hr, bs).
IMDB_NAMES = {"mandarin": "zh", "central khmer": "km", "filipino": "tl", "pashtu": "ps"}


def language_codes(imdb_languages):
    """'English, German, Sicilian' -> {'en', 'de'}; names Whisper doesn't know are skipped."""
    from transformers.models.whisper.tokenization_whisper import LANGUAGES
    by_name = {name: code for code, name in LANGUAGES.items()} | IMDB_NAMES
    return {by_name[n.strip().lower()] for n in imdb_languages.split(",") if n.strip().lower() in by_name}


def flags(totals, listed, duration=None, imdb_minutes=None):
    """totals: seconds per label (strip.json "totals"); listed: language codes IMDb lists;
    duration: measured seconds (strip.json "duration"); imdb_minutes: IMDb's runtime."""
    speech = sum(totals.values()) or 1
    heard = {lang: sec for lang, sec in totals.items() if lang not in NOT_LANGUAGES}
    found = []
    for lang in sorted(listed - {lang for lang, sec in heard.items() if sec > 0}):
        found.append(f"listed_not_heard: {lang}")
    for lang, sec in sorted(heard.items()):
        if lang not in listed and sec > 60:
            found.append(f"unlisted_language: {lang} {sec:.0f} s")
        if lang in UNLIKELY and sec > 30:
            found.append(f"unlikely_language: {lang} {sec:.0f} s")
    if totals.get("uncertain", 0) / speech > 0.10:
        found.append(f"uncertain: {totals['uncertain'] / speech:.0%} of speech")
    non_english = sum(sec for lang, sec in heard.items() if lang != "en") / speech
    if listed == {"en"} and non_english > 0.10:
        found.append(f"english_only_mismatch: {non_english:.0%} non-English, IMDb lists English only")
    if duration and imdb_minutes and abs(duration / 60 - imdb_minutes) > 0.05 * imdb_minutes:
        found.append(f"runtime: {duration / 60:.0f} min measured, IMDb says {imdb_minutes}")
    return found
