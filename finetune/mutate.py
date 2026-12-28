"""Plant one small, realistic bug in a correct solution.

Each edit replaces one piece of source text, so formatting and everything else stay as written.
Whether an edit is really a bug is decided by running it: many are harmless and get thrown away.
"""
import ast

FLIP = {ast.Lt: ('<', '<='), ast.LtE: ('<=', '<'), ast.Gt: ('>', '>='), ast.GtE: ('>=', '>')}


class _Source:
    def __init__(self, code):
        self.code, self.starts, at = code, [], 0
        for line in code.split('\n'):
            self.starts.append(at)
            at += len(line) + 1
        self.lines = code.split('\n')

    def at(self, line, col):
        # ast columns count UTF-8 bytes.
        return self.starts[line - 1] + len(self.lines[line - 1].encode()[:col].decode())

    def span(self, node):
        return self.at(node.lineno, node.col_offset), self.at(node.end_lineno, node.end_col_offset)

    def text(self, node):
        a, b = self.span(node)
        return self.code[a:b]


def _is_int(node, *values):
    return isinstance(node, ast.Constant) and type(node.value) is int and (not values or node.value in values)


def _is_inf(node):
    text = ast.unparse(node)
    return text.lstrip('-') in ("float('inf')", 'math.inf')


def mutants(code):
    """[{'category', 'what', 'code'}], each differing from the original in one place."""
    src, tree, out = _Source(code), ast.parse(code), []
    parents = {c: p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}

    def add(category, a, b, new, what):
        changed = code[:a] + new + code[b:]
        if changed != code:
            out.append({'category': category, 'what': what, 'code': changed})

    def swap(category, node, new, why, around=None):
        a, b = src.span(node)
        around = around or node
        x, y = src.span(around)
        before, after = code[x:y], code[x:a] + new + code[b:y]
        add(category, a, b, new, f'`{after}` should be `{before}`: {why}')

    def in_loop(node):
        while node in parents:
            node = parents[node]
            if isinstance(node, (ast.For, ast.While)):
                return True
            if isinstance(node, ast.FunctionDef):
                return False
        return False

    for node in ast.walk(tree):
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in FLIP:
            old, new = FLIP[type(node.ops[0])]
            left, right = src.text(node.left), src.text(node.comparators[0])
            a, b = src.span(node)
            gap = code[src.span(node.left)[1]:src.span(node.comparators[0])[0]]
            if gap.count(old) == 1:
                at = src.span(node.left)[1] + gap.index(old)
                why = ('the equal case is handled the wrong way')
                add('wrong condition', at, at + len(old), new,
                    f'`{code[a:at]}{new}{code[at + len(old):b]}` should be `{code[a:b]}`: {why}')
        elif isinstance(node, ast.BoolOp) and len(node.values) == 2:
            old, new = ('and', 'or') if isinstance(node.op, ast.And) else ('or', 'and')
            a, b = src.span(node.values[0])[1], src.span(node.values[1])[0]
            if code[a:b].strip() == old:
                x, y = src.span(node)
                add('wrong condition', a, b, f' {new} ',
                    f'`{code[x:a]} {new} {code[b:y]}` should be `{code[x:y]}`: '
                    + ('either half alone is not enough' if old == 'and' else 'one half alone is enough'))
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in ('max', 'min'):
                other = 'min' if node.func.id == 'max' else 'max'
                swap('wrong condition', node.func, other, f'it keeps the {other}imum where the {node.func.id}imum is needed',
                     node)
            elif node.func.id == 'range' and node.args and not any(isinstance(a, ast.Starred) for a in node.args):
                end = node.args[0] if len(node.args) == 1 else node.args[1]
                text = src.text(end)
                down = len(node.args) == 3 and ast.unparse(node.args[2]).startswith('-')
                if _is_int(end) or ast.unparse(end) == '-1':
                    if down:
                        swap('off-by-one', end, str(ast.literal_eval(end) + 1), 'the loop stops one step early', node)
                else:
                    if isinstance(end, (ast.Name, ast.Call, ast.Attribute, ast.Subscript)):
                        swap('off-by-one', end, f'{text} - 1', 'the loop stops one step early', node)
                    if isinstance(end, ast.BinOp) and _is_int(end.right, 1):
                        swap('off-by-one', end, src.text(end.left),
                             'the loop runs one step ' + ('short' if isinstance(end.op, ast.Add) else 'too many'), node)
        elif isinstance(node, ast.BinOp) and _is_int(node.right, 1) and isinstance(node.op, (ast.Add, ast.Sub)):
            parent = parents.get(node)
            is_range = isinstance(parent, ast.Call) and getattr(parent.func, 'id', '') == 'range'
            if not is_range and isinstance(node.left, (ast.Name, ast.BinOp, ast.Call, ast.Attribute, ast.Subscript)):
                swap('off-by-one', node, src.text(node.left), f'the value is off by one without the '
                     f'`{"+" if isinstance(node.op, ast.Add) else "-"} 1`', _statement_part(node, parents))
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
                and not in_loop(node):
            name = node.targets[0].id
            if _is_int(node.value, 0, 1):
                swap('bad initial value', node.value, str(1 - node.value.value), f'`{name}` starts at the wrong value', node)
            elif _is_inf(node.value):
                swap('bad initial value', node.value, '0', f'starting `{name}` at 0 can beat every real candidate', node)
        elif isinstance(node, ast.Return) and node.value is not None:
            if isinstance(node.value, ast.IfExp):
                swap('wrong return value', node.value, src.text(node.value.body),
                     f'the case where `{src.text(node.value.test)}` is false is not handled', node)
            elif _is_int(node.value) or ast.unparse(node.value) == '-1':
                if ast.unparse(node.value) in ('-1', '0'):
                    swap('wrong return value', node.value, '0' if ast.unparse(node.value) == '-1' else '-1',
                         'this case has a different required answer', node)
            elif isinstance(node.value, ast.UnaryOp) and isinstance(node.value.op, ast.Not):
                swap('wrong return value', node.value, src.text(node.value.operand), 'the result is reversed', node)
        elif isinstance(node, ast.If) and not node.orelse and len(node.body) == 1 and \
                isinstance(node.body[0], (ast.Return, ast.Continue, ast.Break)):
            siblings = getattr(parents.get(node), 'body', [])
            # Deleting a check that returns a computed answer removes the algorithm, not an edge case.
            exit_ = node.body[0]
            plain = not isinstance(exit_, ast.Return) or exit_.value is None or not any(
                isinstance(x, (ast.Name, ast.Call)) for x in ast.walk(exit_.value))
            if len(siblings) > 1 and node in siblings and plain:
                a, b = src.at(node.lineno, 0), src.span(node)[1]
                action = src.text(node.body[0])
                add('missed edge case', a, min(b + 1, len(code)), '',
                    f'the check `if {src.text(node.test)}: {action}` is missing')
        elif isinstance(node, ast.AugAssign) and isinstance(node.op, ast.Add) and in_loop(node):
            target, value = src.text(node.target), src.text(node.value)
            swap('wrong update', node, f'{target} = {value}',
                 f'it overwrites `{target}` instead of adding to it')
        if isinstance(node, (ast.For, ast.While, ast.If)) and (in_loop(node) or not isinstance(node, ast.If)):
            for one, two in zip(node.body, node.body[1:]):
                simple = (ast.Assign, ast.AugAssign, ast.Expr)
                if isinstance(one, simple) and isinstance(two, simple + (ast.If,)) and _related(one, two) \
                        and two.end_lineno - two.lineno < 3:  # nobody misplaces a line by a whole block
                    (a, b), (c, d) = src.span(one), src.span(two)
                    first, second = code[a:b], code[c:d]
                    head = second.split('\n')[0]
                    add('wrong update order', a, d, second + code[b:c] + first,
                        f'`{first}` must run before `{head}`, but runs after it')
    seen, unique = {code}, []
    for m in out:
        if m['code'] not in seen and _compiles(m['code']):
            seen.add(m['code'])
            unique.append(m)
    return unique


def _statement_part(node, parents):
    """The smallest piece of code worth quoting around an expression."""
    while node in parents and not isinstance(parents[node], (ast.stmt, ast.comprehension)):
        node = parents[node]
    parent = parents.get(node)
    return parent if isinstance(parent, (ast.Assign, ast.AugAssign, ast.Return, ast.Expr)) else node


def _related(one, two):
    """Whether the first statement changes something the second one reads."""
    def names(n, ctx):
        return {x.id for x in ast.walk(n) if isinstance(x, ast.Name) and isinstance(x.ctx, ctx)}
    changed = names(one, ast.Store)
    for x in ast.walk(one):
        if isinstance(x, (ast.Subscript, ast.Attribute)) and isinstance(x.ctx, ast.Store):
            changed |= names(x.value, ast.Load)
        if isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute):
            changed |= names(x.func.value, ast.Load)
    return bool(changed & names(two, ast.Load))


def _compiles(code):
    try:
        compile(code, '<mutant>', 'exec')
        return True
    except SyntaxError:
        return False


def choose(candidates, verdicts, count, used):
    """Pick bugs a test really catches, favouring categories picked least so far (`used`, updated)."""
    real = [{**m, **v} for m, v in zip(candidates, verdicts) if v and v['failRate'] >= .02]
    # A crash or endless loop on every input is too obvious to be worth coaching.
    subtle = [m for m in real if not (m['failRate'] > .95 and m['submission']['status'] != 'Wrong Answer')]
    picked = []
    while subtle and len(picked) < count:
        best = min(subtle, key=lambda m: (m['category'] in {p['category'] for p in picked}, used[m['category']],
                                          abs(m['failRate'] - .4), m['code']))
        subtle.remove(best)
        picked.append(best)
        used[best['category']] += 1
    return picked
