"""Finds photos that carry the place where they were taken."""
import struct

START = b'Exif\0\0'
ORDERS = {b'II': '<', b'MM': '>'}
GPS = 0x8825
LATITUDE = 2


def tags(data: bytes, order: str, at: int) -> dict[int, int]:
    """The entries of one list inside a photo: number and value."""
    count, = struct.unpack_from(f'{order}H', data, at)
    found = {}
    for i in range(count):
        tag, _, _, value = struct.unpack_from(f'{order}HHII', data,
                                              at + 2 + 12 * i)
        found[tag] = value
    return found


def says_where(photo: bytes) -> bool:
    """True when a photo knows where it was taken."""
    start = photo.find(START)
    if start < 0:
        return False
    data = photo[start + len(START):]
    order = ORDERS.get(data[:2])
    if not order:
        return False
    try:
        first, = struct.unpack_from(f'{order}I', data, 4)
        place = tags(data, order, first).get(GPS)
        return place is not None and LATITUDE in tags(data, order, place)
    except struct.error:
        # ----- cut short or damaged, so there is nothing to read
        return False
