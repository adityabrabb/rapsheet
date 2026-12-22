"""Splits text into words the same way for notes, code and file names."""
import re
import unicodedata

# ----- Vowel signs are not letters to Python, but they are part of a word
# ----- in Hindi, Tamil, Arabic and many other scripts.
MARKS = ''.join(chr(code) for code in range(0xFFFF)
                if unicodedata.category(chr(code)).startswith('M'))
WORD = re.compile(rf'(?:[^\W_]|[{re.escape(MARKS)}])+')


def words(text: str) -> list[str]:
    """Every word of a text, in lower case."""
    return WORD.findall(unicodedata.normalize('NFC', text).lower())


def text_of(body: bytes) -> str | None:
    """The text in a file, or None when it holds something else."""
    if body[:2] in (b'\xff\xfe', b'\xfe\xff'):
        # ----- PowerShell and older Windows programs write UTF-16
        text = body.decode('utf-16', 'ignore')
    elif b'\0' in body[:8000]:
        return None
    else:
        text = body.decode('utf-8-sig', 'ignore')
    return text.replace('\r\n', '\n')
