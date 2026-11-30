#!/usr/bin/env node
/**
 * RQ6 helper: Bechdel Script Test's page-vs-screen alignment, run unchanged, with each script dialogue line's
 * aligned screen time. Called by rq6.py; reads Bechdel Script Test's code, scripts, cached TMDB responses and
 * downloaded subtitles from the sibling repo (read-only), never the network.
 *
 * stdin: JSON lines {imdb, scriptFile, annotated}, where `annotated` is the script with rq6.py's marker
 * sentinels (zzmk<n>zz) added. stdout: one JSON line per film:
 *   blocks: the annotated script's parse, [{kind, scene, text, dialogue}] (dialogue = index among dialogue blocks)
 *   seconds: per dialogue line, the screen time of the subtitle lines the method assigns to it (null: no alignment)
 *   original: the dialogue lines of the unmarked script as Bechdel Script Test parses it, which `seconds` follows
 */
const fs = require('fs');
const path = require('path');
const readline = require('readline');
const zlib = require('zlib');

const BECHDEL = path.resolve(process.env.BECHDEL_DIR ?? path.join(__dirname, '../../../bechdel-test'));
const { analyzeScriptText, charactersFromCast } = require(path.join(BECHDEL, 'src/analyzeFilm'));
const { parseScreenplay } = require(path.join(BECHDEL, 'src/screenplay'));
const { compareFilm } = require(path.join(BECHDEL, 'src/pageVsScreen'));
const { scoreBechdel } = require(path.join(BECHDEL, 'src/bechdel/score'));
const { parseOpusXml } = require(path.join(BECHDEL, 'src/opus'));
const { scriptPathFor } = require(path.join(BECHDEL, 'src/manifest'));
// The key only goes into the URL; cached responses are keyed without it. A cache miss fails loudly (HTTP 401).
process.env.THEMOVIEDB ??= 'cached-only';
const { fetchCast, fetchTmdbDetails } = require(path.join(BECHDEL, 'src/fetchMetadata'));

const GENDER_OVERRIDES = JSON.parse(fs.readFileSync(path.join(BECHDEL, 'data/gender-overrides.json'), 'utf8'));
const SUBTITLES_DIR = path.join(BECHDEL, 'subtitles/local');

const loadVersions = imdbId => {
	const dir = path.join(SUBTITLES_DIR, imdbId);
	if (!fs.existsSync(dir)) return [];
	return fs.readdirSync(dir).filter(f => f.endsWith('.xml.gz')).sort().map(f => ({
		id: f.replace(/\.xml\.gz$/, ''),
		...parseOpusXml(zlib.gunzipSync(fs.readFileSync(path.join(dir, f))).toString('utf8')),
	}));
};

const blocksOf = screenplay => {
	let dialogue = 0;
	return screenplay.scenes.flatMap((scene, sceneIndex) => scene.blocks.map(block => ({
		kind: block.kind, scene: sceneIndex, text: block.text, ...(block.kind === 'dialogue' ? { speaker: block.speaker, dialogue: dialogue++ } : {}),
	})));
};

const alignOne = async ({ imdb, scriptFile, annotated }) => {
	const scriptPath = scriptPathFor(scriptFile);
	if (!scriptPath) return { imdb, error: 'script not on this machine' };
	const scriptText = fs.readFileSync(scriptPath, 'utf8');
	const blocks = blocksOf(parseScreenplay(annotated));
	const original = blocksOf(parseScreenplay(scriptText)).filter(b => b.kind === 'dialogue').map(({ speaker, text }) => ({ speaker, text }));
	const out = { imdb, blocks, original, seconds: null };
	let analyzed;
	try {
		const characters = charactersFromCast(await fetchCast(imdb));
		const { screenplay, resolved } = analyzeScriptText(scriptText, characters, GENDER_OVERRIDES[scriptFile]);
		analyzed = { screenplay, resolved, characters };
	} catch (error) {
		return { ...out, excluded: `script not analyzed: ${error.message}` };
	}
	const versions = loadVersions(imdb);
	if (versions.length === 0) return { ...out, excluded: 'no subtitles downloaded' };
	const { runtime } = await fetchTmdbDetails(imdb);
	const pageScore = scoreBechdel(analyzed.screenplay, analyzed.resolved, analyzed.characters).bechdelScore;
	const { record, detail } = compareFilm({ scriptText, ...analyzed, pageScore, versions, runtimeSeconds: runtime ? runtime * 60 : null });
	if (record.excluded) return { ...out, excluded: record.excluded, record: { words: record.words ?? null, subtitles: record.subtitles } };
	const seconds = detail.dialogue.map(() => 0);
	let notInScript = 0;
	detail.screenLines.forEach((line, j) => {
		const span = line.start !== null && line.end !== null ? Math.max(0, line.end - line.start) : 0;
		if (detail.lineOwner[j] === null) notInScript += span;
		else seconds[detail.lineOwner[j]] += span;
	});
	return {
		...out, seconds, notInScriptSeconds: notInScript,
		record: { words: record.words, lines: record.lines, subtitles: { primary: record.subtitles.primary, used: record.subtitles.used, sdh: record.subtitles.sdh }, draft: record.script.draft, anchoredShare: record.quality.anchoredShare },
	};
};

const main = async () => {
	const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
	for await (const line of rl) {
		if (!line.trim()) continue;
		const job = JSON.parse(line);
		let result;
		try {
			result = await alignOne(job);
		} catch (error) {
			result = { imdb: job.imdb, error: error.message };
		}
		process.stdout.write(`${JSON.stringify(result)}\n`);
	}
};

main().catch(error => {
	console.error(error);
	process.exit(1);
});
