/** On the public website, history and flashcards live in this browser instead of on the server.
    `local` answers the same questions that app/store.py answers on someone's own computer. */

const KEY = "japanese-explained";
const MAX_HISTORY = 300;
const MAX_GAP = 365;
const GAPS = { good: [1, 2.5], easy: [4, 4] }; // first gap in days, multiplier after that
const TONES = ["rough", "casual", "polite", "formal"];

function day(plus = 0) {
  const d = new Date();
  d.setDate(d.getDate() + plus);
  return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, "0"), String(d.getDate()).padStart(2, "0")].join("-");
}

function nextGap(interval, answer) {
  if (answer === "again") return 0;
  const [first, factor] = GAPS[answer];
  return interval ? Math.min(MAX_GAP, Math.floor(interval * factor + 0.5)) : first;
}

function read() {
  try {
    return tidy(JSON.parse(localStorage.getItem(KEY)));
  } catch {
    return tidy(null); // nothing saved yet, or storage is off
  }
}

function write(data) {
  data.history.splice(0, data.history.length - MAX_HISTORY);
  for (;;) {
    try {
      return localStorage.setItem(KEY, JSON.stringify(data));
    } catch {
      // Out of room: let go of the oldest sentences, never of a card.
      if (!data.history.length) throw new Error("This browser won't let the site save anything. Check its privacy settings.");
      data.history.splice(0, Math.ceil(data.history.length / 5));
    }
  }
}

// ---- Only well-formed entries get in, because a copy can be loaded from any file ----

const isText = (...values) => values.every((v) => typeof v === "string" && v.length < 5000);
const isList = (list, ...keys) => Array.isArray(list) && list.length < 500 && list.every((x) => x && isText(...keys.map((k) => x[k])));
const isAnswer = (r) => Boolean(r) && isText(r.japanese, r.natural, r.tone_note, r.warning, r.correction) && TONES.includes(r.tone)
  && isList(r.alternatives, "tone", "japanese", "note") && r.alternatives.every((a) => TONES.includes(a.tone))
  && isList(r.grammar, "form", "note") && isList(r.say_to, "who", "ok", "note")
  && Array.isArray(r.unsure) && isText(...r.unsure) && (r.words === undefined || isList(r.words, "reading", "meaning", "romaji"));
const isEntry = (e) => Boolean(e) && isText(e.text, e.model, e.created) && e.text !== "" && isAnswer(e.result);
const isDay = (d) => /^\d{4}-\d\d-\d\d$/.test(d);
const isCard = (c) => Boolean(c) && ["word", "kanji"].includes(c.kind) && isText(c.front, c.reading, c.meaning, c.sentence, c.answered)
  && c.front !== "" && isDay(c.due) && Number.isInteger(c.interval) && c.interval >= 0 && c.interval <= MAX_GAP;

function tidy(data) {
  const history = Array.isArray(data?.history) ? data.history.filter(isEntry) : [];
  const cards = Array.isArray(data?.cards) ? data.cards.filter(isCard) : [];
  [...history, ...cards].forEach((x, i) => { x.id = i + 1; });
  return { history, cards };
}

const sameCard = (a) => (b) => a.kind === b.kind && a.front === b.front && a.reading === b.reading;
const byDue = (a, b) => (a.due < b.due ? -1 : a.due > b.due ? 1 : a.answered < b.answered ? -1 : a.answered > b.answered ? 1 : a.id - b.id);

export function local(method, path, body) {
  const data = read();
  const [, kind, given] = path.match(/^\/api\/(\w+)(?:\/(\d+))?/);
  const id = Number(given);
  const change = (list, keep) => { data[list] = data[list].filter(keep); write(data); return {}; };
  if (kind === "due") return data.cards.filter((c) => c.due <= day()).sort(byDue);
  if (kind === "history") {
    if (method === "DELETE") return change("history", (e) => e.id !== id);
    if (given) return data.history.find((e) => e.id === id);
    return data.history.map(({ id, model, created, result: { japanese, natural, tone } }) => ({ id, model, created, japanese, natural, tone })).reverse();
  }
  if (method === "DELETE") return change("cards", (c) => c.id !== id);
  if (method === "GET") return data.cards.toReversed();
  if (given) {
    const card = data.cards.find((c) => c.id === id);
    if (!card) return {};
    card.interval = nextGap(card.interval, body.answer);
    card.due = day(card.interval);
    card.answered = new Date().toISOString();
  } else if (!data.cards.some(sameCard(body))) {
    data.cards.push({ ...body, due: day(), interval: 0, answered: "" });
  }
  write(data);
  return {};
}

export const findAnswer = (text) => read().history.find((e) => e.text === text);

/** Keep one answer for each sentence: the newest. */
export function saveAnswer({ text, model, result }) {
  const data = read();
  data.history = data.history.filter((e) => e.text !== text);
  data.history.push({ text, model, result, created: new Date().toISOString() });
  write(data);
}

export const makeCopy = () => new Blob([JSON.stringify(read(), null, 1)], { type: "application/json" });

/** Add what a copy holds to what is here. A card in both keeps the later review. */
export function loadCopy(json) {
  let copy;
  try { copy = JSON.parse(json); } catch { /* said below */ }
  if (!Array.isArray(copy?.history) || !Array.isArray(copy?.cards)) throw new Error("That file isn't a copy made by this site.");
  copy = tidy(copy);
  const data = read();
  const before = data.cards.length + data.history.length;
  for (const card of copy.cards) {
    const here = data.cards.find(sameCard(card));
    if (!here) data.cards.push(card);
    else if (card.answered > here.answered) Object.assign(here, { due: card.due, interval: card.interval, answered: card.answered });
  }
  data.history = [...copy.history.filter((e) => !data.history.some((x) => x.text === e.text)), ...data.history]
    .sort((a, b) => (a.created < b.created ? -1 : a.created > b.created ? 1 : 0));
  const added = data.cards.length + data.history.length - before;
  write(data);
  return added;
}
