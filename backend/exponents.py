"""Restore exponents that were lost when LeetCode's HTML became plain text.

LeetCode writes 10^4 as 10<sup>4</sup>. Both the problems dataset and the page text the
extension reads drop the tag, leaving "104". The prompts tell the model to trust these
bounds, so an O(n^2) solution on n <= 10^5 was being judged against n <= 105.
"""

import re

# Only the powers LeetCode actually uses as bounds. Checked against every constraint in the
# dataset: 101, 200, 250, 255, 256, 1000, 1024 and years like 2100 are real numbers there.
_POWER = (
    r'(?<![\w.,^])'
    r'(?:(10)([2-9]|1[0-8]|22|100)|(2)(10|12|14|16|20|28|30|31|53|63))'
    r'(?![\d^]|[.,]\d)'
)
_POWER_RE = re.compile(_POWER)
_TOLERANCE_RE = re.compile(r'(?<![\w.,^])10-([4-9])(?!\d)')

# Prose also holds example values, where 105 can really mean 105, so there a number is only
# touched when the words before it make it a bound.
_PROSE_RE = re.compile(
    r'(?:modulo\s*\(?|exceed(?:ing|s)?\s+|(?:less|greater|more)\s+than\s+(?:or\s+equal\s+to\s+)?|within\s+)'
    r'[-\u2212]?(?:\d+\s*\*\s*)?' + _POWER
)
_RANGE_RE = re.compile(r'range:?\s*(?:of\s*)?\[[^\]\n]{1,40}\]')
_CONSTRAINTS_RE = re.compile(r'^\s*Constraints:?', re.M)


def _power(match):
    base, exp = (g for g in match.groups() if g)
    return f'{base}^{exp}'


def restore_constraint(text):
    """For one line of a problem's constraints."""
    return _TOLERANCE_RE.sub(r'10^-\1', _POWER_RE.sub(_power, text))


def restore_description(text):
    """For a whole description: strict in prose, permissive under "Constraints:"."""
    if not isinstance(text, str):
        return text
    heading = None
    for heading in _CONSTRAINTS_RE.finditer(text):
        pass
    split = heading.start() if heading else len(text)
    prose = _PROSE_RE.sub(lambda m: _POWER_RE.sub(_power, m.group()), text[:split])
    prose = _RANGE_RE.sub(lambda m: _POWER_RE.sub(_power, m.group()), prose)
    return prose + restore_constraint(text[split:])
