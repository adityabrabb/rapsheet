"""The command line."""
import argparse
import getpass
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .check import Check, Finding
from .private import Private
from .repo import QUIET, Repo

FOUND, WRONG = 1, 2
PLACES = 4
ORDINARY = {'user', 'admin', 'root', 'runner', 'owner', 'home', 'ubuntu'}
SHORT = re.compile(r'^[\w.-]+/[\w.-]+$')


def options() -> argparse.ArgumentParser:
    """What can be said on the command line."""
    say = argparse.ArgumentParser(
        prog='rapsheet', fromfile_prefix_chars='@',
        description='Finds what a git repository gives away about you, in '
        'every version of every file. Nothing leaves your computer.')
    say.add_argument('repo', nargs='*', default=['.'],
                     help='a folder, an address, or owner/name on GitHub')
    say.add_argument('--private', action='append', default=[], type=Path,
                     metavar='FOLDER', help='your notes or contacts: names '
                     'and sentences from here should not be public')
    say.add_argument('--name', action='append', default=[],
                     help='one more name to look for')
    say.add_argument('--allow', action='append', default=[], metavar='WORD',
                     help='something that may be public')
    return say


def learn(folders: list[Path], names: list[str]) -> Private:
    """Everything that should stay private."""
    private = Private()
    for folder in folders:
        if not folder.is_dir():
            raise ValueError(f'there is no folder {folder}')
        private.learn(folder)
    login = getpass.getuser()
    for name in [*names, *([] if login.lower() in ORDINARY else [login])]:
        private.add_name(name, sure=True)
    return private


def fetch(address: str, folder: str) -> Path:
    """Get a repository as a stranger would, without your login."""
    if SHORT.match(address):
        address = f'https://github.com/{address}'
    done = subprocess.run(
        ['git', '-c', 'credential.helper=', 'clone', '--quiet', '--bare',
         '--', address, folder], capture_output=True, text=True, env=QUIET)
    if done.returncode:
        raise ValueError(f'cannot get {address}. Is it public?')
    return Path(folder)


def tell(finding: Finding) -> None:
    """Print one finding and where it is."""
    print(f'\n  {finding.kind}: {finding.what}')
    places = [f'{path} ({state})' if state else path
              for path, state in finding.places.items()
              if path != finding.what or state]
    more = len(places) - PLACES
    if places:
        print(f'      {", ".join(places[:PLACES])}'
              + (f' and {more} more' if more > 0 else ''))
    if finding.note:
        print(f'      in your notes: {finding.note}')


def report(title: str, check: Check) -> bool:
    """Print everything. True when something should not be public."""
    sure = [f for f in check.found.values() if f.sure]
    maybe = sorted({f.what for f in check.found.values() if not f.sure})
    print(f'\n{title}: {len(sure)} telling '
          f'{"thing" if len(sure) == 1 else "things"} in {check.files} files, '
          'old versions included')
    for finding in sorted(sure, key=lambda f: (f.kind != 'key', f.kind)):
        tell(finding)
    if maybe:
        print(f'\n  Maybe nothing, only words you also use: '
              f'{", ".join(maybe)}')
    if check.unread:
        print(f'\n  Too big to read: {", ".join(sorted(set(check.unread)))}')
    return bool(sure)


def look(address: str, private: Private, allow: list[str]) -> bool:
    """Check one repository, here or somewhere else."""
    check = Check(private, allow)
    if Path(address).exists():
        folder = Path(address).resolve()
        check.repo(Repo(folder))
        return report(folder.name, check)
    # ----- git marks its files read-only, which Windows will not delete
    folder = tempfile.mkdtemp(prefix='rapsheet-')
    try:
        check.repo(Repo(fetch(address, folder)))
        return report(address, check)
    finally:
        shutil.rmtree(folder, onerror=force)


def force(remove, path: str, _error: object) -> None:
    """Make a file writable, then delete it after all."""
    Path(path).chmod(0o700)
    remove(path)


def main() -> int:
    """Run the command. Returns the exit code."""
    sys.stdout.reconfigure(encoding='utf-8')
    said = options().parse_args()
    try:
        private = learn(said.private, said.name)
        found = [look(repo, private, said.allow) for repo in said.repo]
    except (ValueError, OSError) as error:
        print(f'rapsheet: {error}', file=sys.stderr)
        return WRONG
    return FOUND if any(found) else 0
