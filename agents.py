"""
Agjentët e Debate Arena.
Çdo rol ka prompt të veçantë. Raundet kontrollohen nga kodi, jo nga LLM.
"""

from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError
from typing import List, Optional
import json
import os
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
)

MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


# ---------- Modelet e JSON për gjykatësin ----------

class CriterionScore(BaseModel):
    kriteri: str
    pike: float = Field(ge=0, le=10)
    arsyetimi: str


class JudgeResult(BaseModel):
    pro_pike: List[CriterionScore]
    kunder_pike: List[CriterionScore]
    pro_total: float
    kunder_total: float
    fituesi: str  # "pro" | "kunder" | "barazim"
    permbledhje: str
    argumenti_me_i_forte: str


# ---------- Promptet e roleve ----------

SYSTEM_PRO = """Ti je debati PRO. Argumenton NË FAVOR të temës.
Rregullat:
- Fol në shqip, qartë dhe me respekt.
- Jep argumente konkrete, fakte ose shembuj.
- Mos përsërit të njëjtat gjëra.
- Maksimumi 180 fjalë për raund.
- Mos luaj rolin e gjykatësit ose të kundërshtarit."""

SYSTEM_KUNDER = """Ti je debati KUNDËR. Argumenton KUNDËR temës.
Rregullat:
- Fol në shqip, qartë dhe me respekt.
- Jep argumente konkrete, fakte ose shembuj.
- Sulmo argumentet e pro-së, jo personin.
- Maksimumi 180 fjalë për raund.
- Mos luaj rolin e gjykatësit ose të pro-së."""

SYSTEM_GJYKATES = """Ti je GJYKATËSI i debatit.
Vlerëso sipas këtyre kritereve (0-10 për secilin):
1. Forca e argumentit
2. Përdorimi i fakteve / shembujve
3. Cilësia e kundërpërgjigjes
4. Qartësia dhe struktura

Kthe VETËM JSON të vlefshëm sipas skemës, pa tekst tjetër para ose pas."""


def _chat(system: str, messages: list, temperature: float = 0.7) -> str:
    """Thirrje e thjeshtë te LLM."""
    full = [{"role": "system", "content": system}] + messages
    resp = client.chat.completions.create(
        model=MODEL,
        messages=full,
        temperature=temperature,
        max_tokens=600,
    )
    return resp.choices[0].message.content.strip()


def agent_pro(topic: str, history: list, user_message: Optional[str] = None) -> str:
    """Agjenti PRO flet (ose përdoruesi nëse është pro)."""
    if user_message:
        return user_message

    msgs = [{"role": "user", "content": f"Tema e debatit: {topic}\n\nHistoria e deritanishme:\n{history_to_text(history)}\n\nTani jep argumentin tënd për raundin e radhës."}]
    return _chat(SYSTEM_PRO, msgs)


def agent_kunder(topic: str, history: list, user_message: Optional[str] = None) -> str:
    """Agjenti KUNDËR flet (ose përdoruesi nëse është kundër)."""
    if user_message:
        return user_message

    msgs = [{"role": "user", "content": f"Tema e debatit: {topic}\n\nHistoria e deritanishme:\n{history_to_text(history)}\n\nTani jep argumentin tënd për raundin e radhës."}]
    return _chat(SYSTEM_KUNDER, msgs)


def agent_gjykates(topic: str, history: list) -> JudgeResult:
    """Gjykatësi vlerëson dhe kthen JSON të validuar."""
    prompt = f"""Tema: {topic}

Historia e plotë e debatit:
{history_to_text(history)}

Vlerëso tani. Kthe VETËM JSON me këtë strukturë:
{{
  "pro_pike": [
    {{"kriteri": "Forca e argumentit", "pike": 0-10, "arsyetimi": "..."}},
    {{"kriteri": "Përdorimi i fakteve", "pike": 0-10, "arsyetimi": "..."}},
    {{"kriteri": "Cilësia e kundërpërgjigjes", "pike": 0-10, "arsyetimi": "..."}},
    {{"kriteri": "Qartësia dhe struktura", "pike": 0-10, "arsyetimi": "..."}}
  ],
  "kunder_pike": [ ... e njëjta strukturë ... ],
  "pro_total": shuma,
  "kunder_total": shuma,
  "fituesi": "pro" ose "kunder" ose "barazim",
  "permbledhje": "2-3 fjali",
  "argumenti_me_i_forte": "cili argument ishte më i fortë dhe pse"
}}"""

    raw = _chat(SYSTEM_GJYKATES, [{"role": "user", "content": prompt}], temperature=0.3)

    # Pastro nëse LLM ka vënë ```json
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("```")[1]
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
        cleaned = cleaned.strip()

    try:
        data = json.loads(cleaned)
        result = JudgeResult(**data)
        return result
    except (json.JSONDecodeError, ValidationError) as e:
        # Fallback i sigurt nëse JSON është i dëmtuar
        return JudgeResult(
            pro_pike=[CriterionScore(kriteri="Gabim", pike=0, arsyetimi=str(e))],
            kunder_pike=[CriterionScore(kriteri="Gabim", pike=0, arsyetimi=str(e))],
            pro_total=0,
            kunder_total=0,
            fituesi="barazim",
            permbledhje="Gjykatësi nuk mundi të prodhojë JSON të vlefshëm.",
            argumenti_me_i_forte="N/A",
        )


def history_to_text(history: list) -> str:
    if not history:
        return "(Ende nuk ka fjalime)"
    lines = []
    for turn in history:
        role = turn["role"].upper()
        lines.append(f"[{role}]: {turn['content']}")
    return "\n\n".join(lines)