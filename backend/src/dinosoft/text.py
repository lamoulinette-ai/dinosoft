"""Nettoyage des textes saisis ou envoyés par l'utilisateur."""

import unicodedata

_REMOVED_CATEGORIES = frozenset({"Cc", "Cf"})


def strip_invisible(raw: str) -> str:
    """Texte sans caractères de contrôle ni de mise en forme (catégories Unicode Cc et Cf)
    et sans espaces en bord.
    """
    kept = "".join(char for char in raw if unicodedata.category(char) not in _REMOVED_CATEGORIES)
    return kept.strip()
