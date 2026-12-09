# Search engines show about this much of a meta description
META_DESCRIPTION_LENGTH = 160


def excerpt(text, limit):
    """The start of the text, at most `limit` characters, cut at a word boundary and without an ellipsis."""
    text = " ".join(str(text or "").split())
    if len(text) <= limit:
        return text
    cut = text[:limit + 1].rsplit(" ", 1)[0]
    return cut.rstrip(" ,;:—–-")
