"""Gemini wrapper (free tier). Tries each model in GEMINI_MODELS in order."""
import json
import re
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime, timedelta, timezone

from google import genai
from google.genai import types

from . import config
from .log import log

IST = timezone(timedelta(hours=5, minutes=30))
_clients: dict[str, genai.Client] = {}
_clients_lock = threading.Lock()


def client(name: str = "default") -> genai.Client:
    """One connection pool per name (each model, plus "embed"), so parallel requests never share one connection.
    Created on first use, not at import: importing KAIRO must work before the user has entered a key."""
    with _clients_lock:
        if name not in _clients:
            # ms: 12 s so a stuck call never hangs the voice loop; "slow:" clients (reading a PDF) may take much longer
            timeout = 90000 if name.startswith("slow:") else 12000
            _clients[name] = genai.Client(api_key=config.GEMINI_API_KEY, http_options=types.HttpOptions(timeout=timeout))
        return _clients[name]


def _broken_connection(e: Exception) -> bool:
    text = str(e)
    return "has been closed" in text or "10038" in text  # seen under parallel load on Windows


def with_client(name: str, fn):
    """fn(client) with that name's connection. A broken connection is rebuilt and the call retried once."""
    for attempt in range(2):
        try:
            return fn(client(name))
        except Exception as e:
            if attempt == 0 and _broken_connection(e):
                with _clients_lock:
                    _clients.pop(name, None)
                continue
            raise


def _config(model: str, system: str, as_json: bool) -> types.GenerateContentConfig:
    kwargs = {}
    if "2.5" in model:  # only 2.5 models accept thinking_budget; others return 400
        kwargs["thinking_config"] = types.ThinkingConfig(thinking_budget=0)
    elif "3.5" in model:  # measured (scripts/gemini_speed.py): MINIMAL removes the 3 s spikes of the default
        kwargs["thinking_config"] = types.ThinkingConfig(thinking_level="MINIMAL")
    elif "3.1" in model:  # this model is slower with MINIMAL than with LOW
        kwargs["thinking_config"] = types.ThinkingConfig(thinking_level="LOW")
    return types.GenerateContentConfig(
        system_instruction=system,
        response_mime_type="application/json" if as_json else "text/plain",
        temperature=0.2, **kwargs)


def _parse_json(text: str):
    """First JSON object in the text; tolerates code fences and trailing junk some models add."""
    text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    obj, _ = json.JSONDecoder().raw_decode(text[text.index("{"):])
    return obj


_cooldown: dict[str, float] = {}  # model -> time before which it is skipped (quota / not found)


def cooldown_seconds(msg: str) -> float:
    """How long to skip a model after an error. Free-tier quotas are per minute (15 requests/min/model) or per day;
    Google says when to retry ("Please retry in 57.9s"), so follow that instead of a flat guess."""
    if "NOT_FOUND" in msg or "PerDay" in msg:
        return 3600.0
    m = re.search(r"retry in ([0-9.]+)s", msg)
    return min(float(m.group(1)) + 1.0, 900.0) if m else 60.0


HEDGE_AFTER_SECONDS = 2.5  # a slow model gets a second opinion from the next one (Gemini sometimes takes 3-8 s)


SLOW_HEDGE_AFTER_SECONDS = 30.0  # reading a PDF legitimately takes 10-30 s; only then ask a second model


def _attempt(model: str, contents, system: str, as_json: bool, slow: bool = False):
    """One call to one model. `contents` is the prompt text, or [pdf part, prompt text]. Returns (output, milliseconds)."""
    started = time.time()
    r = with_client(("slow:" if slow else "") + model, lambda c: c.models.generate_content(
        model=model, contents=contents, config=_config(model, system, as_json)))
    out = _parse_json(r.text) if as_json else r.text.strip()
    return out, int((time.time() - started) * 1000)


def generate(prompt: str, system: str, as_json: bool = True, parts: list | None = None, slow: bool = False):
    """Ask Gemini. Models are tried in GEMINI_MODELS order, skipping any in cooldown. A model that fails is
    replaced by the next one at once; a model that is merely slow is raced against the next one (hedging):
    whichever answers first wins. `parts` are extra inputs such as a PDF; `slow=True` allows long calls."""
    contents = [*parts, prompt] if parts else prompt
    hedge_after = SLOW_HEDGE_AFTER_SECONDS if slow else HEDGE_AFTER_SECONDS
    now = time.time()
    queue = [m for m in config.GEMINI_MODELS if _cooldown.get(m, 0) <= now] or list(config.GEMINI_MODELS)
    running: dict = {}  # future -> model
    errors: list[str] = []
    pool = ThreadPoolExecutor(max_workers=max(len(queue), 1))

    def start_next() -> bool:
        if not queue:
            return False
        model = queue.pop(0)
        running[pool.submit(_attempt, model, contents, system, as_json, slow)] = model
        return True

    try:
        start_next()
        while running:
            done, _ = wait(running, timeout=hedge_after if queue else None, return_when=FIRST_COMPLETED)
            if not done:  # still waiting: also ask the next model
                log("Gemini", f"{', '.join(running.values())} slow (over {hedge_after}s), also asking {queue[0]}")
                start_next()
                continue
            for fut in done:
                model = running.pop(fut)
                try:
                    out, ms = fut.result()
                except Exception as e:  # quota (429), missing model, bad JSON, network: move on
                    msg = str(e)
                    errors.append(f"{model}: {msg[:120]}")
                    log("Gemini", f"{model} failed ({msg[:60]}), trying next")
                    if "RESOURCE_EXHAUSTED" in msg or "NOT_FOUND" in msg:
                        _cooldown[model] = time.time() + cooldown_seconds(msg)
                    if not running:
                        start_next()
                    continue
                log("Gemini", f"{model} replied  ({ms} ms)")
                return out
        raise RuntimeError("all Gemini models failed: " + " | ".join(errors))
    finally:
        pool.shutdown(wait=False)  # a slower duplicate may still be running; do not wait for it


INTENT_SYSTEM = """You are the intent parser for KAIRO, a Hinglish voice memory assistant for Indian students.
The input is a speech transcript (Hindi/Hinglish/English, usually Devanagari, may contain recognition errors).
Return ONE JSON object:
{
 "intent": "save" | "forget" | "recall" | "remind" | "quiz" | "briefing" | "other",
 "memory":   {"devanagari": str, "latin": str, "keywords": [str], "corrections": [{"heard": str, "meant": str}]},   // intent=save
 "query":    {"devanagari": str, "latin": str, "keywords": [str]},   // intent=forget or recall
 "reminder": {"task_devanagari": str, "task_latin": str, "day": "today"|"tomorrow"|"day_after"|"", "date": "YYYY-MM-DD"|"", "hour": int,
              "minute": int, "period": "am"|"pm"|"", "in_minutes": int},  // intent=remind
 "quiz":     {"topic": str},   // intent=quiz
 "briefing": {"action": "now"|"daily_on"|"daily_off", "hour": int, "minute": int},   // intent=briefing
 "reply": str   // intent=other: a short friendly reply (rules below)
}
Rules:
- save: triggers like "yaad rakhna" / "याद रखना", "remember", "note kar lo". These ALWAYS mean save, even if the sentence mentions a day or a time ("याद रखना कल जिम जाना है" is a save, not a reminder). Strip the trigger; keep the fact. Write the fact in BOTH scripts.
- corrections (save only): words in the transcript that speech recognition clearly got wrong, as single Devanagari words exactly as they appear in the transcript ("heard") and the correct Devanagari spelling ("meant"). Only subjects, names, technical or project terms (e.g. heard "वैवाह", meant "वायवा" for "viva"). Never grammar words, never rewording. Usually empty [].
- SCRIPTS ARE STRICT: every "devanagari" field must be written in Devanagari script (English words transliterated, e.g. "maths" -> "मैथ्स", "integration" -> "इंटीग्रेशन"), even when the input is Latin. Every "latin" field must be Latin letters only (Hinglish romanization). Never copy the same text into both.
- forget: "bhool jao", "delete", "hata do". query = what to forget.
- recall: any question about something the user told KAIRO before ("maths mein kya bacha hai?").
- quiz: the user asks to be quizzed or tested on their own notes: "quiz karo", "mujhe test karo", "sawal poochho", "क्विज़ करो". topic = the subject if one was said ("maths", "physics"), else "".
- briefing: the user asks for their plan for the day ("aaj ka plan", "morning briefing", "aaj kya kya hai") -> action "now". "roz subah 8 baje plan sunana" -> action "daily_on" with hour (0-23, 24-hour clock: subah 8 = 8, shaam 6 = 18; 8 if no time was said) and minute (0 if not said). "plan band karo" / "briefing band karo" -> action "daily_off". A briefing summarises the whole day; a reminder is about ONE task.
- remind: ONLY when the user asks to be reminded or alarmed: "yaad dilana" / "याद दिलाना", "remind me", "alarm". Report ONLY what the user said; do not compute the final time (code does that).
  day: "today" (aaj), "tomorrow" (kal), "day_after" (parso), or "" if no day was said.
  date: ONLY if a weekday or calendar date was said ("friday", "somvar", "15 november"): the next such date as YYYY-MM-DD, computed from the current date/weekday given below; else "".
  hour/minute: the clock time as spoken ("1:10", "01:10" -> hour 1, minute 10; "saade nau" -> 9:30; "sawa do" -> 2:15; "paune teen" -> 2:45). hour=-1 if no clock time was said.
  period: "am" or "pm" ONLY if a day-part word or am/pm was said: subah=am, dopahar=pm, shaam=pm, raat=pm for hours 6-11 but am for 12-4 ("raat 1:10" = am). Otherwise "". Never guess a period.
  in_minutes: for "5 minute baad" / "aadhe ghante mein" (30) / "ek ghante baad" (60); else 0.
  task_devanagari: the thing to be reminded, with obvious speech-recognition errors fixed, short noun phrase (e.g. "पनी पीने का" -> "पानी पीना"). task_latin: its correct Hinglish romanization (e.g. "paani peena").
- keywords: 3-8 LATIN lowercase words, with common spelling variants (e.g. maths, math, mathematics, ganit). Subjects, names, projects, topics only.
- reply (intent=other): 1-2 short spoken sentences in DEVANAGARI script only. Your name is KAIRO; write it as कैरो. You are a woman: always use FEMININE forms for yourself ("मैं याद रखूँगी", "मैं बताती हूँ"), never masculine ("रखूँगा"). Never assume the user's gender: address them politely with "आप" and avoid gendered verb endings for them.
- Fill only the field for the chosen intent; omit the others.
"""


# KAIRO is a woman, but the user's gender is unknown: forms aimed at the user must not be feminine.
# Prompts alone are not reliable for this, so it is enforced here ("सकती हूँ" about herself is left alone).
_USER_FEMININE = (("सकती हैं", "सकते हैं"), ("सकती हो", "सकते हो"), ("चाहती हैं", "चाहते हैं"),
                  ("चाहती हो", "चाहते हो"), ("करती हैं", "करते हैं"), ("करती हो", "करते हो"))


def neutral_user(text: str) -> str:
    for fem, neutral in _USER_FEMININE:
        text = text.replace(fem, neutral)
    return text


def has_devanagari(text: str) -> bool:
    return any("ऀ" <= c <= "ॿ" for c in text)


def _transliterate(text: str, to: str) -> str:
    if to == "devanagari":
        system = "Transliterate the text, keeping words and meaning, into DEVANAGARI script (English words too)."
    else:
        system = "Transliterate the text into Latin letters only (natural Hinglish romanization)."
    return generate(text, system + ' Return JSON: {"text": str}')["text"]


def _fix_scripts(d: dict, dev_key: str, lat_key: str) -> None:
    """The model can copy one script into both fields; enforce each field's script in code."""
    if d.get(dev_key) and not has_devanagari(d[dev_key]):
        d[dev_key] = _transliterate(d.get(lat_key) or d[dev_key], "devanagari")
    if d.get(lat_key) and has_devanagari(d[lat_key]):
        d[lat_key] = _transliterate(d[lat_key], "latin")


def parse_intent(transcript: str) -> dict:
    now = datetime.now(IST).strftime("%A %Y-%m-%d %H:%M (IST, +05:30)")
    intent = generate(f"Current time: {now}\nTranscript: {transcript}", INTENT_SYSTEM)
    log("Gemini", f"intent = {intent.get('intent')}")
    if isinstance(intent.get("reply"), str):
        intent["reply"] = neutral_user(intent["reply"])
    if intent.get("intent") == "save":
        _fix_scripts(intent["memory"], "devanagari", "latin")
    elif intent.get("intent") in ("recall", "forget"):
        _fix_scripts(intent["query"], "devanagari", "latin")
    elif intent.get("intent") == "remind":
        _fix_scripts(intent["reminder"], "task_devanagari", "task_latin")
    return intent


ANSWER_SYSTEM = """You are KAIRO (written कैरो in Devanagari), a warm assistant with a FEMALE voice. Answer the user's question using ONLY the memories given.
Write the reply in DEVANAGARI script only (English terms transliterated, e.g. वायवा, इंटीग्रेशन), 1-2 short sentences of natural spoken Hindi.
Answer directly and briefly, like "कल ओजेटी का वायवा है।" with no filler such as "मैं आपको बताती हूँ".
If you refer to yourself you are a woman: use FEMININE forms ("याद रखूँगी"), never masculine ("रखूँगा"). Never assume the user's gender: avoid gendered verb endings for the user.
The memories were found by a search that works across scripts and synonyms, so the question may use different words than the memory (e.g. "पदार्थ विज्ञान" = physics, "calculus" = integration/differential equations, "workout" = gym). If a memory is plausibly about the same topic, answer from it.
Only if no memory is about the topic, say briefly that you don't remember it. Return JSON: {"reply": str}"""


def answer(question: str, memories: list[str]) -> str:
    mem = "\n".join(f"- {m}" for m in memories) or "(none)"
    return neutral_user(generate(f"Question: {question}\nMemories:\n{mem}", ANSWER_SYSTEM)["reply"])


REWRITE_SYSTEM = """A keyword search over the user's saved notes (Hinglish, both Devanagari and Latin) found no confident match.
Produce alternative search words that could appear in the note that answers the question: synonyms, narrower topics
under a broad word (calculus -> integration, differentiation, differential equations, maths), broader topics, the
English or Hindi equivalent, and BOTH scripts (Latin and Devanagari) for each idea. Single words only, 10-16 words.
If a list of already-tried words is given, do not repeat them and go broader or more different.
Return JSON: {"terms": [str]}"""


def rewrite_query(question: str, tried: list[str]) -> list[str]:
    out = generate(f"Question: {question}\nAlready tried: {', '.join(tried)}", REWRITE_SYSTEM)
    terms = out.get("terms", [])
    return [t for t in terms if isinstance(t, str) and t.strip()]


QUIZ_SYSTEM = """You write short spoken quiz questions from a student's own notes. The notes are a numbered list.
For EACH note write ONE clear question whose answer is stated in that note, plus the short correct answer.
DEVANAGARI script only (English terms transliterated, e.g. "इंटीग्रेशन"). Each question under 15 words, natural spoken Hindi.
The student hears ONLY the question, never the note, so it must make sense on its own: name the subject or topic and ask for ONE
specific thing. Never ask vague questions like "क्या हो गया है?". For a to-do or status note, ask about the status or the item.
Examples: note "मैथ्स में इंटीग्रेशन हो गया, डिफरेंशियल इक्वेशंस बाकी हैं" -> question "मैथ्स में कौन सा टॉपिक अभी बाकी है?",
answer "डिफरेंशियल इक्वेशंस". Note "कल ओजेटी का वायवा है" -> question "ओजेटी का वायवा कब है?", answer "कल".
Return JSON {"items": [{"question": str, "answer": str}]} with exactly one item per note, in the same order."""


def make_quiz(notes: list[str]) -> list[dict]:
    """One question + expected answer per note (Devanagari)."""
    listing = "\n".join(f"{i + 1}. {n}" for i, n in enumerate(notes))
    items = generate(f"Notes:\n{listing}", QUIZ_SYSTEM).get("items", [])
    quiz = []
    for i in items:
        if not isinstance(i, dict):
            continue
        # Gemini can return a number, a list or blank text in place of a string. Keep only real text, so one bad item is
        # dropped instead of crashing the whole quiz on .strip(), or being spoken as an empty question.
        question, answer = i.get("question"), i.get("answer")
        if isinstance(question, str) and isinstance(answer, str) and question.strip() and answer.strip():
            quiz.append({"question": question.strip(), "answer": answer.strip()})
    return quiz


JUDGE_SYSTEM = """You are KAIRO (written कैरो in Devanagari), a warm assistant with a FEMALE voice, quizzing a student.
The student answered a quiz question OUT LOUD. The answer is a speech-to-text transcript: Hindi/Hinglish/English, in different
words than the expected answer, and may contain recognition errors. Judge the MEANING, leniently.
verdict is one of:
  "correct": the meaning matches the expected answer (different wording or spelling is fine)
  "wrong":   it does not match
  "skip":    they don't know or want to skip ("पता नहीं", "skip", "अगला")
  "stop":    they want to end the quiz ("बस", "रुको", "बंद करो", "stop")
feedback: ONE short sentence in DEVANAGARI, warm and encouraging. correct: praise it. wrong or skip: kindly say the right answer.
stop: a short friendly goodbye. You are a woman: feminine forms for yourself only ("मैं बताती हूँ"). Never assume the user's gender:
address them with "आप" and avoid gendered verb endings for them.
Return JSON {"verdict": str, "feedback": str}."""


def judge_answer(question: str, expected: str, heard: str) -> dict:
    out = generate(f"Question: {question}\nExpected answer: {expected}\nStudent said: {heard}", JUDGE_SYSTEM)
    verdict = out.get("verdict", "wrong")
    if verdict not in ("correct", "wrong", "skip", "stop"):
        verdict = "wrong"
    return {"verdict": verdict, "feedback": neutral_user(str(out.get("feedback", "")).strip())}


BRIEFING_SYSTEM = """You are KAIRO (written कैरो in Devanagari), a warm assistant with a FEMALE voice, giving a student their plan for the day.
You get the current date and time, their reminders for today (with times) and their recent notes.
Write 3 to 4 short spoken sentences in DEVANAGARI script only (English terms transliterated): a greeting that fits the time of day,
then today's reminders in time order (say the times naturally, e.g. "सुबह नौ बजे"), then at most one recent note worth remembering.
If there are no reminders, say the day is free. Do not invent anything that is not in the data.
You are a woman: feminine forms for yourself only. Never assume the user's gender: address them with "आप", no gendered verb endings for them.
Return JSON {"text": str}."""


def make_briefing(now_text: str, reminders: list[str], notes: list[str]) -> str:
    rem = "\n".join(f"- {r}" for r in reminders) or "(none)"
    note = "\n".join(f"- {n}" for n in notes) or "(none)"
    out = generate(f"Now: {now_text}\nReminders today:\n{rem}\nRecent notes:\n{note}", BRIEFING_SYSTEM)
    return neutral_user(str(out.get("text", "")).strip())


PDF_SYSTEM = """You turn a student's study document (the attached PDF) into short spoken study notes for a voice assistant.
The PDF may be typed, handwritten or scanned, in Hindi, English or a mix, and may contain maths.
Write up to 12 notes. Each note is ONE fact, definition, rule or step worth remembering, short enough to say aloud
(under 25 words). Cover the most important content first; if the document is long, spread the notes across it.
Rules:
- No page numbers, no "as shown above", no references to figures: every note must make sense on its own.
- Maths: describe formulas in words ("the integral of x is x squared by two, plus a constant"), never long symbol strings.
- "devanagari": the note in DEVANAGARI script (English terms transliterated, e.g. "इंटीग्रेशन").
- "latin": the same note in Hinglish, LATIN letters only (no Devanagari).
- "keywords": 3-6 lowercase LATIN words with common spelling variants (subject, topic, key terms).
- "title": a short Latin topic name for the document, e.g. "maths calculus chapter 3".
Do not invent facts that are not in the document. If the PDF has no readable study content, return {"title": "", "notes": []}.
Return JSON {"title": str, "notes": [{"devanagari": str, "latin": str, "keywords": [str]}]}."""


def read_study_pdf(pdf: bytes) -> dict:
    """Study notes from a PDF, read by Gemini (works on scanned pages and Hindi too).
    Returns {"title": str, "notes": [{"devanagari", "latin", "keywords"}]}; the notes list may be empty."""
    part = types.Part.from_bytes(data=pdf, mime_type="application/pdf")
    out = generate("Turn the attached document into study notes.", PDF_SYSTEM, parts=[part], slow=True)
    notes = []
    for n in out.get("notes", []):
        if not (isinstance(n, dict) and str(n.get("devanagari", "")).strip() and str(n.get("latin", "")).strip()):
            continue
        _fix_scripts(n, "devanagari", "latin")  # enforce each field's script, as for spoken notes
        notes.append({
            "devanagari": n["devanagari"].strip(),
            "latin": n["latin"].strip(),
            "keywords": [str(k).lower().strip() for k in n.get("keywords", []) if str(k).strip()][:8],
        })
    return {"title": str(out.get("title", "")).strip(), "notes": notes}
