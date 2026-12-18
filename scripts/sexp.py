"""Minimal S-expression parser/serializer for KiCad files."""
import re

TOK = re.compile(r'\s*(?:(\()|(\))|("(?:[^"\\]|\\.)*")|([^\s()"]+))', re.S)

class Sym(str):
    """Unquoted atom."""

def parse(text):
    pos = 0
    stack = [[]]
    n = len(text)
    while pos < n:
        m = TOK.match(text, pos)
        if not m:
            if text[pos:].strip() == "":
                break
            raise ValueError("parse error at %d: %r" % (pos, text[pos:pos + 40]))
        pos = m.end()
        if m.group(1):
            stack.append([])
        elif m.group(2):
            lst = stack.pop()
            stack[-1].append(lst)
        elif m.group(3) is not None:
            s = m.group(3)[1:-1].replace('\\"', '"').replace("\\\\", "\\")
            stack[-1].append(s)
        else:
            stack[-1].append(Sym(m.group(4)))
    return stack[0]

def q(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'

def dump(x, ind=0):
    if isinstance(x, list):
        if not x:
            return "()"
        simple = all(not isinstance(e, list) for e in x)
        if simple:
            return "(" + " ".join(dump(e) for e in x) + ")"
        head = []
        rest = []
        for i, e in enumerate(x):
            if isinstance(e, list):
                rest = x[i:]
                break
            head.append(e)
        out = "(" + " ".join(dump(e) for e in head)
        for e in rest:
            out += "\n" + "\t" * (ind + 1) + dump(e, ind + 1)
        return out + "\n" + "\t" * ind + ")"
    if isinstance(x, Sym):
        return str(x)
    if isinstance(x, (int, float)):
        return fmt(x)
    return q(x)

def fmt(v):
    if isinstance(v, int):
        return str(v)
    s = ("%.4f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s

def find(lst, key):
    for e in lst:
        if isinstance(e, list) and e and e[0] == key:
            return e
    return None

def findall(lst, key):
    return [e for e in lst if isinstance(e, list) and e and e[0] == key]
