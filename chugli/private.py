"""Learns who and what is in your life from a folder that stays private."""
import os
import re
from collections import Counter
from pathlib import Path

from .words import words

TEXT = {'.md', '.markdown', '.txt', '.org', '.rst', '.csv', '.vcf'}
SKIP = {'node_modules', '__pycache__', 'venv'}
BIG = 5_000_000
# ----- six words in a row are hardly ever the same by chance
RUN = 6
MOST_WORDS = 5
SHORTEST = 3
# ----- what stands in so many notes is a template, not somebody's life
TEMPLATE = 3
# ----- a title such as "Tools" is also written small, a name is not
MOSTLY = 0.2

FRONT = re.compile(r'\A---\n(.*?)\n---\n', re.S)
ALIASES = re.compile(r'^aliases:[ \t]*(\[.*\]|(?:\n[ \t]*- .*)+)', re.M)
LINK = re.compile(r'\[\[([^\]|#\n]+)')
CONTACT = re.compile(r'^FN[^:\n]*:(.+)$', re.M)


class Private:
    """The names and sentences that should not be found in public."""

    def __init__(self) -> None:
        self.names: dict[str, str] = {}
        self.sure: set[str] = set()
        self.runs: dict[int, str] = {}
        self.files = 0

    def add_name(self, name: str, sure: bool = False) -> None:
        """Remember a name, however it is spelled or joined."""
        parts = words(name)
        key = ''.join(parts)
        if not 0 < len(parts) <= MOST_WORDS or key.isdigit():
            return
        if len(key) < SHORTEST and key.isascii() and not sure:
            return
        if re.fullmatch(r'\d{4}-\d{2}(-\d{2})?', name.strip()):
            return
        self.names.setdefault(key, name.strip())
        if sure or len(parts) > 1:
            self.sure.add(key)

    def learn(self, folder: Path) -> None:
        """Read every note, contact and file name below a folder."""
        small: Counter = Counter()
        large: Counter = Counter()
        often: Counter = Counter()
        folders = set()
        for path in walk(folder):
            self.add_name(path.stem)
            folders.add(path.parent.name)
            if path.suffix.lower() not in TEXT:
                continue
            text = read(path)
            self.files += 1
            for name in names_in(text):
                self.add_name(name)
            where = path.relative_to(folder).as_posix()
            for run in set(runs(sentence(text))):
                often[run] += 1
                self.runs.setdefault(run, where)
            for word in re.findall(r'[^\W\d_]+', text):
                (small if word.islower() else large)[word.lower()] += 1
        for run, notes in often.items():
            if notes >= TEMPLATE:
                self.runs.pop(run, None)
        # ----- one word is only sure when it is nearly always a name
        for key in self.names:
            low, high = small[key], large[key]
            if high and low <= MOSTLY * (low + high):
                self.sure.add(key)
        # ----- a folder is more often a heading, such as "People"
        for name in folders:
            self.add_name(name)


def walk(folder: Path) -> list[Path]:
    """Every file below a folder, without hidden and generated ones."""
    found = []
    for home, folders, files in os.walk(folder):
        folders[:] = [name for name in folders
                      if name not in SKIP and not name.startswith('.')]
        found += [Path(home, name) for name in files
                  if not name.startswith('.')]
    return found


def read(path: Path) -> str:
    """The text of a file, or nothing when it is huge or locked."""
    try:
        if path.stat().st_size > BIG:
            return ''
        return path.read_text(encoding='utf-8', errors='ignore')
    except OSError:
        return ''


def names_in(text: str) -> list[str]:
    """Aliases, links between notes, and the people in a contacts file."""
    found = LINK.findall(text) + CONTACT.findall(text)
    front = FRONT.match(text)
    for block in ALIASES.findall(front[1] + '\n' if front else ''):
        parts = block.strip('[]').split(',' if block[0] == '[' else '\n')
        found += [part.strip().removeprefix('- ').strip(' "\'')
                  for part in parts]
    return [name for name in found if name.strip()]


def runs(parts: list[str]) -> list[int]:
    """One number for every six words in a row."""
    return [hash(tuple(parts[i:i + RUN]))
            for i in range(len(parts) - RUN + 1)]


def sentence(text: str) -> list[str]:
    """The words of a text, without dates and other numbers."""
    return [word for word in words(text) if not word.isdigit()]
