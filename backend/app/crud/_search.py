def like(text: str) -> str:
    """The text as part of a LIKE pattern, with its own % and _ taken literally. Use with escape='!'."""
    for ch in "!%_":
        text = text.replace(ch, "!" + ch)
    return f"%{text}%"
