"""A small NBT writer: just enough to write Minecraft chunks and level.dat.

Values are tagged by Python type: dict -> compound, str -> string, and the wrappers below for numbers and lists."""
import struct


class Byte(int): pass
class Short(int): pass
class Int(int): pass
class Long(int): pass
class Double(float): pass


class List(list):
    def __init__(self, tag, items=()):
        super().__init__(items)
        self.tag = tag


class LongArray(bytes):
    """Big-endian packed longs, already serialised."""
    def __new__(cls, raw, count):
        o = super().__new__(cls, raw)
        o.count = count
        return o


TAG = {Byte: 1, Short: 2, Int: 3, Long: 4, Double: 6, str: 8, List: 9, dict: 10, LongArray: 12}


def _tag(v):
    for t, n in TAG.items():
        if type(v) is t:
            return n
    raise TypeError(f'no NBT tag for {type(v).__name__}: {v!r}')


def _str(s):
    b = s.encode('utf-8')
    return struct.pack('>H', len(b)) + b


def _payload(v, out):
    t = type(v)
    if t is Byte: out.append(struct.pack('>b', v))
    elif t is Short: out.append(struct.pack('>h', v))
    elif t is Int: out.append(struct.pack('>i', v))
    elif t is Long: out.append(struct.pack('>q', v))
    elif t is Double: out.append(struct.pack('>d', v))
    elif t is str: out.append(_str(v))
    elif t is List:
        out.append(struct.pack('>bi', v.tag if v else 0, len(v)))
        for item in v: _payload(item, out)
    elif t is dict:
        for k, item in v.items():
            out.append(struct.pack('>b', _tag(item))); out.append(_str(k)); _payload(item, out)
        out.append(b'\x00')
    elif t is LongArray:
        out.append(struct.pack('>i', v.count)); out.append(bytes(v))
    else:
        raise TypeError(t)


def dumps(root, name=''):
    out = [b'\x0a', _str(name)]
    _payload(root, out)
    return b''.join(out)
