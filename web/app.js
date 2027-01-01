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
  if (PUBLIC && path.startsWith("/api/history")) return local(method, path);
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
  document.body.style.paddingBottom = "";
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
  (card.querySelector(".actions") ?? card).append(button("Close", closeCard, { className: "quiet close" }));
  card.scrollTop = 0;
  card.hidden = false;
  placeCard(anchor);
  const picture = card.querySelector("svg");
  if (picture) animate(picture);
}

const phone = matchMedia("(max-width: 600px)"); // as in style.css
phone.addEventListener("change", closeCard); // the phone was turned

function placeCard(anchor) {
  const at = anchor.getBoundingClientRect();
  card.style.left = card.style.top = "";
  if (phone.matches) { // a sheet at the bottom: bring the word above it
    document.body.style.paddingBottom = `${card.offsetHeight}px`;
    const hidden = (anchor.closest(".word") ?? anchor).getBoundingClientRect().bottom + 12 - (innerHeight - card.offsetHeight);
    if (hidden > 0) scrollBy({ top: hidden, behavior: calm.matches ? "auto" : "smooth" });
    return;
  }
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

const kanjiCards = new WeakMap();
function kanjiCard(target, back = null) {
  if (!back && kanjiCards.has(target)) return kanjiCards.get(target);
  const char = target.textContent;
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
        goBack),
    ];
  };
  if (!back) kanjiCards.set(target, make);
  return make;
}

function wordCard(word) {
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
    const reply = api("POST", "/api/words", { text });
    splits.set(text, reply);
    reply.catch(() => splits.delete(text)); // ask again next time
  }
  return splits.get(text);
}

function wordStrip(words, sentence) {
  const strip = h("div", { className: words.length > 16 ? "words long" : "words", "data-sentence": sentence });
  strip.append(...words.map((word) => {
    const column = h("div", { className: word.kind === "particle" || word.kind === "ending" ? "word small" : "word", tabIndex: 0, role: "button" },
      h("span", { className: "text", lang: "ja" }),
      h("span", { className: "gloss" }));
    strip.append(column);
    column.card = wordCard(word);
    column.word = word;
    column.plain = { ...word };
    fillColumn(column);
    return column;
  }));
  return strip;
}

const KANA = /^[ぁ-ゖァ-ヺー]+$/;
const plain = (kana) => kana.replace(/[ァ-ヶ]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0x60));

/** The word in pieces, each with what to write above it: 脱ぎます is 脱 (ぬ) and ぎます.
    Null if the word can't be read that way. */
function furigana(text, reading) {
  const parts = text.match(/[ぁ-ゖァ-ヺー]+|[^ぁ-ゖァ-ヺー]+/g) ?? [];
  const found = new RegExp(`^${parts.map((p) => (KANA.test(p) ? plain(p) : "(.+?)")).join("")}$`).exec(reading);
  let n = 1;
  return found && parts.map((p) => [p, KANA.test(p) ? "" : found[n++]]);
}

function fillColumn(column) {
  const { word } = column;
  const show = $("readings").value;
  const key = show + word.reading + word.romaji;
  if (column.drawn !== key) { // not each time: a kanji in it may have its card open
    column.drawn = key;
    const parts = show === "romaji" ? [[word.text, word.romaji]]
      : show === "kana" && isKanji.test(word.text) ? furigana(word.text, word.reading) ?? [[word.text, word.reading]] : [[word.text, ""]];
    column.querySelector(".text").replaceChildren(word.before, ...parts.map(([text, above]) =>
      h("ruby", {}, japanese(text, "span", "", "ja", false), show === "off" ? null : h("rt", { lang: show === "romaji" ? "en" : "ja" }, above || "\u00a0"))), word.after);
  }
  const gloss = word.here || word.gloss;
  column.querySelector(".gloss").textContent = gloss;
  column.setAttribute("aria-label", `${word.text}, ${word.reading}: ${gloss}`);
}

/** Could the word be read this way? 食べた must be something + べた. */
const fits = (reading, text) => /^[ぁ-ゖー]+$/.test(reading ?? "") && isKanji.test(text) && furigana(text, reading);

/** Put the AI's meaning and reading in this sentence over the dictionary's general ones. Gemini's
    reading wins if it fits the word's kana. Gemma makes readings up, so on the public website a
    reading must also be one the dictionary lists. */
function applyMeanings(strip, meanings, careful, whole) {
  const columns = [...strip.querySelectorAll(".word")];
  // A finished answer with another number of words can't be matched up: show the dictionary's own.
  const usable = meanings.length && !("text" in meanings[0]) && (whole ? meanings.length === columns.length : meanings.length <= columns.length);
  columns.forEach((column, i) => {
    const { reading, meaning, romaji } = (usable && meanings[i]) || {};
    Object.assign(column.word, { here: "" }, column.plain);
    if (meaning && (column.word.kind !== "particle" || careful)) { // Flash-Lite mixes particles up
      column.word.here = meaning;
      const other = column.word.others?.find((o) => o.reading === reading);
      if (other) Object.assign(column.word, other);
      else if (!PUBLIC && careful && reading !== column.word.reading && fits(reading, column.word.text)) {
        if (column.word.base_reading === column.word.reading) column.word.base_reading = reading;
        Object.assign(column.word, { reading, romaji });
      }
    }
    fillColumn(column);
  });
}

// ---- Translate ----

const TONES = ["rough", "casual", "polite", "formal"];
const title = (s) => s[0].toUpperCase() + s.slice(1);
const OK = { yes: "Yes", careful: "Careful", no: "No" };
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
  const there = $("words").firstElementChild;
  if (there?.dataset.sentence === text) return there; // it may already hold the AI's meanings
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

const nameOf = (answer) => NAMES[answer.model] ?? answer.model;

/** Both answers are here: keep the one being read, and let the reader switch to the other. */
function offer(text, now, other) {
  say(`Answered by ${nameOf(now)}.`);
  $("status").append(" ", button(`Show ${nameOf(other)}’s answer`, async () => {
    await showAnswer(text, other.result, other.model);
    offer(text, other, now);
    $("status").querySelector("button").focus();
  }, { className: "quiet" }));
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
    let last = {}, quick = null;
    for await (const event of lines(response)) {
      if (!live()) return;
      if (event.partial) await showAnswer(text, event.partial);
      else if (event.quick) {
        quick = event.quick;
        await showAnswer(text, quick.result, quick.model);
        say("Quick answer. A more careful one is on its way.");
      } else if (event.done && quick) offer(text, quick, event.done);
      else if (event.done) {
        await showAnswer(text, event.done.result, event.done.model);
        if (PUBLIC) {
          try { saveAnswer(event.done); } catch { /* the answer is still on the page */ }
        }
        const { left } = event.done;
        say(`Answered by ${nameOf(event.done)}.${PUBLIC ? ` ${left} free ${left === 1 ? "answer" : "answers"} left today.` : ""}`);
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
  if (strip && r.words) applyMeanings(strip, whole ? r.words : r.words.slice(0, -1), whole && model !== QUICK, whole);
  if (r.natural) {
    $("answer").classList.remove("waiting");
    $("natural").textContent = r.natural;
  }
  const correction = $("correction");
  correction.hidden = !r.correction;
  if (r.correction) correction.replaceChildren(h("strong", {}, "More natural: "), mixed(r.correction));
  if (whole || r.alternatives) await showTones(r, whole);
  const listeners = (whole ? r.say_to : r.say_to?.slice(0, -1)) ?? [];
  $("listeners").hidden = !listeners.length;
  $("listeners").querySelector("ul").replaceChildren(...listeners.map((s) => h("li", {},
    h("strong", {}, title(s.who)), h("span", { className: `ok ${s.ok}` }, OK[s.ok] ?? ""), mixed(s.note, "p", "soft"))));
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
  }, title(name), name === r.tone ? h("small", {}, "this one") : null)));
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

function grow() {
  $("text").style.height = "auto";
  $("text").style.height = `${$("text").scrollHeight + 2}px`;
}

let boxWidth = 0; // turning the phone changes how many lines the text takes
new ResizeObserver(() => {
  if ($("text").clientWidth !== boxWidth) grow();
  boxWidth = $("text").clientWidth;
}).observe($("text"));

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
  say(`Saved answer, by ${nameOf(saved)}.`);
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
    await show("history");
    $("loaded").textContent = added ? `Added ${added} from the copy.` : "Everything in the copy was already here.";
  } catch (e) {
    $("loaded").textContent = e.message;
  }
});

// ---- Moving between views ----

async function refreshTotals() {
  if (PUBLIC) return;
  try {
    $("today").textContent = `Requests to Gemini today: ${(await api("GET", "/api/today")).requests}.`;
  } catch { /* the next action reports it */ }
}

const LOAD = { translate: refreshTotals, history: showHistory, ...(PUBLIC && { about: refreshTotals }) };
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
