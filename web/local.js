/** On the public website, history lives in this browser instead of on the server.
    `local` answers the same questions that app/store.py answers on someone's own computer. */

const KEY = "japanese-explained";
const MAX_HISTORY = 300;
const TONES = ["rough", "casual", "polite", "formal"];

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
      // Out of room: let go of the oldest sentences.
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
  && isList(r.say_to, "who", "ok", "note") && (r.words === undefined || isList(r.words, "reading", "meaning", "romaji"));
const isEntry = (e) => Boolean(e) && isText(e.text, e.model, e.created) && e.text !== "" && isAnswer(e.result);

function tidy(data) {
  const history = Array.isArray(data?.history) ? data.history.filter(isEntry) : [];
  history.forEach((x, i) => { x.id = i + 1; });
  return { ...(data?.cards && { cards: data.cards }), history }; // cards: from when the site had them
}

export function local(method, path) {
  const data = read(), id = Number(path.split("/")[3]);
  if (method === "DELETE") {
    data.history = data.history.filter((e) => e.id !== id);
    write(data);
    return {};
  }
  if (id) return data.history.find((e) => e.id === id);
  return data.history.map(({ id, model, created, result: { japanese, natural, tone } }) => ({ id, model, created, japanese, natural, tone })).reverse();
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

/** Add what a copy holds to what is here. */
export function loadCopy(json) {
  let copy;
  try { copy = JSON.parse(json); } catch { /* said below */ }
  if (!Array.isArray(copy?.history)) throw new Error("That file isn't a copy made by this site.");
  copy = tidy(copy);
  const data = read();
  const before = data.history.length;
  data.history = [...copy.history.filter((e) => !data.history.some((x) => x.text === e.text)), ...data.history]
    .sort((a, b) => (a.created < b.created ? -1 : a.created > b.created ? 1 : 0));
  const added = data.history.length - before;
  write(data);
  return added;
}
