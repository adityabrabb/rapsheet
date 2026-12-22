"""A made-up person publishes a made-up project, and forgets a few things."""
import io
import struct
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from rapsheet import cli
from rapsheet.check import Check
from rapsheet.photos import says_where
from rapsheet.private import Private
from rapsheet.repo import Repo
from rapsheet.signs import signs
from rapsheet.words import words

MAIL = 'mira@miras-own-kites' + '.in'
SECRET = 'Soak the spars overnight and rub them with linseed oil twice'


def photo(place: bool) -> bytes:
    """The smallest photo that knows, or does not know, where it is."""
    first = struct.pack('<HHHIII', 1, 0x8825 if place else 0x0112, 4, 1,
                        26, 0)
    gps = struct.pack('<HHHIII', 1, 2, 5, 3, 0, 0)
    return (b'\xff\xd8\xff\xe1\0\0Exif\0\0II*\0' + struct.pack('<I', 8)
            + first + gps)


class Life(unittest.TestCase):
    """Runs against a real repository and a real folder of notes."""

    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        root = Path(cls.temp.name)
        cls.notes, cls.repo = root / 'notes', root / 'kites'
        cls.write(cls.notes / 'People/Rohan Mehta.md',
                  '---\naliases:\n  - Ronu\n---\nRonu sells nylon. Ask Ronu.')
        cls.write(cls.notes / 'Diary/Spring.md', f'{SECRET}. [[Asha Rao|A]]')
        cls.write(cls.notes / 'Tools.md', 'My tools. All tools, any tools.')
        cls.write(cls.notes / 'friends.vcf', 'BEGIN:VCARD\nFN:Dev Solanki\n')
        for day in range(3):
            cls.write(cls.notes / f'Diary/2026-05-0{day + 1}.md',
                      'What did I do today and what is still open?')
        cls.repo.mkdir()
        cls.git('init', '--quiet')
        cls.write(cls.repo / 'README.md', 'Thanks to rohan_mehta for all.')
        cls.write(cls.repo / 'tips.md', f'Tip: {SECRET.lower()}!')
        (cls.repo / 'kite.jpg').write_bytes(photo(True))
        cls.commit('First kites')
        cls.write(cls.repo / 'README.md', 'Thanks to everybody. No tools.')
        cls.write(cls.repo / 'open.md',
                  'What did I do today and what is still open?')
        cls.commit('Hide the name, says DevSolanki')
        cls.write(cls.repo / 'draft.md', 'Call Ronu at +44 20 7946 0123')

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    @staticmethod
    def write(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')

    @classmethod
    def git(cls, *args):
        subprocess.run(['git', '-C', str(cls.repo), '-c', 'user.name=Mira',
                        '-c', f'user.email={MAIL}', *args], check=True,
                       capture_output=True)

    @classmethod
    def commit(cls, message):
        cls.git('add', '.')
        cls.git('commit', '--quiet', '-m', message)

    def check(self, *allow):
        """All findings, by what they are."""
        private = Private()
        private.learn(self.notes)
        check = Check(private, allow)
        check.repo(Repo(self.repo))
        return {found.what: found for found in check.found.values()}

    def test_finds_a_name_that_only_an_old_version_has(self):
        found = self.check()['Rohan Mehta']
        self.assertEqual(found.places, {'README.md': 'only in an old version'})
        self.assertTrue(found.sure)

    def test_finds_people_in_messages_drafts_links_and_contacts(self):
        found = self.check()
        self.assertEqual(list(found['Dev Solanki'].places), ['commit messages'])
        self.assertEqual(found['Ronu'].places,
                         {'draft.md': 'not committed yet'})
        self.assertIn('+44 20 7946 0123', found)

    def test_finds_a_sentence_from_the_diary(self):
        found = [f for f in self.check().values() if 'words' in f.kind]
        self.assertEqual(len(found), 1, 'a template is nobody\'s secret')
        self.assertIn('soak the spars overnight', found[0].what)
        self.assertEqual(found[0].note, 'Diary/Spring.md')

    def test_finds_the_address_on_the_commits_and_the_photo(self):
        found = self.check()
        self.assertEqual(list(found[MAIL].places), ['2 of 2 commits'])
        self.assertIn('kite.jpg', found)

    def test_an_ordinary_word_is_only_a_maybe(self):
        self.assertFalse(self.check()['Tools'].sure)

    def test_what_is_allowed_is_not_reported(self):
        found = self.check('Rohan Mehta', 'ronu', MAIL)
        for word in ('Rohan Mehta', 'Ronu', MAIL):
            self.assertNotIn(word, found)

    def test_the_command_says_so_and_ends_with_one(self):
        out = io.StringIO()
        args = ['rapsheet', str(self.repo), '--private', str(self.notes)]
        with mock.patch.object(sys, 'argv', args), redirect_stdout(out):
            out.reconfigure = lambda **_: None
            self.assertEqual(cli.main(), 1)
        self.assertIn('README.md (only in an old version)', out.getvalue())
        self.assertIn('Maybe nothing, only words you also use: Tools',
                      out.getvalue())


class Unusual(unittest.TestCase):
    """Repositories and files that are not what one expects."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        subprocess.run(['git', 'init', '--quiet', temp.name], check=True)

    def places(self):
        """Where the name of a friend turns up."""
        private = Private()
        private.add_name('Rohan Mehta', sure=True)
        check = Check(private, ())
        check.repo(Repo(self.folder))
        return [place for found in check.found.values()
                for place in found.places]

    def test_a_repository_without_commits(self):
        self.assertEqual(self.places(), [])
        Life.write(self.folder / 'plan.md', 'Ask Rohan Mehta')
        self.assertEqual(self.places(), ['plan.md'])

    def test_text_that_powershell_wrote(self):
        for name, code in (('a.txt', 'utf-16-le'), ('b.txt', 'utf-16-be')):
            (self.folder / name).write_bytes(
                '\ufeffAsk Rohan Mehta'.encode(code))
        self.assertEqual(self.places(), ['a.txt', 'b.txt'])


class Signs(unittest.TestCase):
    """Patterns, without a repository."""

    def test_finds_what_is_personal(self):
        for text, kind in {
                f'write to {MAIL}': 'e-mail address',
                r'at C:\Users\mira\kites': 'folder with a user name',
                '"/home/mira/kites"': 'folder with a user name',
                'call +44 20 7946 0958 now': 'phone number',
                'ssh mira@100.98.7.6': 'address of a computer',
                'token gh' + 'p_' + 'a1' * 18: 'key',
                '-----BEGIN ' + 'PRIVATE KEY-----\n' + 'aB3+' * 30: 'key',
                }.items():
            self.assertIn(kind, [found for found, _ in signs(text)], text)

    def test_leaves_the_rest_alone(self):
        for text in ('npm i kite@1.2.3', 'logo@2x.png', 'git@github.com:a/b',
                     'mira@users.noreply.github.com', 'mira@example.com',
                     '/home/user/kites', '127.0.0.1 and 192.168.1.4',
                     'version 1.2.3.4', 'id 1766412345678', '2026-12-22',
                     'blas==12.9.2.10', '"6.1.0.0"', 'a@b.in',
                     '+91 98765 43210', '+91 90000 00001',
                     '-----BEGIN ' + 'PRIVATE KEY-----\\nsecret\\n-----END'):
            self.assertEqual(list(signs(text)), [], text)

    def test_a_key_is_never_printed_whole(self):
        key = 'gh' + 'p_' + 'a1' * 18
        self.assertNotIn(key, str(list(signs(key))))

    def test_photos(self):
        self.assertTrue(says_where(photo(True)))
        self.assertFalse(says_where(photo(False)))
        self.assertFalse(says_where(photo(True)[:30]))
        self.assertFalse(says_where(b'not a photo'))

    def test_words_of_every_script(self):
        self.assertEqual(words('Kite_Shop, दिमाग़!'), ['kite', 'shop', 'दिमाग़'])


if __name__ == '__main__':
    unittest.main()
