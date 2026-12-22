"""Things that are personal whatever your notes say: addresses and paths."""
import ipaddress
import re
from collections.abc import Iterator

EMAIL = re.compile(r'(?<![\w.+/:-])[\w.+-]{1,64}@[\w-]{1,63}'
                   r'(?:\.[\w-]{1,63}){0,4}\.[A-Za-z]{2,24}(?![\w-])')
# ----- made for examples, for robots, or not an address at all
NOBODY = re.compile(
    r'noreply|no-reply|^git@|^.@|@.\.|@your|@company\.'
    r'|[@.](?:example|test|invalid|localhost)$'
    r'|[@.]example\.\w+$|\.(?:png|jpe?g|gif|svg|webp|js|ts|css|json|md|py)$',
    re.I)
HOME = re.compile(r'(?:[A-Za-z]:)?[\\/]{1,2}(?:Users|home)[\\/]{1,2}'
                  r'([A-Za-z][\w.-]{0,40})')
ANYONE = {'you', 'your', 'yourname', 'name', 'me', 'user', 'username',
          'runner', 'public', 'shared', 'default', 'node', 'ubuntu', 'app'}
PHONE = re.compile(r'(?<![\w.+-])(?:\+[1-9]\d{0,2}[ -]?(?:\(?\d{1,5}\)?[ -]?)'
                   r'{1,4}\d{2,5}|\(\d{3}\) ?\d{3}-\d{4}|[6-9]\d{4} \d{5})'
                   r'(?![\w-]|\.\d)')
DIGITS = range(8, 16)
# ----- 90000 00001 and 98765 43210 belong to nobody
MADE_UP = re.compile(r'(\d)\1{3}|9876543210|5550\d')
# ----- "==12.9.2.10" is a version, and so is nearly everything in ".0"
ADDRESS = re.compile(r'(?<![\d.v=~-])\d{1,3}(?:\.\d{1,3}){3}(?![\d.-])')
WELL_KNOWN = {'8.8.8.8', '8.8.4.4', '1.1.1.1', '1.0.0.1', '1.2.3.4'}
# ----- where Tailscale and some providers put your own computers
YOURS = ipaddress.ip_network('100.64.0.0/10')
KEY = re.compile(r'\bsk-(?:ant-|proj-)?[\w-]{24,}|\bgh[pousr]_\w{30,}'
                 r'|\bgithub_pat_\w{30,}|\bAIza[\w-]{30,}|\bAKIA[A-Z0-9]{16}\b'
                 r'|\bxox[abprs]-[\w-]{20,}'
                 r'|BEGIN [A-Z ]{0,20}PRIVATE KEY-----[\\\s\w+/=]{99}')


def signs(text: str) -> Iterator[tuple[str, str]]:
    """What kind of thing was found, and the thing itself."""
    for match in EMAIL.finditer(text):
        if not NOBODY.search(match[0]):
            yield 'e-mail address', match[0]
    for match in HOME.finditer(text):
        if match[1].lower() not in ANYONE:
            yield 'folder with a user name', match[0]
    for match in PHONE.finditer(text):
        digits = re.sub(r'\D', '', match[0])
        if len(digits) in DIGITS and not MADE_UP.search(digits):
            yield 'phone number', match[0].strip()
    for match in ADDRESS.finditer(text):
        if is_yours(match[0]):
            yield 'address of a computer', match[0]
    for match in KEY.finditer(text):
        # ----- never print a key, not even on your own screen
        yield 'key', f'{match[0][:8]}...'


def is_yours(address: str) -> bool:
    """True for an address that leads to one particular computer."""
    try:
        found = ipaddress.ip_address(address)
    except ValueError:
        return False
    known = address in WELL_KNOWN or address.endswith('.0')
    return not known and (found.is_global or found in YOURS)
