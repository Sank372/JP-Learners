"""Ask Gemma 4 to explain a sentence. Cloudflare runs this open model for the public website."""
import http.client
import json
import re
import urllib.error
import urllib.request
from contextlib import closing

from app.translate import SYSTEM as GEMINI_SYSTEM
from app.translate import ApiError, is_japanese, shapes, translate
from app.words import ending, split

API = "https://api.cloudflare.com/client/v4/accounts"
MODEL = "@cf/google/gemma-4-26b-a4b-it"
MAX_TOKENS = 4000
IDLE = 45  # seconds to wait for the next piece of an answer


def _with_corrected(shape: dict) -> dict:
    """Ask for the whole corrected sentence first, so the rest of the answer can build on it."""
    fields = {}
    for name, field in shape["properties"].items():
        if name == "correction":
            fields["corrected"] = {"type": "string"}
        fields[name] = field
    return shape | {"properties": fields, "required": list(fields)}


# In tests its "formal" suggestions were often wrong, so it isn't asked for any.
_JAPANESE, _ENGLISH = shapes(["rough", "casual", "polite"])
ANSWERS = (_with_corrected(_JAPANESE), _ENGLISH)


def _reworded(system: str, changes: dict[str, str]) -> str:
    for old, new in changes.items():
        if system.count(old) != 1:
            raise ValueError(f"The shared instructions no longer say: {old}")
        system = system.replace(old, new)
    return system


# Each change answers a mistake Gemma 4 made in tests.
SYSTEM = _reworded(GEMINI_SYSTEM, {
    "- natural: what an English speaker would really say in the same situation.":
        "- natural: the translation in English, never in Japanese: what an English speaker "
        "would really say in the same situation.",
    "- tone and tone_note: how it comes across to the listener, in one short sentence.":
        "- tone: rough is rude or vulgar. casual is plain endings such as 食べた, 行く or だ, even "
        "for a neutral statement. polite is です or ます endings. formal is respectful or humble "
        "language such as いただく or ございます.\n"
        "- tone_note: how it comes across to the listener, in one short sentence. Whether it is "
        "correct Japanese belongs in `correction`, not here.",
    "- correction: if the learner's Japanese has a mistake or sounds unnatural, the natural version "
    "and why, in one or two sentences. Otherwise an empty string.":
        "- corrected (only for a Japanese sentence): if it has a mistake or sounds unnatural, the "
        "whole sentence put right, in the same tone. Otherwise an empty string.\n"
        "- correction: if you put the sentence right, what was wrong and why, in one or two "
        "sentences. Otherwise an empty string.",
    'For a particle say its job here, such as "marks the object".':
        'For a particle say its job here, such as "marks the object". Explain each word exactly '
        "as given, even if it is a mistake.",
    "- alternatives: the same message in the other tones, at most one for each tone.":
        "- alternatives: the same message in the other tones, at most one for each tone. If you "
        "gave `corrected`, change the tone of that sentence and never repeat the mistake.",
    "Write for a learner:":
        "Write Japanese words in Japanese script, never in romaji. Write for a learner:",
})


def _in_japanese(text: str) -> bool:
    """Whether what should be English isn't. A quoted Japanese word is fine."""
    return len(re.findall(r"[\u3040-\u30ff\u3400-\u9fff]", text)) > len(re.findall(r"[A-Za-z]", text))


def problems(sentence: str, answer: dict) -> list[str]:
    """Mistakes the app can see by itself, in words that tell the model how to put them right."""
    found = []
    if _in_japanese(answer["natural"]):
        found.append("`natural` was in Japanese. It must be the English translation.")
    how = ending(sentence)
    if how == "plain" and answer["tone"] == "polite":
        found.append("`tone` was polite, but the sentence has a plain ending, so it is casual or rough.")
    if how == "polite" and answer["tone"] == "casual":
        found.append("`tone` was casual, but the sentence has a polite ending, so it is polite or formal.")
    return found


def _key_words(sentence: str) -> set[str]:
    return {w["base"] for w in split(sentence) if w["kind"] in ("verb", "adjective", "na-adjective")}


def _tidy(answer: dict, text: str) -> dict:
    """Show the corrected sentence in the correction. Leave out suggestions that repeat the
    mistake, and all but the first for each tone: a second one is usually odd."""
    answer = dict(answer)
    right = answer.pop("corrected", "").strip()
    wrong = set()
    if right and right != text:
        wrong = _key_words(text) - _key_words(right)
        why = answer.get("correction", "")
        if right not in why:
            answer["correction"] = f"{right}{'' if right[-1] in '。！？!?' else '。'} {why}".strip()
    if "alternatives" in answer:
        kept, tones = [], set()
        for a in answer["alternatives"]:
            if "note" in a:  # finished
                if a["tone"] in tones or a["japanese"] == text or wrong & _key_words(a["japanese"]):
                    continue
                tones.add(a["tone"])
            kept.append(a)
        answer["alternatives"] = kept
    return answer


def explain_sentence(text: str, words: list[str], send):
    """Yield the answer as it grows, like `translate`. A mistake the app can see is sent back once."""
    system = SYSTEM
    for last_try in (False, True):
        checked, fixed, wrong = False, {}, []
        try:
            with closing(translate(text, words, MODEL, send, system, ANSWERS)) as growing:
                for answer in growing:
                    if not checked and "tone_note" in answer:  # `natural` and `tone` are finished
                        checked = True
                        sentence = text if is_japanese(text) else answer["japanese"]
                        wrong = problems(sentence, answer)
                        if wrong and not last_try:
                            break
                        if _in_japanese(answer["natural"]):
                            raise ApiError("unreadable")
                        if wrong:
                            fixed = {"tone": "polite" if ending(sentence) == "polite" else "casual"}
                    if not _in_japanese(answer.get("natural", "")):
                        yield _tidy(answer, text) | fixed
                else:
                    return
        except ApiError as e:
            if e.code != "unreadable" or last_try:
                raise
            wrong = ["It did not match the schema."]
        system = f"{SYSTEM}\n\nYour last answer had a mistake. {' '.join(wrong)}"


def explain(e: ApiError) -> str:
    """What a visitor should know and do about an error."""
    return {
        "quota_exceeded": "Today's free AI answers have run out for everyone. They come back at midnight UTC. "
                          "Words, kanji and your cards still work.",
        "service_unavailable": "The AI is busy right now. Wait a moment and try again.",
        "deadline_exceeded": "The AI is taking too long. Wait a moment and try again.",
        "incomplete": "The answer got too long and was cut off. Try a shorter sentence.",
        "unreadable": "The AI's answer didn't come out right. Please try again.",
    }.get(e.code, "The AI part isn't working right now. Words, kanji and your cards still work.")


def read_error(status: int, body: bytes) -> ApiError:
    try:
        data = json.loads(body)
        error = data["errors"][0] if data.get("errors") else data["error"]
        code, message = str(error.get("code", "")), str(error.get("message", ""))
    except (ValueError, LookupError, TypeError, AttributeError):
        code, message = "", ""
    if code == "3036" or "daily free allocation" in message:
        return ApiError("quota_exceeded", message)
    if status == 408:
        return ApiError("deadline_exceeded", message)
    if status == 429 or status >= 500:
        return ApiError("service_unavailable", message)
    return ApiError("authentication" if status in (401, 403) else "refused", message or f"HTTP {status}")


def ask_gemma(account: str, token: str):
    """What `translate` needs to reach Cloudflare: takes a request, yields the text as it arrives."""

    def send(body: dict):
        schema = body["response_format"]["schema"]
        request = urllib.request.Request(
            f"{API}/{account}/ai/v1/chat/completions",
            data=json.dumps({
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": f"{body['system_instruction']}\n\nAnswer with one JSON object "
                                                  f"and nothing else, matching this schema:\n{json.dumps(schema)}"},
                    {"role": "user", "content": body["input"]},
                ],
                "response_format": {"type": "json_schema",
                                    "json_schema": {"name": "answer", "schema": schema, "strict": True}},
                "chat_template_kwargs": {"enable_thinking": False},
                "max_completion_tokens": MAX_TOKENS,
                "stream": True,
            }).encode(),
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                     "User-Agent": "translator"})
        try:
            response = urllib.request.urlopen(request, timeout=IDLE)
        except urllib.error.HTTPError as e:
            with e:
                raise read_error(e.code, e.read()) from None
        except TimeoutError:
            raise ApiError("deadline_exceeded") from None
        except (OSError, http.client.HTTPException) as e:
            raise ApiError("deadline_exceeded" if isinstance(getattr(e, "reason", None), TimeoutError) else "offline") from None
        finish = ""
        with response:
            try:
                for line in response:
                    if not line.startswith(b"data: {"):
                        continue
                    event = json.loads(line[6:])
                    if event.get("error") or event.get("errors"):
                        raise read_error(500, line[6:])
                    for choice in event.get("choices") or []:
                        finish = choice.get("finish_reason") or finish
                        if text := (choice.get("delta") or {}).get("content"):
                            yield text
            except TimeoutError:
                raise ApiError("deadline_exceeded") from None
            except (OSError, http.client.HTTPException):
                raise ApiError("offline") from None
            except (ValueError, LookupError, TypeError, AttributeError):
                raise ApiError("unreadable") from None
        if finish == "length":
            raise ApiError("incomplete")

    return send
