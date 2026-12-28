"""Check test inputs against a problem's own limits. A bug that only shows on input LeetCode would
never send isn't a bug. Standard library only: the sandbox mounts this file too."""
import re

NUM = r'-?\d+(?:\^\d+)?(?: \* 10\^\d+)?(?: - 1)?'


def _value(text):
    total = 1
    text, minus = (text[:-4], 1) if text.endswith(' - 1') else (text, 0)
    for part in text.split(' * '):
        sign = -1 if part.startswith('-') else 1
        base, _, exp = part.lstrip('-').partition('^')
        total *= sign * int(base) ** int(exp or 1)
    return total - minus


def _flat(v):
    for x in v:
        if isinstance(x, list):
            yield from _flat(x)
        else:
            yield x


def _values(expr, named):
    """What `nums.length`, `nums[i]`, `words[i].length` or `k` refers to in these arguments."""
    m = re.fullmatch(r'(\w+)((?:\[\w+\])*)(\.length)?', expr)
    if not m or m[1] not in named:
        return None
    items = [named[m[1]]]
    for _ in range(m[2].count('[')):
        if not all(isinstance(x, (list, str)) for x in items):
            return None
        items = [y for x in items for y in x]
    if m[3]:
        return [len(x) for x in items] if all(isinstance(x, (list, str)) for x in items) else None
    return items if all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in items) else None


def broken_limits(constraints, names, args):
    """The limits these arguments break. Sentences it can't read are skipped, not guessed at."""
    named, out = dict(zip(names, args)), []
    # "n == nums.length" lets a later "1 <= n <= 100" be checked.
    for c in constraints:
        m = re.fullmatch(r'(\w+) == (\S+?)\.?|(\S+) == (\w+)', c.strip())
        if m:
            name, expr = (m[1], m[2]) if m[1] else (m[4], m[3])
            vals = _values(expr, named)
            if vals and name not in named:
                named[name] = vals[0]
    for c in constraints:
        parts = re.split(r' (<=?) ', c.replace('\xa0', ' ').strip().rstrip('.'))
        if len(parts) < 3:
            continue
        for left, op, right in zip(parts[::2], parts[1::2], parts[2::2]):
            for a in left.split(', '):
                for b in right.split(', '):
                    lo = [_value(a)] if re.fullmatch(NUM, a) else _values(a, named)
                    hi = [_value(b)] if re.fullmatch(NUM, b) else _values(b, named)
                    if lo is None or hi is None or (len(lo) > 1 and len(hi) > 1):
                        continue
                    if any(x > y or (op == '<' and x == y) for x in lo for y in hi):
                        out.append(c)
    return sorted(set(out))
