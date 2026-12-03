"""Text normalization shared by the trie, the graph, and the loader.

Neighborhood and municipality names in the SEPOMEX file mix accents,
punctuation, and capitalization. Search keys collapse those differences
so "Mérida", "merida", and "MERIDA" hit the same node.
"""


_ACCENTS = str.maketrans({
    "Á": "A", "É": "E", "Í": "I", "Ó": "O", "Ú": "U", "Ü": "U", "Ñ": "N",
    "À": "A", "Ä": "A", "Â": "A",
    "È": "E", "Ë": "E", "Ê": "E",
    "Ì": "I", "Ï": "I", "Î": "I",
    "Ò": "O", "Ö": "O", "Ô": "O",
    "Ù": "U", "Û": "U",
    "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ü": "u", "ñ": "n",
    "à": "a", "ä": "a", "â": "a",
    "è": "e", "ë": "e", "ê": "e",
    "ì": "i", "ï": "i", "î": "i",
    "ò": "o", "ö": "o", "ô": "o",
    "ù": "u", "û": "u",
})


def normalize(text):
    """Uppercase, strip accents, and keep letters, digits, and single spaces."""
    if not text:
        return ""
    text = str(text).translate(_ACCENTS).upper()
    out = []
    previous_space = False
    for char in text:
        if ("A" <= char <= "Z") or ("0" <= char <= "9"):
            out.append(char)
            previous_space = False
        elif char in " \t.-/'":
            if out and not previous_space:
                out.append(" ")
                previous_space = True
    if out and out[-1] == " ":
        out.pop()
    return "".join(out)


def municipality_key(estado, municipio):
    """Stable graph id. State comes first because municipality names repeat."""
    return normalize(estado) + "|" + normalize(municipio)
