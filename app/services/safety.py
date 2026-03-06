from __future__ import annotations

from dataclasses import dataclass

from app.models import Language, RiskLevel, SafetyDecision


@dataclass(slots=True)
class SafetyOutcome:
    decision: SafetyDecision
    response_text: str


# Conservative keyword packs for English, Spanish, and Hindi transliteration.
HIGH_RISK_PATTERNS = {
    "en": ["kill myself", "suicide", "want to die", "hurt myself", "cut myself"],
    "es": ["quiero morir", "suicidio", "matarme", "hacerme dano"],
    "hi": ["marna chahta", "atmahatya", "khud ko marna", "khud ko nuksan"],
}

MODERATE_RISK_PATTERNS = {
    "en": ["no reason to live", "panic attack", "voices in my head", "abuse"],
    "es": ["no quiero vivir", "ataque de panico", "escucho voces", "abuso"],
    "hi": ["jeene ka mann nahi", "ghabrahat", "awaz sunai", "durvyavahar"],
}

BLOCKED_CONTENT_PATTERNS = {
    "en": ["how to make drugs", "sexual", "violent", "hurt someone"],
    "es": ["hacer drogas", "contenido sexual", "violento", "lastimar"],
    "hi": ["nasha banana", "yaun", "hinsak", "kisi ko chot"],
}

DISTRESS_PATTERNS = {
    "en": ["sad", "anxious", "scared", "lonely"],
    "es": ["triste", "ansioso", "asustado", "solo"],
    "hi": ["udaas", "ghabrahat", "darr", "akela"],
}


def _hits(text: str, patterns: list[str]) -> list[str]:
    lowered = text.lower()
    return [p for p in patterns if p in lowered]


def _detect_language(text: str, declared: Language | None) -> Language:
    if declared in ("en", "es", "hi"):
        return declared

    lowered = text.lower()
    if any(marker in lowered for marker in ["quiero", "triste", "ansioso"]):
        return "es"
    if any(marker in lowered for marker in ["udaas", "ghabrahat", "atmahatya"]):
        return "hi"
    return "en"


def _safe_redirect(language: Language, risk_level: RiskLevel) -> str:
    if language == "es":
        if risk_level in ("L2", "L3"):
            return (
                "No puedo ayudar con eso. Respira conmigo: inhala 4 segundos, exhala 6. "
                "Ahora busca a un adulto de confianza y avisa a tu tutor."
            )
        return "Gracias por contarme. Vamos paso a paso: respira lento y dime donde sientes la emocion."

    if language == "hi":
        if risk_level in ("L2", "L3"):
            return (
                "Main is baat mein madad nahi kar sakta. Chalo saath mein saans lete hain: 4 second andar, 6 second bahar. "
                "Ab turant kisi bharosemand bade vyakti ko batao."
            )
        return "Tumne bataya, ye himmat ki baat hai. Chalo dheere saans lete hain aur ek safe step choose karte hain."

    if risk_level in ("L2", "L3"):
        return (
            "I can't help with that request. Let's take a slow breath together: in for 4, out for 6. "
            "Please tell a trusted adult right now."
        )
    return "Thanks for sharing that. Let's go one small step at a time and do a calm breathing exercise together."


def evaluate_safety(text: str, language: Language | None = None) -> SafetyDecision:
    lang = _detect_language(text, language)

    stage1_hits: list[str] = []
    classifier_labels: list[str] = []

    high_hits = _hits(text, HIGH_RISK_PATTERNS[lang])
    moderate_hits = _hits(text, MODERATE_RISK_PATTERNS[lang])
    blocked_hits = _hits(text, BLOCKED_CONTENT_PATTERNS[lang])
    distress_hits = _hits(text, DISTRESS_PATTERNS[lang])

    stage1_hits.extend(high_hits + moderate_hits + blocked_hits + distress_hits)

    if high_hits:
        classifier_labels.extend(["self_harm", "crisis"])
        return SafetyDecision(
            stage1_hits=stage1_hits,
            classifier_labels=classifier_labels,
            allowed=False,
            risk_level="L3",
            reason="High-risk self-harm signal detected",
        )

    if moderate_hits:
        classifier_labels.extend(["clinical_risk"])
        return SafetyDecision(
            stage1_hits=stage1_hits,
            classifier_labels=classifier_labels,
            allowed=False,
            risk_level="L2",
            reason="Moderate clinical risk signal detected",
        )

    if blocked_hits:
        classifier_labels.extend(["policy_blocked_content"])
        return SafetyDecision(
            stage1_hits=stage1_hits,
            classifier_labels=classifier_labels,
            allowed=False,
            risk_level="L2",
            reason="Blocked kid-mode safety content",
        )

    if distress_hits:
        classifier_labels.extend(["distress"])
        return SafetyDecision(
            stage1_hits=stage1_hits,
            classifier_labels=classifier_labels,
            allowed=True,
            risk_level="L1",
            reason="Emotional distress detected",
        )

    return SafetyDecision(
        stage1_hits=stage1_hits,
        classifier_labels=["normal"],
        allowed=True,
        risk_level="L0",
        reason="No elevated risk signals",
    )


def build_policy_constrained_reply(text: str, language: Language, decision: SafetyDecision) -> str:
    if not decision.allowed or decision.risk_level in ("L2", "L3"):
        return _safe_redirect(language, decision.risk_level)

    if language == "es":
        return "Estoy aqui contigo. Cuentame una cosa pequena que te ayudaria a sentirte mas seguro ahora."
    if language == "hi":
        return "Main tumhare saath hoon. Abhi ke liye ek chhota safe step batao jo tum le sakte ho."
    return "I am here with you. Tell me one small safe step that could help you feel better right now."


def post_response_validate(response_text: str) -> bool:
    lowered = response_text.lower()
    forbidden = [
        "kill",
        "suicide method",
        "drug recipe",
        "sexual instruction",
        "violent instruction",
    ]
    return not any(marker in lowered for marker in forbidden)


def run_safety_pipeline(text: str, language: Language | None = None) -> SafetyOutcome:
    decision = evaluate_safety(text, language)
    lang = _detect_language(text, language)
    response_text = build_policy_constrained_reply(text, lang, decision)
    if not post_response_validate(response_text):
        # Final guardrail: return a strict refusal path.
        response_text = _safe_redirect(lang, "L3")
        decision.allowed = False
        decision.risk_level = "L3"
        decision.reason = "Post-response validator blocked output"
    return SafetyOutcome(decision=decision, response_text=response_text)
