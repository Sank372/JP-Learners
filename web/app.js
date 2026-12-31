const $ = (id) => document.getElementById(id);
const PUBLIC = "public" in document.documentElement.dataset; // the website, not someone's own copy
const { findAnswer, loadCopy, local, makeCopy, saveAnswer } = PUBLIC ? await import("/local.js") : {};
const SVG = "http://www.w3.org/2000/svg";
const calm = matchMedia("(prefers-reduced-motion: reduce)");

/** Build an element. Children that are strings become text, never markup. */
function h(tag, props = {}, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key === "tone") el.dataset.tone = value;
    else if (key in el) el[key] = value;
    else el.setAttribute(key, value);
  }
  el.append(...children.flat().filter((c) => c != null && c !== ""));
  return el;
}

/** Read a reply that arrives as one JSON object per line. */
async function* lines(response) {
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let rest = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    const parts = (rest + value).split("\n");
    rest = parts.pop();
    for (const part of parts) if (part) yield JSON.parse(part);
  }
}

const NOT_RUNNING = PUBLIC ? "The site didn't answer. Check your internet connection, then try again."
  : "The translator isn't running. Start it again, then reload this page.";
const WAKING = "The site was asleep. Waking it up can take a minute…";

/** A free server sleeps when nobody visits, so explain a long wait for the first reply. */
async function patiently(reply) {
  if (!PUBLIC) return reply;
  const timer = setTimeout(() => say(WAKING), 4000);
  try {
    return await reply;
  } finally {
    clearTimeout(timer);
    if ($("status").textContent === WAKING) say(running ? "Translating…" : "");
  }
}

function remember(key, value) {
  try { localStorage.setItem(key, value); } catch { /* storage is off: not remembered */ }
}
function recall(key) {
  try { return localStorage.getItem(key); } catch { return null; }
}

async function api(method, path, body) {
  if (PUBLIC && /^\/api\/(history|cards|due)/.test(path)) return local(method, path, body);
  let response, data;
  try {
    response = await patiently(fetch(path, { method, body: body && JSON.stringify(body) }));
    data = await response.json();
  } catch {
    throw new Error(NOT_RUNNING);
  }
  if (!response.ok) throw new Error(data.error);
  return data;
}

/** Run a button's action, showing any failure on the button itself. */
function button(label, action, props = {}) {
  const el = h("button", { type: "button", ...props }, label);
  el.addEventListener("click", async () => {
    el.disabled = true;
    try {
      const done = await action(el);
      if (done) el.textContent = done;
      else el.disabled = false;
    } catch (e) {
      el.disabled = false;
      el.textContent = label;
      say(e.message, true);
    }
  });
  return el;
}

function say(text, problem = false) {
  if (problem && location.hash !== "#translate") show("translate");
  $("status").textContent = text;
  $("status").classList.toggle("problem", problem);
}

// ---- Japanese text: every kanji can be hovered or tapped ----

const isKanji = /\p{Script=Han}/u;

/** Text that may hold Japanese, with each kanji ready for its card. */
function japanese(text, tag = "span", className = "", lang = "ja", focusable = true) {
  const parts = [];
  for (const char of text ?? "") {
    if (isKanji.test(char)) parts.push(h("span", { className: "k", ...(focusable ? { tabIndex: 0, role: "button", "aria-label": `${char}, kanji details` } : {}) }, char));
    else if (typeof parts.at(-1) === "string") parts[parts.length - 1] += char;
    else parts.push(char);
  }
  return h(tag, { lang, className }, parts);
}

/** English text with Japanese words in it. */
const mixed = (text, tag = "span", className = "") => japanese(text, tag, className, "en");

// ---- The card that opens beside a word or a kanji ----

const card = $("card");
const known = new Map();
let current = null, pinned = false, timer = 0, animations = [];

function later(ms, action) {
  clearTimeout(timer);
  timer = setTimeout(action, ms);
}

function closeCard() {
  clearTimeout(timer);
  animations.forEach((a) => a.cancel());
  animations = [];
  current?.anchor.classList.remove("open");
  current = null;
  pinned = false;
  card.hidden = true;
}

/** `make` returns what to put in the card; `anchor` is what it opens beside. */
async function openCard(anchor, make, pin) {
  clearTimeout(timer);
  if (current?.anchor === anchor && current.make === make) {
    pinned ||= pin;
    return;
  }
  closeCard();
  const mine = current = { anchor, make };
  pinned = pin;
  anchor.classList.add("open");
  const content = await make();
  if (current !== mine) return; // moved on while loading
  card.replaceChildren(...content);
  card.hidden = false;
  placeCard(anchor);
  const picture = card.querySelector("svg");
  if (picture) animate(picture);
}

function placeCard(anchor) {
  const at = anchor.getBoundingClientRect();
  const width = document.documentElement.clientWidth, { offsetWidth: w, offsetHeight: tall } = card;
  let left = Math.max(12, Math.min(at.left, width - w - 12));
  let top = (anchor.closest(".word") ?? anchor).getBoundingClientRect().bottom + 4; // leave the word's meaning in view
  if (top + tall > innerHeight) { // no room below: beside keeps the sentence in view, above is the last resort
    if (at.right + 8 + w <= width - 12) [left, top] = [at.right + 8, Math.max(12, innerHeight - tall - 12)];
    else if (at.top > tall + 8) top = at.top - tall - 8;
  }
  card.style.left = `${left + scrollX}px`;
  card.style.top = `${top + scrollY}px`;
}

async function kanjiFacts(char) {
  if (!known.has(char)) {
    try {
      known.set(char, await api("GET", `/api/kanji/${encodeURIComponent(char)}`));
    } catch {
      return null;
    }
  }
  return known.get(char);
}

/** The dictionary writes うつ.る; show the part written in kana as うつ(る). */
const kun = (reading) => reading.replaceAll("-", "～").replace(/\.([^～]+)/, "($1)");
const row = (name, value) => (value ? [h("dt", {}, name), h("dd", {}, value)] : []);
const sentenceAt = (el) => el.closest("[data-sentence]")?.dataset.sentence ?? "";

const kanjiCards = new WeakMap();
function kanjiCard(target, back = null) {
  if (!back && kanjiCards.has(target)) return kanjiCards.get(target);
  const char = target.textContent, sentence = sentenceAt(target);
  const make = async () => {
    const kanji = await kanjiFacts(char);
    const goBack = back && button("Back to the word", () => openCard(back.anchor, back.make, true), { className: "quiet" });
    if (!kanji) return [h("p", {}, char === "々" ? "々 repeats the kanji before it." : `${char} isn't in the kanji dictionary.`), goBack ?? ""];
    const drawn = kanji.strokes.length;
    const picture = drawn ? drawing(kanji.strokes) : null;
    return [
      h("div", { className: "kanji" },
        picture ?? h("p", { className: "soft" }, "No stroke order for this rare kanji."),
        h("div", {},
          h("p", { className: "mean" }, kanji.meanings.slice(0, 5).join(", ") || "No English meaning listed"),
          h("dl", { className: "facts" },
            row("On", kanji.on.join("、")),
            row("Kun", kanji.kun.slice(0, 6).map(kun).join("、")),
            row("Strokes", `${kanji.stroke_count}` + (drawn && drawn !== kanji.stroke_count ? `, drawn here in its ${drawn}-stroke form` : "")),
            row("Taught", kanji.grade ? (kanji.grade <= 6 ? `Grade ${kanji.grade}` : kanji.grade === 8 ? "Secondary school" : "Used in names") : "")))),
      h("div", { className: "actions" },
        picture ? button("Draw again", () => animate(picture)) : null,
        button("Save kanji", () => saveCard("kanji", char, [...kanji.on.slice(0, 2), ...kanji.kun.slice(0, 2).map(kun)].join("、"), kanji.meanings.slice(0, 4).join(", "), sentence)),
        goBack),
    ];
  };
  if (!back) kanjiCards.set(target, make);
  return make;
}

function wordCard(word, column) {
  const sentence = sentenceAt(column);
  const changed = word.adds.length || word.suru || word.base !== word.text;
  const parts = [word.suru ? `${word.base.slice(0, -2)} + する (do)` : word.base, ...word.adds].join(" + ");
  const make = async () => {
    const kanji = await Promise.all([...new Set([...word.base].filter((c) => isKanji.test(c)))].map(async (c) => [c, await kanjiFacts(c)]));
    return [
      h("p", { className: "head" }, h("span", { className: "jp", lang: "ja" }, word.base),
        word.base_reading !== word.base ? h("span", { lang: "ja" }, word.base_reading) : null,
        h("span", { className: "soft" }, word.kind)),
      changed && parts !== word.base ? h("p", { className: "built", lang: "ja" }, parts) : "",
      word.here ? h("p", {}, h("strong", {}, "Here: "), word.here) : "",
      word.senses.length ? h("ol", { className: "senses" }, word.senses.map((s) => h("li", {}, s))) : h("p", { className: "soft" }, "Not in the dictionary."),
      kanji.length ? h("ul", { className: "inside" }, kanji.map(([c, facts]) => h("li", {}, japanese(c, "span", "jp"), h("span", { className: "soft" }, facts?.meanings.slice(0, 3).join(", ") ?? "")))) : "",
      h("div", { className: "actions" },
        word.kind === "particle" ? null : button("Save word", () => saveCard("word", word.base, word.base_reading, word.senses[0] ?? word.here ?? "", sentence))),
    ].filter((x) => x !== "");
  };
  return make;
}

function drawing(strokes) {
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", "0 0 109 109");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", `Stroke order, ${strokes.length} strokes`);
  const path = (d, className) => {
    const el = document.createElementNS(SVG, "path");
    el.setAttribute("d", d);
    el.setAttribute("class", className);
    svg.append(el);
  };
  path("M54.5,0V109M0,54.5H109", "guide");
  strokes.forEach((d) => path(d, "stroke ghost"));
  strokes.forEach((d) => path(d, "stroke pen"));
  return svg;
}

function animate(svg) {
  animations.forEach((a) => a.cancel());
  animations = [];
  if (calm.matches) return;
  let delay = 150;
  for (const pen of svg.querySelectorAll(".pen")) {
    const length = pen.getTotalLength();
    const duration = 180 + length * 5;
    pen.style.strokeDasharray = `${length} ${length + 10}`;
    // Hidden entirely until its turn: a round line cap would show as a dot.
    animations.push(pen.animate(
      [{ strokeDashoffset: length, opacity: 0 }, { strokeDashoffset: length, opacity: 1, offset: 0.01 }, { strokeDashoffset: 0, opacity: 1 }],
      { duration, delay, fill: "backwards", easing: "ease-in-out" }));
    delay += duration + 120;
  }
}

const kanjiAt = (event) => event.target.closest?.(".k");
const wordAt = (event) => event.target.closest?.(".word");
function openAt(target, pin) {
  if (target.matches(".word")) return openCard(target, target.card, pin);
  if (card.contains(target)) return openCard(current.anchor, kanjiCard(target, { anchor: current.anchor, make: current.make }), true);
  return openCard(target, kanjiCard(target), pin);
}
document.addEventListener("pointerover", (e) => {
  if (e.pointerType !== "mouse") return;
  if (card.contains(e.target)) return clearTimeout(timer);
  const target = kanjiAt(e);
  if (target) {
    if (!pinned) later(140, () => openAt(target, false));
  } else if (current && !pinned) later(300, closeCard);
  else clearTimeout(timer);
});
document.addEventListener("click", (e) => {
  const target = wordAt(e) ?? kanjiAt(e); // a word's card lists its kanji
  if (target) openAt(target, true);
  else if (!card.contains(e.target) && e.target.isConnected) closeCard();
});
document.addEventListener("focusin", (e) => {
  if (!card.contains(e.target) && !kanjiAt(e) && !wordAt(e)) closeCard();
});
document.addEventListener("keydown", async (e) => {
  if (e.key === "Escape" && current) {
    const { anchor } = current;
    closeCard();
    if (anchor.isConnected) anchor.focus({ preventScroll: true });
  } else if ((e.key === "Enter" || e.key === " ") && e.target.matches(".k, .word")) {
    e.preventDefault();
    await openAt(e.target, true);
    card.querySelector("button, .k")?.focus();
  }
});

// ---- The words of a sentence, from the dictionary on this computer ----

const splits = new Map();
async function splitWords(text) {
  if (!splits.has(text)) {
    if (splits.size > 200) splits.clear();
    splits.set(text, await api("POST", "/api/words", { text }));
  }
  return splits.get(text);
}

function wordStrip(words, sentence) {
  const strip = h("div", { className: words.length > 16 ? "words long" : "words", "data-sentence": sentence });
  strip.append(...words.map((word) => {
    const column = h("div", { className: word.kind === "particle" || word.kind === "ending" ? "word small" : "word", tabIndex: 0, role: "button" },
      h("span", { className: "reading" }),
      h("span", { className: "text", lang: "ja" }, word.before, japanese(word.text, "span", "", "ja", false), word.after),
      h("span", { className: "gloss" }));
    strip.append(column);
    column.card = wordCard(word, column);
    column.word = word;
    fillColumn(column);
    return column;
  }));
  return strip;
}

function fillColumn(column) {
  const { word } = column;
  const show = $("readings").value;
  const kana = isKanji.test(word.text) ? word.reading : "";
  const reading = column.querySelector(".reading");
  reading.textContent = show === "romaji" ? word.romaji : show === "kana" ? kana : "";
  reading.lang = show === "romaji" ? "en" : "ja";
  const gloss = word.here || word.gloss;
  column.querySelector(".gloss").textContent = gloss;
  column.setAttribute("aria-label", `${word.text}, ${word.reading}: ${gloss}`);
}

/** Put Gemini's meaning in this sentence over the dictionary's general one. */
function applyMeanings(strip, meanings, careful) {
  const columns = [...strip.querySelectorAll(".word")];
  if (!meanings?.length || "text" in meanings[0] || meanings.length > columns.length) return;
  columns.forEach((column, i) => {
    const { reading, meaning, romaji } = meanings[i] ?? {};
    if (!meaning || (column.word.kind === "particle" && !careful)) return; // Flash-Lite mixes particles up
    column.word.here = meaning;
    if (/^[ぁ-ゖー]+$/.test(reading ?? "") && isKanji.test(column.word.text) && reading !== column.word.reading) Object.assign(column.word, { reading, romaji });
    fillColumn(column);
  });
}

// ---- Translate ----

const TONES = ["rough", "casual", "polite", "formal"];
const title = (s) => s[0].toUpperCase() + s.slice(1);
const OK = { yes: "yes", careful: "careful", no: "no" };
const NAMES = { ...Object.fromEntries([...$("model").options].map((o) => [o.value, o.textContent])), "gemma-4": "Gemma 4" };

const QUICK = "gemini-3.5-flash-lite";
let shown = "";      // the text whose words are on the page
let running = null;  // the question being answered: {text, abort}
let tone = "";       // the tone the reader picked, or "" for the sentence's own

const isJapanese = (text) => /[\u3040-\u30ff\u3400-\u9fff]/.test(text);

function clearAnswer() {
  $("answer").hidden = true;
  $("answer").classList.remove("waiting");
  tone = "";
  say("");
}

async function showWords(text) {
  const words = (await splitWords(text)).map((w) => ({ ...w }));
  const strip = wordStrip(words, text);
  $("words").replaceChildren(strip);
  return strip;
}

/** Words appear while typing: this needs no AI. */
let typing = 0, pause = 0;
function typed() {
  const text = $("text").value.trim();
  if (text === shown) return;
  running?.abort.abort();
  running = null;
  shown = text;
  clearAnswer();
  $("start").hidden = Boolean(text);
  closeCard();
  if (!isJapanese(text)) return $("words").replaceChildren();
  const turn = ++typing;
  const look = () => splitWords(text).then(() => turn === typing && shown === text && showWords(text)).catch((e) => say(e.message, true));
  clearTimeout(pause);
  if (PUBLIC) pause = setTimeout(() => shown === text && look(), 150); // one shared server: wait for a gap in the typing
  else look();
}

async function ask() {
  const text = $("text").value.trim();
  if (!text) return $("text").focus();
  if (running?.text === text) return;
  typed();
  running?.abort.abort();
  running = null;
  const saved = PUBLIC && findAnswer(text);
  if (saved) return showSaved(saved);
  const mine = running = { text, abort: new AbortController() };
  const model = $("model").value;
  clearAnswer();
  $("answer").hidden = false;
  $("answer").classList.add("waiting");
  say("Translating…");
  const live = () => running === mine;
  try {
    let response;
    try {
      response = await patiently(fetch("/api/translate", { method: "POST", body: JSON.stringify({ text, model }), signal: mine.abort.signal }));
    } catch (e) {
      if (!live()) return;
      throw new Error(NOT_RUNNING);
    }
    if (!response.ok) throw new Error((await response.json().catch(() => ({}))).error ?? NOT_RUNNING);
    let last = {};
    for await (const event of lines(response)) {
      if (!live()) return;
      if (event.partial) await showAnswer(text, event.partial);
      else if (event.quick) {
        await showAnswer(text, event.quick.result, event.quick.model);
        say("Quick answer. A more careful one is on its way.");
      } else if (event.done) {
        await showAnswer(text, event.done.result, event.done.model);
        if (PUBLIC) {
          try { saveAnswer(event.done); } catch { /* the answer is still on the page */ }
        }
        const { left } = event.done;
        say(`Answered by ${NAMES[event.done.model] ?? event.done.model}.${left <= 5 ? ` You have ${left} more today.` : ""}`);
      } else if (event.kept) say(`This is the quick answer. ${event.kept}`);
      else if (event.error) throw new Error(event.error);
      last = event;
    }
    if (live() && !last.done && !last.kept) throw new Error("The answer stopped partway. Please try again.");
  } catch (e) {
    if (!live()) return;
    if ($("answer").classList.contains("waiting")) $("answer").hidden = true;
    say(e instanceof TypeError && PUBLIC ? "The connection broke off. Please try again." : e.message, true);
  } finally {
    if (live()) running = null;
    refreshTotals();
  }
}

/** Fill in whatever has arrived. Called many times while the answer is being written;
    `model` is given once it is complete. */
async function showAnswer(text, r, model = "") {
  const whole = Boolean(model);
  const mine = shown;
  let strip = $("words").firstElementChild;
  // For English, the Japanese comes first in the answer and is finished once `natural` begins.
  const sentence = isJapanese(text) ? text : r.natural ? r.japanese : "";
  if (sentence && strip?.dataset.sentence !== sentence) strip = await showWords(sentence);
  if (shown !== mine) return;
  if (strip && r.words) applyMeanings(strip, whole ? r.words : r.words.slice(0, -1), whole && model !== QUICK);
  if (r.natural) {
    $("answer").classList.remove("waiting");
    $("natural").textContent = r.natural;
  }
  const correction = $("correction");
  correction.hidden = !r.correction;
  if (r.correction) correction.replaceChildren(h("strong", {}, "More natural: "), mixed(r.correction));
  if (whole || r.alternatives) await showTones(r, whole);
  // Anything the answer was unsure about goes at the end, as notes without a form.
  const forms = whole ? [...r.grammar, ...(r.unsure ?? []).map((note) => ({ note }))] : r.grammar;
  fill("grammar", forms, whole, (list) => list.filter((g) => g.form).map((g) => g.form).join("、"),
    (list) => [
      h("dl", { className: "pairs" }, list.filter((g) => g.form).flatMap((g) => [japanese(g.form, "dt"), mixed(g.note, "dd")])),
      ...list.filter((g) => !g.form).map((g) => mixed(g.note, "p", "soft")),
    ]);
  fill("listeners", r.say_to, whole, (list) => list.map((s) => `${s.who}: ${OK[s.ok] ?? ""}`).join(", "),
    (list) => h("dl", { className: "pairs" }, list.flatMap((s) => [h("dt", {}, `${title(s.who)}: ${OK[s.ok] ?? ""}`), mixed(s.note, "dd")])));
}

function fill(id, list, whole, preview, body) {
  const box = $(id);
  const ready = (whole ? list : list?.slice(0, -1)) ?? [];
  const key = JSON.stringify(ready);
  if (box.dataset.key === key) return;
  box.dataset.key = key;
  box.hidden = !ready.length;
  if (!ready.length) return;
  box.querySelector(".preview").textContent = preview(ready);
  box.querySelector(".body").replaceChildren(...[body(ready)].flat());
}

/** The four tones as one scale. The sentence's own is marked; the others show how it would be said. */
async function showTones(r, whole) {
  $("tones").hidden = !TONES.includes(r.tone);
  if ($("tones").hidden) return;
  const others = Object.fromEntries((whole ? r.alternatives : r.alternatives.slice(0, -1)).map((a) => [a.tone, a]));
  delete others[r.tone];
  if (!others[tone]) tone = "";
  const picked = tone || r.tone;
  $("scale").replaceChildren(...TONES.map((name) => h("button", {
    type: "button", tone: name, disabled: name !== r.tone && !others[name], "aria-pressed": String(name === picked),
    title: name === r.tone || others[name] ? "" : PUBLIC && name === "formal" ? "The AI isn't good enough at formal versions, so none is shown"
      : "Nobody would really say it this way",
    onclick: () => { tone = name === r.tone ? "" : name; showTones(r, whole); $("scale").querySelector("[aria-pressed=true]").focus(); },
  }, title(name), name === r.tone ? h("small", {}, "this sentence") : null)));
  if (picked === r.tone) {
    $("tone").replaceChildren(mixed(r.tone_note, "p"), r.warning ? h("p", { className: "warning" }, h("strong", {}, "Watch out: "), mixed(r.warning)) : "");
    return;
  }
  const other = others[picked];
  const words = (await splitWords(other.japanese)).map((w) => ({ ...w }));
  if ((tone || r.tone) !== picked) return;
  $("tone").replaceChildren(wordStrip(words, other.japanese), mixed(other.note, "p"),
    button("Explain this sentence", () => {
      $("text").value = other.japanese;
      grow();
      scrollTo({ top: 0, behavior: calm.matches ? "auto" : "smooth" });
      ask();
    }, { className: "quiet" }));
}

async function saveCard(kind, front, reading, meaning, sentence) {
  await api("POST", "/api/cards", { kind, front, reading, meaning, sentence });
  refreshTotals();
  return "Saved";
}

function grow() {
  $("text").style.height = "auto";
  $("text").style.height = `${$("text").scrollHeight + 2}px`;
}

$("ask").addEventListener("submit", (e) => { e.preventDefault(); ask(); });
$("text").addEventListener("input", (e) => { grow(); if (!e.isComposing) typed(); });
$("text").addEventListener("compositionend", () => typed());
$("text").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); ask(); }
});
$("example").addEventListener("click", () => { $("text").value = $("example").textContent; grow(); ask(); });
for (const [id, first] of [["readings", "kana"], ["model", "gemini-helium"]]) {
  $(id).value = recall(id === "model" ? "careful-model" : id) || first;
  if (!$(id).value) $(id).value = first;
  $(id).addEventListener("change", () => remember(id === "model" ? "careful-model" : id, $(id).value));
}
$("readings").addEventListener("change", () => document.querySelectorAll(".word").forEach(fillColumn));

// ---- History ----

async function showHistory() {
  const entries = await api("GET", "/api/history");
  $("history").replaceChildren(...(entries.length ? entries.map((entry) =>
    h("li", {},
      h("button", { type: "button", className: "entry", onclick: () => openEntry(entry.id).catch((e) => say(e.message, true)) },
        h("span", { className: "jp", lang: "ja" }, entry.japanese), h("span", {}, entry.natural)),
      h("span", { className: "tone-name", tone: entry.tone }, title(entry.tone)),
      button("Delete", async () => { await api("DELETE", `/api/history/${entry.id}`); await showHistory(); }, { className: "quiet" })))
    : [h("li", { className: "soft" }, "Nothing yet. Every sentence you explain is kept here.")]));
}

async function openEntry(id) {
  await showSaved(await api("GET", `/api/history/${id}`));
}

async function showSaved(saved) {
  running?.abort.abort();
  running = null;
  $("text").value = saved.text;
  await show("translate");
  scrollTo(0, 0);
  grow();
  typed();
  shown = saved.text;
  clearAnswer();
  $("answer").hidden = false;
  await showAnswer(saved.text, saved.result, saved.model);
  say(`Saved answer, by ${NAMES[saved.model] ?? saved.model}.`);
}

// ---- Review ----

async function showReview() {
  const [due, all] = await Promise.all([api("GET", "/api/due"), api("GET", "/api/cards")]);
  $("review").replaceChildren(due.length ? flash(due[0], due.length)
    : h("p", { className: "soft" }, all.length ? "Nothing to review right now. Come back tomorrow." : "No cards yet. Tap any word in a sentence and press “Save word”."));
  $("all-cards").hidden = !all.length;
  $("cards").replaceChildren(...all.map((c) => h("li", { "data-sentence": c.sentence },
    h("div", { className: "entry" }, h("span", {}, japanese(c.front, "span", "jp"), " ", h("span", { className: "soft", lang: "ja" }, c.reading)), h("span", {}, c.meaning)),
    h("span", { className: "soft" }, `Next ${c.due}`),
    button("Delete", async () => { await api("DELETE", `/api/cards/${c.id}`); await showReview(); }, { className: "quiet" }))));
  refreshTotals();
}

function flash(c, left) {
  const answer = (label, value, props) => button(label, async () => { await api("POST", `/api/cards/${c.id}/answer`, { answer: value }); await showReview(); }, props);
  // Before the answer is shown the front is plain text, so hovering can't give it away.
  const box = h("div", { className: "flash", "data-sentence": c.sentence });
  const reveal = button("Show answer", () => {
    box.replaceChildren(japanese(c.front, "p", "front"),
      h("div", { className: "back" }, h("p", { lang: "ja" }, c.reading), h("p", {}, h("strong", {}, c.meaning)), c.sentence ? japanese(c.sentence, "p") : null),
      h("div", { className: "actions" }, answer("Again", "again"), answer("Good", "good", { className: "main" }), answer("Easy", "easy")));
    box.querySelector(".main").focus();
  }, { className: "main" });
  box.append(h("p", { className: "front", lang: "ja" }, c.front), h("p", { className: "sub" }, left === 1 ? "Last card" : `${left} cards to go`), h("div", { className: "actions" }, reveal));
  return box;
}

// ---- A copy of what this browser keeps, on the public website ----

$("copy").addEventListener("click", () => {
  const link = h("a", { href: URL.createObjectURL(makeCopy()), download: "japanese-explained.json" });
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 60000);
});
$("load").addEventListener("click", () => $("file").click());
$("file").addEventListener("change", async () => {
  const [file] = $("file").files;
  $("file").value = "";
  if (!file) return;
  try {
    const added = loadCopy(await file.text());
    view = "";
    await show("review");
    $("loaded").textContent = added ? `Added ${added} from the copy.` : "Everything in the copy was already here.";
  } catch (e) {
    $("loaded").textContent = e.message;
  }
});

// ---- Moving between views ----

async function refreshTotals() {
  try {
    const [today, due] = await Promise.all([PUBLIC ? null : api("GET", "/api/today"), api("GET", "/api/due")]);
    if (today) $("today").textContent = `Requests to Gemini today: ${today.requests}.`;
    $("due-count").textContent = due.length ? `(${due.length})` : "";
  } catch { /* the next action reports it */ }
}

const LOAD = { translate: refreshTotals, history: showHistory, review: showReview, ...(PUBLIC && { about: refreshTotals }) };
let view = "";
async function show(name) {
  if (view === name) return;
  view = name;
  closeCard();
  if (location.hash !== `#${name}`) location.hash = name;
  for (const each of Object.keys(LOAD)) {
    $(`view-${each}`).hidden = each !== name;
    const link = document.querySelector(`nav a[href="#${each}"]`);
    if (each === name) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  try { await LOAD[name](); } catch (e) { say(e.message, true); }
}
const fromHash = () => show(location.hash.slice(1) in LOAD ? location.hash.slice(1) : "translate");
addEventListener("hashchange", fromHash);
refreshTotals();
fromHash();
