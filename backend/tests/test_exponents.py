"""Exponent repair in constraints and descriptions, plus the hint prompt's reveal rules.

Run from anywhere:  python backend/tests/test_exponents.py
No AWS credentials or network needed.
"""
import os, sys, types

os.environ.setdefault('AWS_DEFAULT_REGION', 'us-east-1')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_rc = types.ModuleType('runtime_client')
_rc.post_invocation_result = lambda *a, **k: None
sys.modules.setdefault('runtime_client', _rc)

import lambda_function as L
from exponents import restore_constraint as C, restore_description as D

results = []


def check(name, got, want=True):
    ok = got == want
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + ('' if ok else f"\n        got={got!r} want={want!r}"))


for before, after in [
    ('2 <= nums.length <= 104', '2 <= nums.length <= 10^4'),
    ('-109 <= nums[i] <= 109', '-10^9 <= nums[i] <= 10^9'),
    ('1 <= n <= 5 * 104', '1 <= n <= 5 * 10^4'),
    ('-231 <= x <= 231 - 1', '-2^31 <= x <= 2^31 - 1'),
    ('1 <= k <= 1012', '1 <= k <= 10^12'),
    ('in the range [0, 104].', 'in the range [0, 10^4].'),
    ('Answers within 10-5 of the actual value', 'Answers within 10^-5 of the actual value'),
    ('1 <= n <= 10^5', '1 <= n <= 10^5'),
]:
    check(f'constraint: {before}', C(before), after)
    check(f'constraint repaired once only: {before}', C(C(before)), after)
for same in ('1 <= n <= 100', '1 <= n <= 1000', '0 <= x <= 255', '1 <= k <= 1024', '1 <= m <= 250',
             '1 <= n <= 200', 'between the years 1971 and 2100.', '1 <= n <= 10,000', '1 <= days[i] <= 365'):
    check(f'constraint untouched: {same}', C(same), same)

desc = ('Return it modulo 109 + 7.\nExample 1:\nInput: nums = [105, 104], k = 103\nOutput: 109\n'
        'Constraints:\n1 <= nums.length <= 105')
check('description: bounds repaired, example values kept', D(desc),
      'Return it modulo 10^9 + 7.\nExample 1:\nInput: nums = [105, 104], k = 103\nOutput: 109\n'
      'Constraints:\n1 <= nums.length <= 10^5')
check('description: 32-bit range', D('the range [-231, 231 - 1], then'), 'the range [-2^31, 2^31 - 1], then')
check('description: missing', D(None), None)


def prompt(mode, cm='learn', level=1):
    return L.build_prompt_for_mode(mode, {
        'problem': {'description': 'Constraints:\n1 <= n <= 105'}, 'code': 'x = 104', 'language': 'Python',
        'coachingMode': cm, 'hintLevel': level, 'problemContext': {'constraints': ['1 <= m <= 104']}})[0]


for mode in ('hint', 'analyze', 'optimize', 'chat'):
    p = prompt(mode)
    check(f'{mode}: description repaired, code untouched', '1 <= n <= 10^5' in p and 'x = 104' in p)
check('analyze: constraints repaired', '1 <= m <= 10^4' in prompt('analyze'))

# Naming the technique: allowed only in Learn from level 2 up.
for cm in ('learn', 'practice', 'interview'):
    for level in (1, 2, 3):
        p = prompt('hint', cm, level)
        check(f'hint {cm}/{level}: may name the technique', 'Name the data structure' in p or 'Name the exact structure' in p, cm == 'learn' and level > 1)
        if cm == 'practice':
            check(f'hint {cm}/{level}: told never to name it', 'Never name a data structure or algorithm, at any level' in p)

print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
