"""RQ6, page vs screen: do films carry more foreign language than their scripts planned? (hypotheses.md, 2026-11-17)

Each nominee with a script on Bechdel Script Test's shelf (matched by IMDb ID through that repo's hand-checked
scripts/manifest.json) is parsed for foreign-language markers. Its dialogue lines are aligned to subtitle timings
with Bechdel Script Test's page-vs-screen method, run unchanged by align_lines.js. Planned non-English share =
screen time of subtitle lines aligned to marked script lines / screen time of all aligned subtitle lines. The 26
pilot films are left out. Films the method can't align get a line-count share, reported separately.

Usage: .venv/bin/python analysis/rq6/rq6.py   (needs node and ../bechdel-test; writes analysis/rq6/rq6.json)
"""

import csv
import json
import os
import random
from difflib import SequenceMatcher
import re
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BECHDEL = ROOT.parent / "bechdel-test"
MIN_MINUTES = 1.0  # "any non-English speech": at least a minute measured; also the bar for a language "on screen"
MIN_MATCHED = 0.98  # share of the script's dialogue lines that must keep their place once markers are added
BOOTSTRAP, SEED = 10000, 20261117

# Language names a script uses -> the codes the measurement uses (Whisper's, or the judges' other:<name>)
LANGUAGES = {
    "german": "de", "french": "fr", "spanish": "es", "italian": "it", "sicilian": "it", "russian": "ru",
    "japanese": "ja", "chinese": "zh", "mandarin": "zh", "cantonese": "yue", "korean": "ko", "vietnamese": "vi",
    "arabic": "ar", "iraqi": "ar", "hebrew": "he", "yiddish": "yi", "latin": "la", "greek": "el", "polish": "pl",
    "hindi": "hi", "urdu": "ur", "punjabi": "pa", "tamil": "ta", "bengali": "bn", "farsi": "fa", "persian": "fa",
    "dari": "fa", "pashto": "ps", "kurdish": "ku", "swahili": "sw", "somali": "so", "xhosa": "xh", "zulu": "zu",
    "afrikaans": "af", "portuguese": "pt", "dutch": "nl", "swedish": "sv", "norwegian": "no", "danish": "da",
    "finnish": "fi", "hungarian": "hu", "czech": "cs", "slovak": "sk", "serbian": "sr", "croatian": "hr",
    "ukrainian": "uk", "romanian": "ro", "turkish": "tr", "armenian": "hy", "thai": "th", "tagalog": "tl",
    "khmer": "km", "cambodian": "km", "indonesian": "id", "malay": "ms", "maori": "mi", "hawaiian": "haw",
    "irish": "ga", "gaelic": "gd", "welsh": "cy", "aramaic": "other:aramaic", "lakota": "other:lakota",
    "sioux": "other:lakota", "osage": "other:osage", "mixtec": "other:mixtec", "navajo": "other:navajo",
    "elvish": "other:sindarin", "sindarin": "other:sindarin", "na'vi": "other:navi", "na’vi": "other:navi",
    "chakobsa": "other:chakobsa", "english": "en",
}
LANG = "|".join(sorted(map(re.escape, LANGUAGES), key=len, reverse=True))
LEADS = r"(?:in|speaking|speaks|into|subtitled|continuing in|repeats in)"
ADJ = r"(?:(?:broken|bad|halting|perfect|fluent|rapid|accented|poor|passable|subtitled)\s+)?"
# "(in German, to Hans)", "(in Norwegian to her father)"; not "(in German Nazi style uniforms)" or "(in German accent)"
PAREN_LANG = re.compile(rf"\b{LEADS}\s+{ADJ}({LANG})\b(?=\s*(?:$|[^\w\s]|(?:to|and|with|subtitled|subtitles|then|again|now|throughout|for|as|while|when|during|here)\b))", re.I)
# a parenthetical that is just the language: "(GERMAN)", "(Somali, subtitled)", "(Elvish: with subtitles)", "(GERMAN V.O.)";
# not a character description like "(Irish, 40's)"
ONLY_LANG = re.compile(rf"^\s*(?:dialogue in\s+)?({LANG})\W*(?:(?:w(?:ith|/)\s*)?subtitle[sd]?|v\.?\s?o\.?|o\.?\s?s\.?|cont['’]?d)?\W*$", re.I)
SIGN = re.compile(r"\b(?:asl|sign language|signing|signs|signed|hand signal)\b", re.I)
PARENS = re.compile(r"[(（]([^()（）]{0,200})[)）]")
# a note about the whole script ("All scenes in which Germans speak will be shot in German") names no lines: reported, not applied
GLOBAL_NOTE = re.compile(r"\ball\s+(?:scenes|dialogue)\b", re.I)
SENTINEL = re.compile(r"zzmk(\d+)zz")
# action text: "answers in German." / "speaking Italian" / "in Farsi, subtitled"; "in Italian silk" doesn't count
ACTION_LANG = re.compile(rf"\b(?:in\s+{ADJ}({LANG})(?=\s*(?:[.,;:!—-]|$|subtitl|with subtitles))|(?:speaks|speaking)\s+(?:in\s+)?({LANG})\b)", re.I)
SCENE_SCOPE = re.compile(r"subtitl|following|conversation|dialogue|throughout", re.I)


def classify(paren):
    """A parenthetical's marker: a language code, 'en', 'sign', 'und' (subtitled, language unnamed) or None."""
    if re.search(r"no\s+subtitle", paren, re.I) or GLOBAL_NOTE.search(paren):
        return None
    if SIGN.search(paren):
        return "sign"
    m = PAREN_LANG.search(paren) or ONLY_LANG.match(paren)
    if m:
        return LANGUAGES[m.group(1).lower()]
    return "und" if re.search(r"subtitl", paren, re.I) else None


def action_marker(text):
    """(code, 'scene' or 'next') for an action block naming a language spoken, else None."""
    m = ACTION_LANG.search(text)
    if not m:
        return None
    code = LANGUAGES[(m.group(1) or m.group(2)).lower()]
    return code, "scene" if SCENE_SCOPE.search(text) else "next"


def annotate(text):
    """The script with a sentinel zzmk<n>zz after each marker, and the markers [(code, parenthetical)].

    A marker on its own line or on a character cue ("HANS (IN GERMAN)") puts its sentinel at the start of the next
    line, so the cue still reads as a cue and the sentinel lands in the speech; with no next line (a blank follows)
    there is no speech to mark, and adding a sentinel would make one, so it is left out. Anywhere else the sentinel
    follows the closing parenthesis.
    """
    markers, inserts = [], []
    for m in PARENS.finditer(text):
        code = classify(m.group(1))
        if code is None:
            continue
        line_start = text.rfind("\n", 0, m.start()) + 1
        line_end = text.find("\n", m.end())
        line_end = len(text) if line_end == -1 else line_end
        before = text[line_start:m.start()].strip()
        after = re.sub(r"\([^()]*\)", "", text[m.end():line_end]).strip()  # "MOTHER (TAMIL) (CONT'D)" is still a cue
        cue = "\n" not in m.group(0) and before and before == before.upper() and re.search(r"[A-Z]{2}", before)
        n = len(markers)
        if not after and (cue or not before):
            nxt = re.compile(r"\n[ \t]*(?=\S)").match(text, line_end)
            if not nxt:
                continue
            inserts.append((nxt.end(), f"zzmk{n}zz "))
        else:
            inserts.append((m.end(), f" zzmk{n}zz"))
        markers.append((code, re.sub(r"\s+", " ", m.group(0))))
    for pos, s in sorted(inserts, reverse=True):
        text = text[:pos] + s + text[pos:]
    return text, markers


def plan_lines(blocks, markers):
    """Each dialogue line's planned language, three ways, as {dialogue index: code}:
    marked: the writer's markers, a parenthetical on the line or its cue, or in the action just before it
    ("(Note: they speak in Tamil throughout the following dialogue)"); the pre-registered test uses this.
    prose: also action prose naming the language ("She answers in German."), for the next line, or the rest of the
    scene when it says subtitled/following/conversation/dialogue/throughout.
    generous: prose, plus a speaker's later unmarked lines in the same scene after their foreign line.
    Codes: a language, 'en' or 'sign'; 'und' counts as non-English with no name."""
    def lines(use_prose):
        planned, pending = {}, None  # pending: (scene, code, scope) from an action block
        for b in blocks:
            codes = [markers[int(n)][0] for n in SENTINEL.findall(b["text"])]
            if b["kind"] == "action":
                text = SENTINEL.sub(" ", b["text"])
                found = action_marker(text) if use_prose else None
                code = next((c for c in codes if c not in ("en", "sign")), None) or (found[0] if found else None)
                if code:
                    pending = (b["scene"], code, "scene" if SCENE_SCOPE.search(text) else "next")
                continue
            if pending and pending[0] != b["scene"]:
                pending = None
            own = next((c for c in codes if c != "en"), None) or ("en" if "en" in codes else None)
            if own or pending:
                planned[b["dialogue"]] = own or pending[1]
            if pending and pending[2] == "next":
                pending = None
        return planned

    marked, prose = lines(False), lines(True)
    generous, carry = dict(prose), {}
    for b in blocks:
        if b["kind"] != "dialogue":
            continue
        key, i = (b["scene"], b["speaker"]), b["dialogue"]
        if i in prose:
            carry[key] = prose[i]
        elif carry.get(key) not in (None, "en", "sign"):
            generous[i] = carry[key]
    return marked, prose, generous


def map_dialogue(blocks, original):
    """Give each annotated dialogue block the index of the same line in Bechdel Script Test's own parse, which the
    alignment's seconds refer to. A sentinel can rarely make or merge a line (a marker before a speech written all in
    parentheses or all in capitals); such blocks are dropped. Returns (blocks, share of original lines matched)."""
    clean = lambda b: (b["speaker"], " ".join(SENTINEL.sub(" ", b["text"]).split()))
    annotated = [b for b in blocks if b["kind"] == "dialogue"]
    to_original = {}
    for a, o, size in SequenceMatcher(None, [clean(b) for b in annotated], [clean(b) for b in original], autojunk=False).get_matching_blocks():
        to_original.update({a + k: o + k for k in range(size)})
    out, k = [], 0
    for b in blocks:
        if b["kind"] == "dialogue":
            if k in to_original:
                out.append({**b, "dialogue": to_original[k]})
            k += 1
        else:
            out.append(b)
    return out, len(to_original) / len(original) if original else 0.0


def planned_share(lines, n_lines, seconds=None):
    """Non-English share of the dialogue, by aligned screen time (seconds per line) or by line count; sign excluded."""
    weight = (lambda i: seconds[i]) if seconds else (lambda i: 1)
    total = sum(weight(i) for i in range(n_lines) if lines.get(i) != "sign")
    foreign = sum(weight(i) for i, c in lines.items() if c not in ("en", "sign"))
    return foreign / total if total else None


def pilot_films():
    """The 26 pilot measurements: strips made before 2026-11-17 on Joe's Mac, which lack pipeline.qwen_weights.
    That is 25 films plus Apocalypse Now, whose pilot run was the Redux; the Redux strip isn't published, so its
    ID is listed here."""
    pilots = {"tt0078788"}
    for strip in (ROOT / "films").glob("*/strip.json"):
        if "qwen_weights" not in json.loads(strip.read_text())["pipeline"]:
            pilots.add(strip.parent.name.split("-")[-1])
    return pilots


def script_files(nominees):
    """{imdb: script file} from the manifest; when a film has two scripts, the one its film record analyzed."""
    manifest = json.loads((BECHDEL / "scripts/manifest.json").read_text())
    analyzed = {}
    for p in (BECHDEL / "data/films").glob("*.json"):
        film = json.loads(p.read_text())
        if film.get("script", {}).get("file"):
            analyzed[film["idIMDB"]] = film["script"]["file"]
    by_film = {}
    for file, imdb in sorted(manifest.items()):
        if imdb in nominees:
            by_film.setdefault(imdb, []).append(file)
    on_disk = lambda f: (BECHDEL / "scripts" / f).exists() or (BECHDEL / "scripts/local" / f).exists()
    chosen, notes = {}, {}
    for imdb, files in by_film.items():
        files = [f for f in files if on_disk(f)] or files
        chosen[imdb] = analyzed.get(imdb) if analyzed.get(imdb) in files else files[0]
        if len(by_film[imdb]) > 1:
            notes[imdb] = f"{len(by_film[imdb])} scripts on the shelf ({', '.join(by_film[imdb])}); used {chosen[imdb]}"
    return chosen, notes


def script_text(file):
    for d in ("scripts", "scripts/local"):
        if (BECHDEL / d / file).exists():
            return (BECHDEL / d / file).read_text(encoding="utf-8", errors="replace")
    return None


def measured(row):
    labeled = float(row["speech_minutes"]) - float(row["uncertain_minutes"])
    langs = {}
    for part in filter(None, row["languages"].split("; ")):
        code, minutes = part.rsplit(" ", 1)
        langs[code] = float(minutes)
    share = float(row["non_english"]) if row["non_english"] else 0.0
    return {"share": share, "low": float(row["low"] or 0), "high": float(row["high"] or 0),
            "non_english_minutes": round(share * labeled, 1), "languages": langs}


def bootstrap(hits):
    rng = random.Random(SEED)
    props = sorted(sum(rng.choices(hits, k=len(hits))) / len(hits) for _ in range(BOOTSTRAP))
    return [props[int(0.025 * BOOTSTRAP)], props[int(0.975 * BOOTSTRAP) - 1]]


def main():
    nominees = {r["imdb_id"]: r for r in csv.DictReader(open(ROOT / "lists/best-picture-nominees.csv"))}
    original_en = {r["imdb_id"]: r["tmdb_original_language"] == "en" for r in csv.DictReader(open(ROOT / "data/film-details.csv"))}
    shares = {r["imdb_id"]: r for r in csv.DictReader(open(ROOT / "analysis/shares.csv"))}
    pilots = pilot_films()
    record_ids = {}
    for p in (BECHDEL / "data/films").glob("*.json"):
        record_ids[json.loads(p.read_text())["idIMDB"]] = p.stem
    chosen, notes = script_files(nominees)
    jobs, markers_by = [], {}
    for imdb, file in sorted(chosen.items()):
        text = script_text(file)
        if imdb in pilots or text is None:
            continue
        annotated, markers_by[imdb] = annotate(text)
        jobs.append(json.dumps({"imdb": imdb, "scriptFile": file, "annotated": annotated}))
    out = subprocess.run(["node", str(HERE / "align_lines.js")], input="\n".join(jobs), capture_output=True, text=True,
                         env={**os.environ, "BECHDEL_DIR": str(BECHDEL)}, check=True)
    films = []
    for line in out.stdout.splitlines():
        r = json.loads(line)
        imdb, nom = r["imdb"], nominees[r["imdb"]]
        film = {"imdb_id": imdb, "title": nom["title"], "year": int(nom["release_year"]), "script": chosen[imdb]}
        if imdb in notes:
            film["note"] = notes[imdb]
        if "error" in r:
            films.append({**film, "status": f"error: {r['error']}"})
            continue
        markers = markers_by[imdb]
        blocks, matched = map_dialogue(r["blocks"], r["original"])
        n_lines = len(r["original"])
        assert r["seconds"] is None or len(r["seconds"]) == n_lines, f"{imdb}: screen times don't match the script's lines"
        marked, prose, generous = plan_lines(blocks, markers)
        aligned = r["seconds"] is not None and matched >= MIN_MATCHED
        m = measured(shares[imdb])
        planned_langs = Counter(c for c in marked.values() if c not in ("en", "sign"))
        on_screen = {c for c, mins in m["languages"].items() if c not in ("en", "uncertain") and mins >= MIN_MINUTES}
        named = {c for c in planned_langs if c != "und"}
        film.update({
            "status": "aligned" if aligned else "line count: " + (r.get("excluded") or f"only {matched:.0%} of lines matched after marking"),
            "lines_matched_after_marking": round(matched, 4),
            "dialogue_lines": n_lines, "marked_lines": sum(planned_langs.values()),
            # marked lines no subtitle was aligned to: they add nothing to the share by screen time
            "marked_lines_unmatched": sum(1 for i, c in marked.items() if c not in ("en", "sign") and r["seconds"][i] == 0)
            if aligned else None,
            "sign_lines": sum(c == "sign" for c in marked.values()),
            "planned_share": planned_share(marked, n_lines, r["seconds"] if aligned else None),
            "planned_share_prose": planned_share(prose, n_lines, r["seconds"] if aligned else None),
            "planned_share_generous": planned_share(generous, n_lines, r["seconds"] if aligned else None),
            "planned_share_lines": planned_share(marked, n_lines),
            "planned_languages": dict(planned_langs),
            "measured_share": m["share"], "measured_low": m["low"], "measured_high": m["high"],
            "measured_non_english_minutes": m["non_english_minutes"],
            "measured_languages": {c: v for c, v in m["languages"].items() if v >= MIN_MINUTES},
            "on_screen_not_in_script": sorted(on_screen - named - {"other:by-ear", "other:unknown", "other:unidentified"}),
            "in_script_not_on_screen": sorted(named - on_screen),
            # notes about the whole script, which name no lines and so aren't applied
            "script_notes": list(dict.fromkeys(re.sub(r"\s+", " ", p.group(0))[:200] for p in PARENS.finditer(script_text(chosen[imdb]))
                                               if GLOBAL_NOTE.search(p.group(1)) and PAREN_LANG.search(p.group(1)))),
        })
        if r.get("record"):
            saved = BECHDEL / "data/screen" / f"{record_ids.get(imdb)}.json"
            same = json.loads(saved.read_text()).get("words") == r["record"]["words"] if saved.exists() else None
            film["alignment"] = {**r["record"], "same_as_published_record": same}
        films.append(film)

    def test(rows, key):
        rows = [f for f in rows if f.get(key) is not None]
        hits = [int(f["measured_share"] > f[key]) for f in rows]
        return {"n": len(rows), "measured_exceeds_planned": sum(hits),
                "proportion": round(sum(hits) / len(hits), 3) if hits else None,
                "ci95": [round(x, 3) for x in bootstrap(hits)] if hits else None}

    tested = [f for f in films if "measured_share" in f and f["measured_non_english_minutes"] >= MIN_MINUTES]
    aligned = [f for f in tested if f["status"] == "aligned"]
    fallback = [f for f in tested if f["status"] != "aligned"]
    for f in films:
        if "planned_share" in f:
            f["measured_exceeds_planned"] = f["planned_share"] is not None and f["measured_share"] > f["planned_share"]
    result = {
        "question": "RQ6: in most films with any non-English speech, the measured non-English share exceeds the script's planned share",
        "method": {"min_non_english_minutes": MIN_MINUTES, "bootstrap": BOOTSTRAP, "seed": SEED,
                   "pilot_films_excluded": sorted(pilots), "measured_share": "analysis/shares.csv non_english (judges and hand labels folded in)",
                   "alignment": "Bechdel Script Test page-vs-screen method v1.0, run unchanged (align_lines.js)"},
        "nominees_with_script": len(chosen), "pilots_with_script": sorted(set(chosen) & pilots),
        "test": test(aligned, "planned_share"),
        "sensitivity": {
            "with_action_prose": test(aligned, "planned_share_prose"),
            "with_prose_and_speaker_carry": test(aligned, "planned_share_generous"),
            "measured_low_bound": test([{**f, "measured_share": f["measured_low"]} for f in aligned], "planned_share"),
            "line_count_on_aligned_films": test(aligned, "planned_share_lines"),
            # a film made in another language has its script translated whole, with nothing to mark
            "original_language_english_only": test([f for f in aligned if original_en.get(f["imdb_id"])], "planned_share"),
        },
        "fallback_line_count": test(fallback, "planned_share"),
        "alignment_reproduced": Counter(str(f.get("alignment", {}).get("same_as_published_record")) for f in films),
        "unmatched_nominees_note": "seabiscuit.txt is on the shelf but is an interview, not a script (manifest: null)",
        "films": sorted(films, key=lambda f: (f["year"], f["title"])),
    }
    (HERE / "rq6.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    t = result["test"]
    print(f"aligned films with 1+ min non-English: n={t['n']}, measured > planned in {t['measured_exceeds_planned']} "
          f"({t['proportion']}, 95% CI {t['ci95']}); line-count fallback: {result['fallback_line_count']}")


if __name__ == "__main__":
    main()
