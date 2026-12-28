"""Run LeetCode-style Python: convert the arguments, call the method, compare the answers.

Standard library only, because the sandbox container mounts this file and nothing else. It limits
steps but does not isolate anything: code we didn't write must go through sandbox.py.
"""
import bisect, collections, copy, functools, heapq, itertools, json, math, re, sys, typing

MAX_STEPS = 60_000


class ListNode:
    def __init__(self, val=0, next=None):
        self.val, self.next = val, next


class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val, self.left, self.right = val, left, right


class TooLong(Exception):
    pass


NAMESPACE = {**{n: getattr(typing, n) for n in ('List', 'Optional', 'Dict', 'Set', 'Tuple')},
             'ListNode': ListNode, 'TreeNode': TreeNode, 'heapq': heapq, 'bisect': bisect,
             'collections': collections, 'math': math, 'functools': functools, 'itertools': itertools,
             # LeetCode also imports these names directly.
             **{n: getattr(m, n) for m, names in (
                 (collections, 'defaultdict Counter deque OrderedDict'), (functools, 'cache lru_cache reduce cmp_to_key'),
                 (heapq, 'heappush heappop heapify heappushpop heapreplace nlargest nsmallest'),
                 (bisect, 'bisect_left bisect_right insort'), (math, 'inf gcd lcm sqrt isqrt ceil floor comb factorial log log2'),
                 (itertools, 'accumulate permutations combinations product groupby pairwise zip_longest chain'),
             ) for n in names.split()}}


def to_list_node(values):
    dummy = tail = ListNode()
    for v in values or []:
        tail.next = tail = ListNode(v)
    # Chained assignment runs left to right, so tail.next is set on the old tail first.
    return dummy.next


def to_tree(values):
    if not values:
        return None
    nodes = [None if v is None else TreeNode(v) for v in values]
    rest = iter(nodes[1:])
    for node in nodes:
        if node:
            node.left, node.right = next(rest, None), next(rest, None)
    return nodes[0]


def convert(value, annotation):
    if 'List[Optional[ListNode]]' in annotation:
        return [to_list_node(v) for v in value]
    if 'ListNode' in annotation:
        return to_list_node(value)
    if 'TreeNode' in annotation:
        return to_tree(value)
    return copy.deepcopy(value)


def plain(result):
    if isinstance(result, ListNode):
        out = []
        while result and len(out) < 100:
            out.append(result.val)
            result = result.next
        return out
    return result


def full_code(snippet, body):
    lines = body.split('\n')
    return snippet.rstrip() + '\n' + '\n'.join(' ' * 8 + l if l else l for l in lines)


def signature(snippet):
    name, params, returns = re.findall(r'def (\w+)\(self,?\s*(.*?)\)\s*->\s*(.*?):\s*$', snippet, re.M)[-1]
    depth, parts, cur = 0, [], ''
    for ch in params:
        depth += (ch == '[') - (ch == ']')
        if ch == ',' and depth == 0:
            parts.append(cur); cur = ''
        else:
            cur += ch
    parts.append(cur)
    return name, [tuple(x.strip() for x in p.split(':', 1)) for p in parts], returns


def run(code, problem, args, sig):
    """('ok', value), ('error', message) or ('timeout', None)."""
    name, params, returns = sig
    ns = dict(NAMESPACE)
    exec(compile(code, '<user>', 'exec'), ns)
    real = [convert(a, ann) for a, (_, ann) in zip(args, params)]
    steps = 0

    def tracer(frame, event, arg):
        nonlocal steps
        if frame.f_code.co_filename != '<user>':
            return None
        steps += 1
        if steps > MAX_STEPS:
            raise TooLong
        return tracer

    old = sys.gettrace()
    sys.settrace(tracer)
    try:
        result = getattr(ns['Solution'](), name)(*real)
    except TooLong:
        return 'timeout', None
    except Exception as e:
        return 'error', f'{type(e).__name__}: {e}'
    finally:
        sys.settrace(old)
    if problem['inplace']:
        return 'ok', real[0]
    if result is None and 'ListNode' in returns:
        result = []
    return 'ok', plain(result)


def same(problem, got, want):
    if got[0] != 'ok':
        return False
    a, b = got[1], want[1]
    if problem['norm']:
        try:
            a, b = problem['norm'](a), problem['norm'](b)
        except TypeError:
            return False
    # True == 1 in Python, but LeetCode would not accept one for the other.
    return a == b and isinstance(a, bool) == isinstance(b, bool)


def parse_examples(row, sig):
    names = [n for n, _ in sig[1]]
    out = []
    for ex in row['examples'] or []:
        m = re.search(r'Input:?\s*(.*?)\s*Output:?\s*(.*?)(?:\s*Explanation|\s*Constraints|\n\n|$)',
                      ex['example_text'], re.S)
        if not m:
            continue
        spans = [re.search(rf'(?<!\w){n}\s*=\s*', m[1]) for n in names]
        if not all(spans):
            continue
        ends = [s.start() for s in spans[1:]] + [len(m[1])]
        try:
            args = [json.loads(m[1][s.end():e].strip().rstrip(',')) for s, e in zip(spans, ends)]
            out.append((args, json.loads(m[2].strip())))
        except ValueError:
            continue
    return out


def show(v):
    return json.dumps(v, separators=(',', ':'))


def submission(sig, args, want, got):
    """A failed run as LeetCode would show it."""
    given = '\n'.join(f'{n} = {show(a)}' for (n, _), a in zip(sig[1], args))
    if got[0] == 'ok':
        return {'status': 'Wrong Answer', 'input': given, 'expected': show(want[1]), 'actual': show(got[1])}
    if got[0] == 'error':
        return {'status': 'Runtime Error', 'message': got[1]}
    return {'status': 'Time Limit Exceeded', 'input': given}
