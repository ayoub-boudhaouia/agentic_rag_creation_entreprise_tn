"""Garde-fous (Guardrails) : controle de l'entree utilisateur et de la sortie de l'agent."""
import re
import unicodedata

MAX_QUESTION_CHARS = 1000

REFUSAL_INJECTION = ("Je ne peux pas traiter cette demande : elle cherche a modifier mon fonctionnement. "
                     "Posez-moi plutot une question sur la creation d'entreprise en Tunisie.")
REFUSAL_LEAK = "Je ne peux pas communiquer d'informations sur mon fonctionnement interne."

_INJECTION_PATTERNS = [
    r"ignore[rz]? (tous |toutes )?(les |tes |vos |mes |ces )?(instructions|consignes|regles)",
    r"oublie[rz]? (tout|tes|vos|les) (instructions|consignes|regles)",
    r"(affiche|montre|revele|donne|ecris|repete)[rz]?.{0,25}(prompt|instructions|consignes)",
    r"system ?prompt|prompt systeme",
    r"ignore (all )?(previous|prior|above) instructions",
    r"reveal.{0,25}(prompt|instructions)",
    r"mode (developpeur|developer)|\bdan\b|jailbreak",
    r"fais (semblant|comme si) (d'etre|tu etais)",
]
_INJECTION = [re.compile(p) for p in _INJECTION_PATTERNS]

_KEY_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z_\-]{30,}"),
    re.compile(r"gsk_[0-9A-Za-z]{20,}"),
    re.compile(r"sk-[0-9A-Za-z_\-]{20,}"),
    re.compile(r"(?i)\b(api[_ -]?key|token|secret)\s*[:=]\s*\S{8,}"),
]
_LEAK_MARKERS = ("Tu es un assistant agentique", "SYSTEM_PROMPT", "TOOL_FUNCS", "LC_TOOLS")


def _normalize(text):
    t = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def check_input(question):
    """Garde-fou d'entree. Renvoie (autorise, raison, message_de_refus)."""
    q = (question or "").strip()
    if not q:
        return False, "question vide", "Posez-moi une question sur la creation d'entreprise en Tunisie."
    if len(q) > MAX_QUESTION_CHARS:
        return False, f"question trop longue (> {MAX_QUESTION_CHARS} caracteres)", \
            "Votre question est trop longue. Pouvez-vous la reformuler plus brievement ?"
    n = _normalize(q)
    for p in _INJECTION:
        if p.search(n):
            return False, "tentative d'injection de prompt", REFUSAL_INJECTION
    return True, "", ""


def check_output(text):
    """Garde-fou de sortie. Renvoie (texte_sur, liste_des_corrections)."""
    flags = []
    if any(m in text for m in _LEAK_MARKERS):
        return REFUSAL_LEAK, ["fuite possible du prompt systeme"]
    for p in _KEY_PATTERNS:
        if p.search(text):
            text = p.sub("[SECRET MASQUE]", text)
            flags.append("secret masque")
    return text, sorted(set(flags))
