"""Очистка текста обращения (без тяжёлых зависимостей)."""
import re

# ОЧИСТКА
FENCE = "`" * 3
RE_COMMENT      = re.compile(r"<!-{1,2}.*?-{1,2}!?>", re.S)
RE_COMMENT_OLD  = re.compile(r"<![^>]{0,3000}>")
RE_CODE_FENCE   = re.compile(FENCE + r".*?" + FENCE, re.S)
RE_CODE_INLINE  = re.compile(r"`[^`\n]{1,300}`")
RE_MD_IMAGE     = re.compile(r"!\[[^\]]*\]\([^)]*\)")
RE_MD_IMAGE_BAD = re.compile(r"!\[[^\]]*\]\(")
RE_MD_LINK      = re.compile(r"\[([^\]\n]{0,120})\]\([^)]*\)")
RE_MD_LINK_BAD  = re.compile(r"\[([^\]\n]{0,120})\]\(")
RE_HTML_TAG     = re.compile(r"</?[a-zA-Z][^>]{0,200}>")
RE_URL          = re.compile(r"https?://\S+|www\.\S+")
RE_PLACEHOLDER  = re.compile(r"_No response_|_Нет ответа_|\bN/A\b|Н/Д")
RE_CHECKLIST    = re.compile(r"-\s*\[[ Xx]\][^\n]{0,200}")
RE_TEMPLATE     = re.compile(r"ТЕМА:|\|\s*ОПИСАНИЕ:")
RE_DECOR        = re.compile(r"[-#*]{2,}")
RE_WS           = re.compile(r"\s+")


def clean_text(text, strip_code=True):
    """strip_code=True — для тональности; strip_code=False — для категории."""
    if not isinstance(text, str):
        return ""

    text = RE_COMMENT.sub(" ", text)
    text = RE_COMMENT_OLD.sub(" ", text)

    if strip_code:
        text = RE_CODE_FENCE.sub(" ", text)
        text = RE_CODE_INLINE.sub(" ", text)

    text = RE_MD_IMAGE.sub(" ", text)
    text = RE_MD_IMAGE_BAD.sub(" ", text)
    text = RE_MD_LINK.sub(r"\1", text)
    text = RE_MD_LINK_BAD.sub(r"\1", text)
    text = RE_HTML_TAG.sub(" ", text)
    text = RE_URL.sub(" ", text)
    text = RE_PLACEHOLDER.sub(" ", text)
    text = RE_CHECKLIST.sub(" ", text)
    text = RE_TEMPLATE.sub(" ", text)
    text = RE_DECOR.sub(" ", text)
    text = text.replace("|", " ")
    text = RE_WS.sub(" ", text)
    return text.strip()
