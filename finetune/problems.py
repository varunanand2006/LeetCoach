"""The 60 held-out eval problems: a correct solution, two planted bugs each, and for most a
version that is correct but too slow. All code here is ours; the dataset's was stripped out.

Bodies omit the class and signature, which come from LeetCode's own starter code. Bugs are
(category, old text, new text, what is wrong), so a buggy version differs in one place only.
build_cases.py runs everything: a bug that no test catches is an error, not a test case.

Never train on these problems or on their VARIANTS.
"""

OFF, COND, INIT, EDGE, ORDER, RET = (
    'off-by-one', 'wrong condition', 'bad initial value', 'missed edge case', 'wrong update order',
    'wrong return value')

PROBLEMS = []


def P(slug, concepts, body, bugs, gen, slow=None, norm=None, inplace=False, variants=()):
    PROBLEMS.append(dict(slug=slug, concepts=concepts.split(', '), body=body.strip('\n'), bugs=bugs, gen=gen,
                         slow=(slow[0], slow[1].strip('\n')) if slow else None, norm=norm, inplace=inplace,
                         variants=list(variants)))


def ints(r, lo, hi, a, b):
    return [r.randint(a, b) for _ in range(r.randint(lo, hi))]


def word(r, lo, hi, letters='abc'):
    return ''.join(r.choice(letters) for _ in range(r.randint(lo, hi)))


def tree(r, n, a=-9, b=9):
    """Level-order list, None for a missing child."""
    out, slots, left = [r.randint(a, b)], 2, n - 1
    while left > 0 and slots:
        nxt = 0
        for _ in range(slots):
            if left > 0 and r.random() < .7:
                out.append(r.randint(a, b)); nxt += 2; left -= 1
            else:
                out.append(None)
        slots = nxt
    return out


def bst(r):
    """Half valid search trees, half with one value changed."""
    vals = sorted(r.sample(range(-20, 20), r.choice([3, 7])))
    out, level = [], [(0, len(vals))]
    while level:
        nxt = []
        for a, b in level:
            if a < b:
                m = (a + b) // 2
                out.append(vals[m]); nxt += [(a, m), (m + 1, b)]
        level = nxt
    if r.random() < .5:
        out[r.randrange(len(out))] = r.choice(vals)
    return out


def grid(r, choices, hi=4):
    m, n = r.randint(1, hi), r.randint(1, hi)
    return [[r.choice(choices) for _ in range(n)] for _ in range(m)]


def rotated(r):
    a = sorted(r.sample(range(-20, 20), r.randint(1, 8)))
    k = r.randrange(len(a))
    return a[k:] + a[:k]


def two_sum_args(r):
    while True:
        a, t = ints(r, 2, 6, -6, 6), r.randint(-8, 8)
        if sum(a[i] + a[j] == t for i in range(len(a)) for j in range(i)) == 1:
            return [a, t]


def majority_args(r):
    n = r.randint(1, 9)
    a = [3] * (n // 2 + 1) + [r.randint(1, 5) for _ in range(n - n // 2 - 1)]
    r.shuffle(a)
    return [a]


def single_args(r):
    a = r.sample(range(-9, 9), r.randint(1, 5))
    a = a + a[1:]
    r.shuffle(a)
    return [a]


def missing_args(r):
    n = r.randint(1, 8)
    a = r.sample(range(n + 1), n)
    return [a]


def bsearch_args(r):
    a = sorted(r.sample(range(-15, 15), r.randint(1, 8)))
    return [a, r.choice(a) if r.random() < .7 else r.randint(-15, 15)]


def rot_args(r):
    a = rotated(r)
    return [a, r.choice(a) if r.random() < .7 else r.randint(-20, 20)]


def topk_args(r):
    # Distinct frequencies, so the answer is unique.
    vals = r.sample(range(-9, 9), r.randint(1, 4))
    a = [v for i, v in enumerate(vals) for _ in range(i + 1)]
    r.shuffle(a)
    return [a, r.randint(1, len(vals))]


def koko_args(r):
    a = ints(r, 1, 5, 1, 30)
    return [a, r.randint(len(a), len(a) + 12)]


def course_args(r):
    n = r.randint(1, 5)
    e = [[a, b] for a in range(n) for b in range(n) if a != b and r.random() < .22]
    return [n, e]


def delay_args(r):
    n = r.randint(1, 5)
    e = [[a, b, r.randint(0, 9)] for a in range(1, n + 1) for b in range(1, n + 1) if a != b and r.random() < .5]
    return [e or [[1, 2, 1]], max(n, 2) if not e else n, r.randint(1, n)]


def ladder_args(r):
    words = sorted({word(r, 3, 3, 'abc') for _ in range(12)})
    return [word(r, 3, 3, 'abc') + '', words[0], words[1:] + ([words[0]] if r.random() < .8 else [])]


def ladder(r):
    while True:
        a = ladder_args(r)
        if a[0] != a[1] and a[2]:
            return a


def window_args(r):
    a = ints(r, 1, 9, -9, 9)
    return [a, r.randint(1, len(a))]


def split_args(r):
    a = ints(r, 1, 6, 0, 12)
    return [a, r.randint(1, len(a))]


def median_args(r):
    a, b = sorted(ints(r, 0, 5, -9, 9)), sorted(ints(r, 0, 5, -9, 9))
    return [a, b] if a or b else [[1], []]


def intervals_args(r):
    out = []
    for _ in range(r.randint(1, 5)):
        a = r.randint(0, 15)
        out.append([a, a + r.randint(0, 6)])
    return [out]


def kth_args(r):
    a = ints(r, 1, 8, -9, 9)
    return [a, r.randint(1, len(a))]


sort_all = lambda x: sorted(sorted(g) for g in x)

# --------------------------------------------------------------------------- Easy (15)

P('two-sum', 'hash map', '''
seen = {}
for i, num in enumerate(nums):
    if target - num in seen:
        return [seen[target - num], i]
    seen[num] = i
return []
''', [
    (ORDER, '    if target - num in seen:\n        return [seen[target - num], i]\n    seen[num] = i',
     '    seen[num] = i\n    if target - num in seen:\n        return [seen[target - num], i]',
     'num is stored before the lookup, so an element can be paired with itself'),
    (RET, 'return [seen[target - num], i]', 'return [target - num, i]',
     'returns the complement value where its index is required'),
], two_sum_args, ('O(n^2)', '''
for i in range(len(nums)):
    for j in range(i + 1, len(nums)):
        if nums[i] + nums[j] == target:
            return [i, j]
return []
'''), sorted, variants=['two-sum-ii-input-array-is-sorted', 'two-sum-iii-data-structure-design',
                        'two-sum-iv-input-is-a-bst', 'two-sum-less-than-k', '4sum', '4sum-ii'])

P('valid-parentheses', 'stack', '''
pairs = {')': '(', ']': '[', '}': '{'}
stack = []
for ch in s:
    if ch in pairs:
        if not stack or stack.pop() != pairs[ch]:
            return False
    else:
        stack.append(ch)
return not stack
''', [
    (EDGE, 'if not stack or stack.pop() != pairs[ch]:', 'if stack.pop() != pairs[ch]:',
     'pops from an empty stack when a closing bracket has no opener, which crashes'),
    (RET, 'return not stack', 'return True', 'ignores brackets that were opened and never closed'),
], lambda r: [word(r, 1, 6, '()[]')], ('O(n^2)', '''
while '()' in s or '[]' in s or '{}' in s:
    s = s.replace('()', '').replace('[]', '').replace('{}', '')
return s == ''
'''), variants=['generate-parentheses', 'valid-parenthesis-string', 'check-if-word-is-valid-after-substitutions'])

P('best-time-to-buy-and-sell-stock', 'greedy, dynamic programming, kadane', '''
lowest = prices[0]
best = 0
for price in prices:
    best = max(best, price - lowest)
    lowest = min(lowest, price)
return best
''', [
    (INIT, 'lowest = prices[0]', 'lowest = 0', 'lowest starts at 0, below every real price, so it never updates'),
    (COND, 'lowest = min(lowest, price)', 'lowest = min(prices)',
     'uses the minimum of the whole array, so it can buy on a day after it sells'),
], lambda r: [ints(r, 1, 7, 1, 20)], ('O(n^2)', '''
best = 0
for i in range(len(prices)):
    for j in range(i + 1, len(prices)):
        best = max(best, prices[j] - prices[i])
return best
'''), variants=['best-time-to-buy-and-sell-stock-ii', 'best-time-to-buy-and-sell-stock-iii',
                'best-time-to-buy-and-sell-stock-iv', 'best-time-to-buy-and-sell-stock-with-cooldown'])

P('contains-duplicate', 'hash set, sorting', '''
seen = set()
for num in nums:
    if num in seen:
        return True
    seen.add(num)
return False
''', [
    (ORDER, '    if num in seen:\n        return True\n    seen.add(num)',
     '    seen.add(num)\n    if num in seen:\n        return True',
     'adds num before checking for it, so the first element always looks like a duplicate'),
    (RET, 'return False', 'return len(seen) > 0', 'returns True after a loop that found no duplicate'),
], lambda r: [ints(r, 1, 6, -9, 9)], ('O(n^2)', '''
for i in range(len(nums)):
    for j in range(i + 1, len(nums)):
        if nums[i] == nums[j]:
            return True
return False
'''), variants=['contains-duplicate-ii', 'contains-duplicate-iii'])

P('valid-anagram', 'hash map, sorting', '''
if len(s) != len(t):
    return False
count = {}
for ch in s:
    count[ch] = count.get(ch, 0) + 1
for ch in t:
    if count.get(ch, 0) == 0:
        return False
    count[ch] -= 1
return True
''', [
    (EDGE, 'if len(s) != len(t):\n    return False\n', '',
     'never compares lengths, so t may be missing letters that s has and still pass'),
    (COND, '    if count.get(ch, 0) == 0:', '    if ch not in count:',
     'only checks that the letter ever appeared, not that any copies are left'),
], lambda r: (lambda a: [a, ''.join(r.sample(a, len(a))) if r.random() < .4 else word(r, 1, 5)])(word(r, 1, 5)),
  ('O(n^2)', '''
if len(s) != len(t):
    return False
remaining = list(t)
for ch in s:
    if ch not in remaining:
        return False
    remaining.remove(ch)
return True
'''), variants=['find-all-anagrams-in-a-string', 'minimum-number-of-steps-to-make-two-strings-anagram'])

P('binary-search', 'binary search', '''
left, right = 0, len(nums) - 1
while left <= right:
    mid = (left + right) // 2
    if nums[mid] == target:
        return mid
    if nums[mid] < target:
        left = mid + 1
    else:
        right = mid - 1
return -1
''', [
    (COND, 'while left <= right:', 'while left < right:',
     'stops when one candidate is left, so that last element is never checked'),
    (INIT, 'len(nums) - 1', 'len(nums) - 2', 'right starts one short, so the last element is never searched'),
], bsearch_args, ('O(n)', '''
for i in range(len(nums)):
    if nums[i] == target:
        return i
return -1
'''), variants=['search-insert-position', 'find-first-and-last-position-of-element-in-sorted-array',
                        'first-bad-version', 'guess-number-higher-or-lower'])

P('climbing-stairs', 'dynamic programming, recursion', '''
one_back, two_back = 1, 1
for _ in range(n - 1):
    one_back, two_back = one_back + two_back, one_back
return one_back
''', [
    (OFF, 'range(n - 1)', 'range(n)', 'runs one step too many and returns the answer for n + 1'),
    (INIT, 'one_back, two_back = 1, 1', 'one_back, two_back = 1, 0',
     'two_back should start at 1, because there is one way to stand at the bottom'),
], lambda r: [r.randint(1, 15)], ('O(2^n)', '''
if n <= 2:
    return n
return self.climbStairs(n - 1) + self.climbStairs(n - 2)
'''), variants=['min-cost-climbing-stairs', 'fibonacci-number', 'n-th-tribonacci-number'])

P('majority-element', 'boyer-moore, hash map, sorting', '''
candidate, count = None, 0
for num in nums:
    if count == 0:
        candidate = num
    count += 1 if num == candidate else -1
return candidate
''', [
    (COND, 'if count == 0:', 'if count <= 1:', 'replaces the candidate while it still has a vote left'),
    (RET, 'return candidate', 'return count', 'returns the leftover vote count, not the element'),
], majority_args, ('O(n^2)', '''
for num in nums:
    if nums.count(num) > len(nums) // 2:
        return num
'''), variants=['majority-element-ii', 'check-if-a-number-is-majority-element-in-a-sorted-array'])

P('move-zeroes', 'two pointers', '''
write = 0
for read in range(len(nums)):
    if nums[read] != 0:
        nums[write], nums[read] = nums[read], nums[write]
        write += 1
''', [
    (COND, 'if nums[read] != 0:', 'if nums[read] > 0:', 'skips negative numbers, which are not zeroes'),
    (ORDER, '        nums[write], nums[read] = nums[read], nums[write]\n        write += 1',
     '        write += 1\n        nums[write - 1] = nums[read]',
     'copies the value forward but never clears the old position, so values are duplicated and zeroes lost'),
], lambda r: [ints(r, 1, 7, -2, 2)], ('O(n^2)', '''
for _ in range(len(nums)):
    for i in range(len(nums) - 1):
        if nums[i] == 0:
            nums[i], nums[i + 1] = nums[i + 1], nums[i]
'''), inplace=True, variants=['remove-element', 'remove-duplicates-from-sorted-array', 'duplicate-zeros'])

P('single-number', 'xor, hash map, hash set', '''
result = 0
for num in nums:
    result ^= num
return result
''', [
    (INIT, 'result = 0', 'result = 1', 'result starts at 1, which stays mixed into the answer'),
    (OFF, 'for num in nums:', 'for num in nums[1:]:', 'skips the first element, so its pair never cancels'),
], single_args, ('O(n^2)', '''
for num in nums:
    if nums.count(num) == 1:
        return num
'''), variants=['single-number-ii', 'single-number-iii', 'find-the-difference'])

P('reverse-linked-list', 'two pointers, recursion, stack', '''
prev = None
curr = head
while curr:
    nxt = curr.next
    curr.next = prev
    prev = curr
    curr = nxt
return prev
''', [
    (RET, 'return prev', 'return head', 'head is the last node after reversing, so only one node is returned'),
    (ORDER, '    nxt = curr.next\n    curr.next = prev', '    curr.next = prev\n    nxt = curr.next',
     'saves the next node after overwriting the pointer, so the rest of the list is lost'),
], lambda r: [ints(r, 0, 6, -9, 9)], variants=['reverse-linked-list-ii', 'palindrome-linked-list',
                                                'reverse-nodes-in-k-group'])

P('maximum-depth-of-binary-tree', 'dfs, bfs, recursion', '''
if not root:
    return 0
return 1 + max(self.maxDepth(root.left), self.maxDepth(root.right))
''', [
    (INIT, '    return 0', '    return 1', 'an empty subtree counts as depth 1, so every answer is one too big'),
    (COND, 'max(self', 'min(self', 'follows the shallower child, so it measures the shortest path'),
], lambda r: [tree(r, r.randint(1, 8))], variants=['minimum-depth-of-binary-tree', 'balanced-binary-tree',
                                                    'maximum-depth-of-n-ary-tree', 'diameter-of-binary-tree'])

P('merge-two-sorted-lists', 'two pointers, recursion', '''
dummy = tail = ListNode()
while list1 and list2:
    if list1.val <= list2.val:
        tail.next, list1 = list1, list1.next
    else:
        tail.next, list2 = list2, list2.next
    tail = tail.next
tail.next = list1 or list2
return dummy.next
''', [
    (EDGE, 'tail.next = list1 or list2\n', '',
     'drops whatever is left in the longer list once the other runs out'),
    (RET, 'return dummy.next', 'return dummy', 'returns the placeholder node, adding an extra 0 at the front'),
], lambda r: [sorted(ints(r, 0, 5, -9, 9)), sorted(ints(r, 0, 5, -9, 9))],
  variants=['merge-sorted-array', 'add-two-numbers'])

P('missing-number', 'xor, hash set, sorting', '''
n = len(nums)
return n * (n + 1) // 2 - sum(nums)
''', [
    (OFF, 'n * (n + 1) // 2', 'n * (n - 1) // 2', 'sums 0 to n - 1, but the range runs up to n'),
    (INIT, 'n = len(nums)', 'n = max(nums)', 'uses the largest value as n, which is wrong when n itself is missing'),
], missing_args, ('O(n^2)', '''
for i in range(len(nums) + 1):
    if i not in nums:
        return i
'''), variants=['find-all-numbers-disappeared-in-an-array', 'find-the-duplicate-number', 'set-mismatch'])

P('first-unique-character-in-a-string', 'hash map', '''
count = {}
for ch in s:
    count[ch] = count.get(ch, 0) + 1
for i, ch in enumerate(s):
    if count[ch] == 1:
        return i
return -1
''', [
    (RET, 'return -1', 'return 0', 'returns 0, a valid index, when no character is unique'),
    (INIT, 'count.get(ch, 0) + 1', 'count.get(ch, 1) + 1', 'every count starts one too high, so none equals 1'),
], lambda r: [word(r, 1, 7)], ('O(n^2)', '''
for i in range(len(s)):
    if s[i] not in s[:i] + s[i + 1:]:
        return i
return -1
'''), variants=['first-letter-to-appear-twice', 'sort-characters-by-frequency'])

# --------------------------------------------------------------------------- Medium (30)

P('longest-substring-without-repeating-characters', 'sliding window, two pointers, hash map, hash set', '''
last = {}
left = best = 0
for right, ch in enumerate(s):
    if ch in last and last[ch] >= left:
        left = last[ch] + 1
    last[ch] = right
    best = max(best, right - left + 1)
return best
''', [
    (COND, 'if ch in last and last[ch] >= left:', 'if ch in last:',
     'left can jump backwards to a repeat that is already outside the window'),
    (OFF, 'right - left + 1', 'right - left', 'the window length is one short'),
], lambda r: [word(r, 0, 8, 'abcd')], ('O(n^3)', '''
best = 0
for i in range(len(s)):
    for j in range(i, len(s)):
        if len(set(s[i:j + 1])) == j - i + 1:
            best = max(best, j - i + 1)
return best
'''), variants=['longest-substring-with-at-most-two-distinct-characters', 'longest-repeating-character-replacement',
                'maximum-erasure-value', 'fruit-into-baskets'])

P('3sum', 'two pointers, sorting, hash set', '''
nums.sort()
result = []
for i in range(len(nums) - 2):
    if i > 0 and nums[i] == nums[i - 1]:
        continue
    left, right = i + 1, len(nums) - 1
    while left < right:
        total = nums[i] + nums[left] + nums[right]
        if total < 0:
            left += 1
        elif total > 0:
            right -= 1
        else:
            result.append([nums[i], nums[left], nums[right]])
            left += 1
            while left < right and nums[left] == nums[left - 1]:
                left += 1
return result
''', [
    (EDGE, '    if i > 0 and nums[i] == nums[i - 1]:\n        continue\n', '',
     'does not skip repeated first values, so the same triplet is returned more than once'),
    (OFF, 'range(len(nums) - 2)', 'range(len(nums) - 3)', 'stops one early, so the last three elements are never tried'),
], lambda r: [ints(r, 3, 8, -4, 4)], ('O(n^3)', '''
found = set()
for i in range(len(nums)):
    for j in range(i + 1, len(nums)):
        for k in range(j + 1, len(nums)):
            if nums[i] + nums[j] + nums[k] == 0:
                found.add(tuple(sorted((nums[i], nums[j], nums[k]))))
return [list(t) for t in found]
'''), sort_all, variants=['3sum-closest', '3sum-smaller', '4sum', 'valid-triangle-number'])

P('container-with-most-water', 'two pointers, greedy', '''
left, right = 0, len(height) - 1
best = 0
while left < right:
    best = max(best, (right - left) * min(height[left], height[right]))
    if height[left] < height[right]:
        left += 1
    else:
        right -= 1
return best
''', [
    (COND, 'if height[left] < height[right]:', 'if height[left] > height[right]:',
     'moves the taller side inward and keeps the shorter one, so better containers are skipped'),
    (OFF, '(right - left) *', '(right - left + 1) *', 'the width is one too large'),
], lambda r: [ints(r, 2, 8, 0, 12)], ('O(n^2)', '''
best = 0
for i in range(len(height)):
    for j in range(i + 1, len(height)):
        best = max(best, (j - i) * min(height[i], height[j]))
return best
'''))

P('group-anagrams', 'hash map, sorting', '''
groups = {}
for word in strs:
    key = tuple(sorted(word))
    groups.setdefault(key, []).append(word)
return list(groups.values())
''', [
    (COND, 'key = tuple(sorted(word))', 'key = frozenset(word)',
     'ignores how many times each letter appears, so words like "ab" and "aab" are grouped'),
    (RET, 'return list(groups.values())', 'return [g for g in groups.values() if len(g) > 1]',
     'drops words that have no anagram, but they need groups of their own'),
], lambda r: [[word(r, 0, 3, 'ab') for _ in range(r.randint(1, 6))]], ('O(n^2 * k log k)', '''
result = []
for word in strs:
    for group in result:
        if sorted(group[0]) == sorted(word):
            group.append(word)
            break
    else:
        result.append([word])
return result
'''), sort_all, variants=['group-shifted-strings', 'find-resultant-array-after-removing-anagrams'])

P('maximum-subarray', 'kadane, dynamic programming, prefix sum, greedy', '''
best = current = nums[0]
for num in nums[1:]:
    current = max(num, current + num)
    best = max(best, current)
return best
''', [
    (INIT, 'best = current = nums[0]', 'best = current = 0',
     'best starts at 0, which is wrong when every number is negative'),
    (RET, 'return best', 'return current', 'returns the best sum ending at the last element, not the best overall'),
], lambda r: [ints(r, 1, 8, -9, 6)], ('O(n^2)', '''
best = nums[0]
for i in range(len(nums)):
    total = 0
    for j in range(i, len(nums)):
        total += nums[j]
        best = max(best, total)
return best
'''), variants=['maximum-product-subarray', 'maximum-sum-circular-subarray', 'maximum-absolute-sum-of-any-subarray'])

P('product-of-array-except-self', 'prefix sum', '''
n = len(nums)
result = [1] * n
before = 1
for i in range(n):
    result[i] = before
    before *= nums[i]
after = 1
for i in range(n - 1, -1, -1):
    result[i] *= after
    after *= nums[i]
return result
''', [
    (ORDER, '    result[i] = before\n    before *= nums[i]', '    before *= nums[i]\n    result[i] = before',
     'multiplies nums[i] in before storing, so each element is included in its own product'),
    (OFF, 'range(n - 1, -1, -1)', 'range(n - 1, 0, -1)', 'the backward pass stops before index 0'),
], lambda r: [ints(r, 2, 6, -4, 4)], ('O(n^2)', '''
result = []
for i in range(len(nums)):
    product = 1
    for j in range(len(nums)):
        if i != j:
            product *= nums[j]
    result.append(product)
return result
'''), variants=['construct-product-matrix', 'maximum-product-of-three-numbers'])

P('search-in-rotated-sorted-array', 'binary search', '''
left, right = 0, len(nums) - 1
while left <= right:
    mid = (left + right) // 2
    if nums[mid] == target:
        return mid
    if nums[left] <= nums[mid]:
        if nums[left] <= target < nums[mid]:
            right = mid - 1
        else:
            left = mid + 1
    else:
        if nums[mid] < target <= nums[right]:
            left = mid + 1
        else:
            right = mid - 1
return -1
''', [
    (COND, 'if nums[left] <= nums[mid]:', 'if nums[left] < nums[mid]:',
     'when left equals mid the left half is treated as unsorted, so the search goes the wrong way'),
    (COND, 'if nums[left] <= target < nums[mid]:', 'if nums[left] < target < nums[mid]:',
     'excludes nums[left], so a target sitting exactly at left is skipped'),
], rot_args, ('O(n)', '''
for i, num in enumerate(nums):
    if num == target:
        return i
return -1
'''), variants=['search-in-rotated-sorted-array-ii'])

P('find-minimum-in-rotated-sorted-array', 'binary search', '''
left, right = 0, len(nums) - 1
while left < right:
    mid = (left + right) // 2
    if nums[mid] > nums[right]:
        left = mid + 1
    else:
        right = mid
return nums[left]
''', [
    (OFF, '        right = mid\n', '        right = mid - 1\n', 'mid may be the minimum, and this discards it'),
    (COND, 'if nums[mid] > nums[right]:', 'if nums[mid] > nums[left]:',
     'comparing with nums[left] cannot tell a sorted range from a rotated one, so it skips the minimum'),
], lambda r: [rotated(r)], ('O(n)', '''
smallest = nums[0]
for num in nums:
    if num < smallest:
        smallest = num
return smallest
'''), variants=['find-minimum-in-rotated-sorted-array-ii'])

P('coin-change', 'dynamic programming, bfs', '''
fewest = [0] + [float('inf')] * amount
for total in range(1, amount + 1):
    for coin in coins:
        if coin <= total:
            fewest[total] = min(fewest[total], fewest[total - coin] + 1)
return fewest[amount] if fewest[amount] != float('inf') else -1
''', [
    (COND, 'if coin <= total:', 'if coin < total:', 'a coin exactly equal to the total is never used'),
    (RET, "return fewest[amount] if fewest[amount] != float('inf') else -1", 'return fewest[amount]',
     'returns infinity, not -1, when the amount cannot be made'),
], lambda r: [r.sample(range(1, 8), r.randint(1, 3)), r.randint(0, 14)], ('exponential', '''
if amount == 0:
    return 0
best = -1
for coin in coins:
    if coin <= amount:
        rest = self.coinChange(coins, amount - coin)
        if rest != -1 and (best == -1 or rest + 1 < best):
            best = rest + 1
return best
'''), variants=['coin-change-ii', 'perfect-squares', 'minimum-cost-for-tickets'])

P('house-robber', 'dynamic programming', '''
skip, rob = 0, 0
for num in nums:
    skip, rob = max(skip, rob), skip + num
return max(skip, rob)
''', [
    (COND, 'skip + num', 'max(skip, rob) + num', 'allows robbing two houses in a row'),
    (RET, 'return max(skip, rob)', 'return rob', 'assumes the last house is always robbed'),
], lambda r: [ints(r, 1, 8, 0, 12)], ('O(2^n)', '''
def best_from(i):
    if i >= len(nums):
        return 0
    return max(nums[i] + best_from(i + 2), best_from(i + 1))
return best_from(0)
'''), variants=['house-robber-ii', 'house-robber-iii', 'house-robber-iv', 'delete-and-earn'])

P('number-of-islands', 'dfs, bfs, union find', '''
rows, cols = len(grid), len(grid[0])
def sink(r, c):
    if r < 0 or r >= rows or c < 0 or c >= cols or grid[r][c] != '1':
        return
    grid[r][c] = '0'
    sink(r + 1, c)
    sink(r - 1, c)
    sink(r, c + 1)
    sink(r, c - 1)
count = 0
for r in range(rows):
    for c in range(cols):
        if grid[r][c] == '1':
            count += 1
            sink(r, c)
return count
''', [
    (EDGE, '    sink(r - 1, c)\n', '', 'never explores upward, so an island that bends up is counted twice'),
    (COND, "if r < 0 or r >= rows or c < 0 or c >= cols or grid[r][c] != '1':",
     "if r < 0 or r > rows or c < 0 or c >= cols or grid[r][c] != '1':",
     'r > rows lets r equal rows, which reads past the last row'),
], lambda r: [grid(r, '01')], variants=['max-area-of-island', 'number-of-closed-islands', 'surrounded-regions',
                                         'number-of-provinces', 'count-sub-islands'])

P('rotting-oranges', 'bfs, queue', '''
rows, cols = len(grid), len(grid[0])
rotten = [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == 2]
fresh = sum(row.count(1) for row in grid)
minutes = 0
while rotten and fresh:
    minutes += 1
    spread = []
    for r, c in rotten:
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == 1:
                grid[nr][nc] = 2
                fresh -= 1
                spread.append((nr, nc))
    rotten = spread
return -1 if fresh else minutes
''', [
    (COND, 'while rotten and fresh:', 'while rotten:', 'counts an extra minute after the last orange has rotted'),
    (RET, 'return -1 if fresh else minutes', 'return minutes', 'ignores fresh oranges that can never be reached'),
], lambda r: [grid(r, [0, 1, 1, 2])], variants=['walls-and-gates', '01-matrix', 'as-far-from-land-as-possible'])

P('course-schedule', 'topological sort, dfs, bfs', '''
unlocks = [[] for _ in range(numCourses)]
needs = [0] * numCourses
for course, pre in prerequisites:
    unlocks[pre].append(course)
    needs[course] += 1
ready = [c for c in range(numCourses) if needs[c] == 0]
done = 0
while ready:
    done += 1
    for nxt in unlocks[ready.pop()]:
        needs[nxt] -= 1
        if needs[nxt] == 0:
            ready.append(nxt)
return done == numCourses
''', [
    (COND, '        if needs[nxt] == 0:\n            ready.append(nxt)', '        ready.append(nxt)',
     'takes a course as soon as one prerequisite is done, not all of them'),
    (RET, 'return done == numCourses', 'return done > 0', 'returns True if any course at all can be finished'),
], course_args, variants=['course-schedule-ii', 'course-schedule-iii', 'course-schedule-iv',
                          'find-eventual-safe-states'])

P('kth-largest-element-in-an-array', 'heap, quickselect, sorting', '''
heap = []
for num in nums:
    heapq.heappush(heap, num)
    if len(heap) > k:
        heapq.heappop(heap)
return heap[0]
''', [
    (COND, 'if len(heap) > k:', 'if len(heap) >= k:', 'keeps only k - 1 elements, so it returns the wrong rank'),
    (RET, 'return heap[0]', 'return heap[-1]', 'the k-th largest is at the root, not at the end of the heap list'),
], lambda r: (lambda a: a if a[1] > 1 else [a[0] + [1, 2], 2])(kth_args(r)), ('O(n * k)', '''
for _ in range(k - 1):
    nums.remove(max(nums))
return max(nums)
'''), variants=['kth-largest-element-in-a-stream', 'k-closest-points-to-origin',
                'kth-smallest-element-in-a-sorted-matrix'])

P('top-k-frequent-elements', 'heap, hash map, bucket sort, sorting', '''
count = {}
for num in nums:
    count[num] = count.get(num, 0) + 1
buckets = [[] for _ in range(len(nums) + 1)]
for num, freq in count.items():
    buckets[freq].append(num)
result = []
for freq in range(len(nums), 0, -1):
    result.extend(buckets[freq])
return result[:k]
''', [
    (OFF, 'range(len(nums), 0, -1)', 'range(len(nums) - 1, 0, -1)',
     'skips the highest bucket, so an array with only one distinct value returns nothing'),
    (RET, 'return result[:k]', 'return result[-k:]', 'returns the least frequent elements'),
], topk_args, ('O(n * k)', '''
result = []
remaining = list(nums)
for _ in range(k):
    best = remaining[0]
    for num in set(remaining):
        if remaining.count(num) > remaining.count(best):
            best = num
    result.append(best)
    remaining = [num for num in remaining if num != best]
return result
'''), sorted, variants=['top-k-frequent-words', 'sort-characters-by-frequency'])

P('daily-temperatures', 'stack, monotonic stack', '''
answer = [0] * len(temperatures)
waiting = []
for day, temp in enumerate(temperatures):
    while waiting and temperatures[waiting[-1]] < temp:
        colder = waiting.pop()
        answer[colder] = day - colder
    waiting.append(day)
return answer
''', [
    (COND, 'temperatures[waiting[-1]] < temp', 'temperatures[waiting[-1]] <= temp',
     'treats an equal temperature as warmer'),
    (COND, '    while waiting and', '    if waiting and', 'resolves only one waiting day per warm day, leaving the others at 0'),
], lambda r: [ints(r, 1, 8, 30, 36)], ('O(n^2)', '''
answer = [0] * len(temperatures)
for i in range(len(temperatures)):
    for j in range(i + 1, len(temperatures)):
        if temperatures[j] > temperatures[i]:
            answer[i] = j - i
            break
return answer
'''), variants=['next-greater-element-i', 'next-greater-element-ii', 'online-stock-span'])

P('koko-eating-bananas', 'binary search', '''
low, high = 1, max(piles)
while low < high:
    speed = (low + high) // 2
    hours = sum((pile + speed - 1) // speed for pile in piles)
    if hours <= h:
        high = speed
    else:
        low = speed + 1
return low
''', [
    (OFF, '(pile + speed - 1) // speed', 'pile // speed', 'rounds down, but a partly eaten pile still takes a full hour'),
    (COND, 'if hours <= h:', 'if hours < h:', 'rejects a speed that finishes in exactly h hours'),
], koko_args, ('O(n * max(piles))', '''
speed = 1
while sum((pile + speed - 1) // speed for pile in piles) > h:
    speed += 1
return speed
'''), variants=['capacity-to-ship-packages-within-d-days', 'minimum-speed-to-arrive-on-time',
                'find-the-smallest-divisor-given-a-threshold', 'minimum-time-to-complete-trips'])

P('subarray-sum-equals-k', 'prefix sum, hash map', '''
seen = {0: 1}
total = count = 0
for num in nums:
    total += num
    count += seen.get(total - k, 0)
    seen[total] = seen.get(total, 0) + 1
return count
''', [
    (INIT, 'seen = {0: 1}', 'seen = {}', 'without an entry for sum 0, subarrays starting at index 0 are missed'),
    (ORDER, '    count += seen.get(total - k, 0)\n    seen[total] = seen.get(total, 0) + 1',
     '    seen[total] = seen.get(total, 0) + 1\n    count += seen.get(total - k, 0)',
     'records the current sum before counting, so empty subarrays are counted when k is 0'),
], lambda r: [ints(r, 1, 7, -3, 3), r.choice([0, 0, 1, 2, 3])], ('O(n^2)', '''
count = 0
for i in range(len(nums)):
    total = 0
    for j in range(i, len(nums)):
        total += nums[j]
        if total == k:
            count += 1
return count
'''), variants=['continuous-subarray-sum', 'subarray-sums-divisible-by-k', 'binary-subarrays-with-sum'])

P('longest-consecutive-sequence', 'hash set, union find, sorting', '''
values = set(nums)
best = 0
for num in values:
    if num - 1 not in values:
        end = num
        while end + 1 in values:
            end += 1
        best = max(best, end - num + 1)
return best
''', [
    (OFF, 'end - num + 1', 'end - num', 'the length is one short'),
    (COND, 'if num - 1 not in values:', 'if num + 1 not in values:',
     'starts from the end of each run, so every length comes out as 1'),
], lambda r: [ints(r, 0, 9, -5, 6)], ('O(n^2)', '''
best = 0
for num in nums:
    length = 1
    while num + length in nums:
        length += 1
    best = max(best, length)
return best
'''), variants=['binary-tree-longest-consecutive-sequence', 'longest-harmonious-subsequence'])

P('jump-game', 'greedy, dynamic programming', '''
furthest = 0
for i, jump in enumerate(nums):
    if i > furthest:
        return False
    furthest = max(furthest, i + jump)
return True
''', [
    (EDGE, '    if i > furthest:\n        return False\n', '',
     'never checks whether index i can be reached, so it always returns True'),
    (COND, 'furthest = max(furthest, i + jump)', 'furthest = i + jump', 'forgets a longer reach found earlier'),
], lambda r: [ints(r, 1, 7, 0, 3)], ('O(2^n)', '''
def can_reach(i):
    if i >= len(nums) - 1:
        return True
    for step in range(1, nums[i] + 1):
        if can_reach(i + step):
            return True
    return False
return can_reach(0)
'''), variants=['jump-game-ii', 'jump-game-iii', 'jump-game-vii', 'video-stitching'])

P('merge-intervals', 'sorting', '''
intervals.sort()
merged = [intervals[0]]
for start, end in intervals[1:]:
    if start <= merged[-1][1]:
        merged[-1][1] = max(merged[-1][1], end)
    else:
        merged.append([start, end])
return merged
''', [
    (COND, 'max(merged[-1][1], end)', 'end', 'shrinks the merged interval when the new one lies inside it'),
    (COND, 'if start <= merged[-1][1]:', 'if start < merged[-1][1]:', 'intervals that touch at an endpoint are not merged'),
], intervals_args, ('O(n^2) or worse', '''
merged = [list(i) for i in intervals]
changed = True
while changed:
    changed = False
    for i in range(len(merged)):
        for j in range(i + 1, len(merged)):
            if merged[i][0] <= merged[j][1] and merged[j][0] <= merged[i][1]:
                merged[i] = [min(merged[i][0], merged[j][0]), max(merged[i][1], merged[j][1])]
                merged.pop(j)
                changed = True
                break
        if changed:
            break
return merged
'''), sorted, variants=['insert-interval', 'non-overlapping-intervals', 'interval-list-intersections',
                        'merge-similar-items'])

P('unique-paths', 'dynamic programming', '''
row = [1] * n
for _ in range(m - 1):
    for c in range(1, n):
        row[c] += row[c - 1]
return row[-1]
''', [
    (OFF, 'range(m - 1)', 'range(m)', 'processes one row too many'),
    (INIT, 'row = [1] * n', 'row = [0] * n', 'the first row must be all 1s, otherwise every sum stays 0'),
], lambda r: [r.randint(1, 6), r.randint(1, 6)], ('O(2^(m+n))', '''
if m == 1 or n == 1:
    return 1
return self.uniquePaths(m - 1, n) + self.uniquePaths(m, n - 1)
'''), variants=['unique-paths-ii', 'unique-paths-iii', 'minimum-path-sum'])

P('longest-common-subsequence', 'dynamic programming', '''
rows, cols = len(text1), len(text2)
dp = [[0] * (cols + 1) for _ in range(rows + 1)]
for i in range(1, rows + 1):
    for j in range(1, cols + 1):
        if text1[i - 1] == text2[j - 1]:
            dp[i][j] = dp[i - 1][j - 1] + 1
        else:
            dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
return dp[rows][cols]
''', [
    (COND, 'dp[i][j] = dp[i - 1][j - 1] + 1', 'dp[i][j] = dp[i - 1][j] + 1',
     'a match must extend the diagonal cell, or the same character of text2 is used twice'),
    (COND, 'max(dp[i - 1][j], dp[i][j - 1])', '0',
     'resets to 0 on a mismatch, which measures a common substring, not a subsequence'),
], lambda r: [word(r, 1, 6), word(r, 1, 6)], ('O(2^(m+n))', '''
def solve(i, j):
    if i == len(text1) or j == len(text2):
        return 0
    if text1[i] == text2[j]:
        return 1 + solve(i + 1, j + 1)
    return max(solve(i + 1, j), solve(i, j + 1))
return solve(0, 0)
'''), variants=['longest-palindromic-subsequence', 'shortest-common-supersequence', 'delete-operation-for-two-strings',
                'uncrossed-lines', 'maximum-length-of-repeated-subarray'])

P('word-break', 'dynamic programming, trie, bfs', '''
words = set(wordDict)
can_split = [True] + [False] * len(s)
for end in range(1, len(s) + 1):
    for start in range(end):
        if can_split[start] and s[start:end] in words:
            can_split[end] = True
            break
return can_split[-1]
''', [
    (INIT, 'can_split = [True] + [False] * len(s)', 'can_split = [False] * (len(s) + 1)',
     'the empty prefix must count as splittable, otherwise nothing ever becomes True'),
    (COND, 'if can_split[start] and s[start:end] in words:', 'if s[start:end] in words:',
     'never checks that the part before start can be split too'),
], lambda r: [word(r, 1, 7, 'ab'), sorted({word(r, 1, 3, 'ab') for _ in range(2)})], ('O(2^n)', '''
if not s:
    return True
for word in wordDict:
    if s.startswith(word) and self.wordBreak(s[len(word):], wordDict):
        return True
return False
'''), variants=['word-break-ii', 'concatenated-words', 'extra-characters-in-a-string'])

P('decode-ways', 'dynamic programming', '''
two_back, one_back = 1, 1 if s[0] != '0' else 0
for i in range(1, len(s)):
    current = 0
    if s[i] != '0':
        current += one_back
    if 10 <= int(s[i - 1:i + 1]) <= 26:
        current += two_back
    two_back, one_back = one_back, current
return one_back
''', [
    (COND, 'if 10 <= int(s[i - 1:i + 1]) <= 26:', 'if int(s[i - 1:i + 1]) <= 26:',
     'accepts pairs with a leading zero such as "06"'),
    (EDGE, "    if s[i] != '0':\n        current += one_back", '    current += one_back',
     'decodes a lone "0", which maps to no letter'),
], lambda r: [word(r, 1, 6, '01236')], ('O(2^n)', '''
if not s:
    return 1
if s[0] == '0':
    return 0
ways = self.numDecodings(s[1:])
if len(s) > 1 and int(s[:2]) <= 26:
    ways += self.numDecodings(s[2:])
return ways
'''), variants=['decode-ways-ii', 'number-of-ways-to-separate-numbers'])

P('validate-binary-search-tree', 'dfs, recursion, inorder traversal', '''
def valid(node, low, high):
    if not node:
        return True
    if not low < node.val < high:
        return False
    return valid(node.left, low, node.val) and valid(node.right, node.val, high)
return valid(root, float('-inf'), float('inf'))
''', [
    (COND, 'if not low < node.val < high:', 'if not low <= node.val <= high:', 'allows duplicate values'),
    (COND, 'valid(node.right, node.val, high)', "valid(node.right, node.val, float('inf'))",
     'loses the upper bound from ancestors when going right'),
], lambda r: [bst(r)], variants=['recover-binary-search-tree', 'kth-smallest-element-in-a-bst',
                                  'minimum-absolute-difference-in-bst'])

P('binary-tree-level-order-traversal', 'bfs, queue', '''
if not root:
    return []
result = []
level = [root]
while level:
    result.append([node.val for node in level])
    level = [child for node in level for child in (node.left, node.right) if child]
return result
''', [
    (EDGE, 'if not root:\n    return []\n', '', 'crashes on an empty tree'),
    (ORDER, '(node.left, node.right)', '(node.right, node.left)', 'visits each level right to left'),
], lambda r: [tree(r, r.randint(1, 8)) if r.random() < .9 else []],
  variants=['binary-tree-level-order-traversal-ii', 'binary-tree-zigzag-level-order-traversal',
            'binary-tree-right-side-view', 'average-of-levels-in-binary-tree', 'n-ary-tree-level-order-traversal'])

P('longest-increasing-subsequence', 'binary search, dynamic programming, patience sorting', '''
tails = []
for num in nums:
    i = bisect.bisect_left(tails, num)
    if i == len(tails):
        tails.append(num)
    else:
        tails[i] = num
return len(tails)
''', [
    (COND, 'bisect.bisect_left', 'bisect.bisect_right', 'lets equal values extend the sequence, which must strictly increase'),
    (EDGE, '    else:\n        tails[i] = num\n', '',
     'never lowers an existing tail, so a poor early start blocks longer sequences'),
], lambda r: [ints(r, 1, 8, 0, 9)], ('O(2^n)', '''
def longest(i, prev):
    if i == len(nums):
        return 0
    best = longest(i + 1, prev)
    if prev is None or nums[i] > prev:
        best = max(best, 1 + longest(i + 1, nums[i]))
    return best
return longest(0, None)
'''), variants=['number-of-longest-increasing-subsequence', 'russian-doll-envelopes',
                'longest-continuous-increasing-subsequence', 'increasing-triplet-subsequence'])

P('spiral-matrix', 'simulation', '''
result = []
top, bottom, left, right = 0, len(matrix) - 1, 0, len(matrix[0]) - 1
while top <= bottom and left <= right:
    for c in range(left, right + 1):
        result.append(matrix[top][c])
    top += 1
    for r in range(top, bottom + 1):
        result.append(matrix[r][right])
    right -= 1
    if top <= bottom:
        for c in range(right, left - 1, -1):
            result.append(matrix[bottom][c])
        bottom -= 1
    if left <= right:
        for r in range(bottom, top - 1, -1):
            result.append(matrix[r][left])
        left += 1
return result
''', [
    (EDGE, '    if top <= bottom:\n        for c in range(right, left - 1, -1):\n            result.append(matrix[bottom][c])\n        bottom -= 1',
     '    for c in range(right, left - 1, -1):\n        result.append(matrix[bottom][c])\n    bottom -= 1',
     'walks a single remaining row twice because it never rechecks that a bottom row is left'),
    (OFF, 'range(right, left - 1, -1)', 'range(right, left, -1)', 'the bottom row stops before its leftmost element'),
], lambda r: [grid(r, range(-9, 9))], variants=['spiral-matrix-ii', 'spiral-matrix-iii', 'spiral-matrix-iv'])

P('network-delay-time', 'dijkstra, heap, bfs', '''
graph = {}
for u, v, w in times:
    graph.setdefault(u, []).append((v, w))
dist = {}
heap = [(0, k)]
while heap:
    d, node = heapq.heappop(heap)
    if node in dist:
        continue
    dist[node] = d
    for nxt, w in graph.get(node, []):
        if nxt not in dist:
            heapq.heappush(heap, (d + w, nxt))
return max(dist.values()) if len(dist) == n else -1
''', [
    (RET, 'return max(dist.values()) if len(dist) == n else -1', 'return max(dist.values())',
     'does not return -1 when some node never gets the signal'),
    (COND, 'heapq.heappush(heap, (d + w, nxt))', 'heapq.heappush(heap, (w, nxt))',
     'pushes only the last edge weight, not the total time from k'),
], delay_args, variants=['path-with-minimum-effort', 'cheapest-flights-within-k-stops',
                         'path-with-maximum-probability', 'number-of-ways-to-arrive-at-destination'])

# --------------------------------------------------------------------------- Hard (15)

P('trapping-rain-water', 'two pointers, stack, dynamic programming', '''
left, right = 0, len(height) - 1
left_max = right_max = water = 0
while left < right:
    if height[left] < height[right]:
        left_max = max(left_max, height[left])
        water += left_max - height[left]
        left += 1
    else:
        right_max = max(right_max, height[right])
        water += right_max - height[right]
        right -= 1
return water
''', [
    (COND, 'if height[left] < height[right]:', 'if left_max < right_max:',
     'the two maximums start equal and are only updated after the choice, so the wrong side is processed'),
    (ORDER, '        left_max = max(left_max, height[left])\n        water += left_max - height[left]',
     '        water += left_max - height[left]\n        left_max = max(left_max, height[left])',
     'adds water before updating left_max, so a new taller bar subtracts from the total'),
], lambda r: [ints(r, 1, 9, 0, 6)], ('O(n^2)', '''
water = 0
for i in range(len(height)):
    water += min(max(height[:i + 1]), max(height[i:])) - height[i]
return water
'''), variants=['trapping-rain-water-ii', 'pour-water'])

P('minimum-window-substring', 'sliding window, two pointers, hash map', '''
need = {}
for ch in t:
    need[ch] = need.get(ch, 0) + 1
missing = len(t)
left = 0
best = (0, float('inf'))
for right, ch in enumerate(s):
    if need.get(ch, 0) > 0:
        missing -= 1
    need[ch] = need.get(ch, 0) - 1
    while missing == 0:
        if right - left < best[1] - best[0]:
            best = (left, right)
        need[s[left]] += 1
        if need[s[left]] > 0:
            missing += 1
        left += 1
return '' if best[1] == float('inf') else s[best[0]:best[1] + 1]
''', [
    (INIT, 'missing = len(t)', 'missing = len(set(t))',
     'counts distinct letters only, so repeated letters in t are not all required'),
    (COND, '    while missing == 0:', '    if missing == 0:',
     'shrinks the window at most once per step, so extra letters stay on the left'),
], lambda r: [word(r, 1, 8), word(r, 1, 4)], ('O(n^3)', '''
best = ''
for i in range(len(s)):
    for j in range(i + 1, len(s) + 1):
        window = s[i:j]
        if all(window.count(ch) >= t.count(ch) for ch in t):
            if not best or len(window) < len(best):
                best = window
return best
'''), norm=len, variants=['permutation-in-string', 'minimum-window-subsequence', 'find-all-anagrams-in-a-string'])

P('largest-rectangle-in-histogram', 'stack, monotonic stack', '''
stack = [-1]
best = 0
for i, h in enumerate(heights + [0]):
    while stack[-1] != -1 and heights[stack[-1]] >= h:
        bar = heights[stack.pop()]
        best = max(best, bar * (i - stack[-1] - 1))
    stack.append(i)
return best
''', [
    (EDGE, 'enumerate(heights + [0])', 'enumerate(heights)',
     'bars still on the stack at the end are never measured'),
    (OFF, '(i - stack[-1] - 1)', '(i - stack[-1])', 'the width is one too large'),
], lambda r: [ints(r, 1, 8, 0, 8)], ('O(n^2)', '''
best = 0
for i in range(len(heights)):
    lowest = heights[i]
    for j in range(i, len(heights)):
        lowest = min(lowest, heights[j])
        best = max(best, lowest * (j - i + 1))
return best
'''), variants=['maximal-rectangle', 'maximal-square', 'maximum-score-of-a-good-subarray'])

P('sliding-window-maximum', 'monotonic queue, heap, queue', '''
window = collections.deque()
result = []
for i, num in enumerate(nums):
    while window and nums[window[-1]] <= num:
        window.pop()
    window.append(i)
    if window[0] <= i - k:
        window.popleft()
    if i >= k - 1:
        result.append(nums[window[0]])
return result
''', [
    (COND, 'if window[0] <= i - k:', 'if window[0] < i - k:', 'keeps an index one step after it has left the window'),
    (OFF, 'if i >= k - 1:', 'if i >= k:', 'skips the first full window'),
], window_args, ('O(n * k)', '''
result = []
for i in range(len(nums) - k + 1):
    result.append(max(nums[i:i + k]))
return result
'''), variants=['sliding-window-median', 'shortest-subarray-with-sum-at-least-k',
                'longest-continuous-subarray-with-absolute-diff-less-than-or-equal-to-limit'])

P('edit-distance', 'dynamic programming', '''
prev = list(range(len(word2) + 1))
for i in range(1, len(word1) + 1):
    curr = [i]
    for j in range(1, len(word2) + 1):
        if word1[i - 1] == word2[j - 1]:
            curr.append(prev[j - 1])
        else:
            curr.append(1 + min(prev[j - 1], prev[j], curr[j - 1]))
    prev = curr
return prev[-1]
''', [
    (INIT, 'curr = [i]', 'curr = [0]', 'turning i letters into an empty string costs i deletions, not 0'),
    (EDGE, 'min(prev[j - 1], prev[j], curr[j - 1])', 'min(prev[j], curr[j - 1])', 'never considers replacing a character'),
], lambda r: [word(r, 0, 5), word(r, 0, 5)], ('O(3^(m+n))', '''
def solve(i, j):
    if i == len(word1):
        return len(word2) - j
    if j == len(word2):
        return len(word1) - i
    if word1[i] == word2[j]:
        return solve(i + 1, j + 1)
    return 1 + min(solve(i + 1, j + 1), solve(i + 1, j), solve(i, j + 1))
return solve(0, 0)
'''), variants=['one-edit-distance', 'delete-operation-for-two-strings', 'minimum-ascii-delete-sum-for-two-strings',
                'distinct-subsequences'])

P('median-of-two-sorted-arrays', 'binary search', '''
if len(nums1) > len(nums2):
    nums1, nums2 = nums2, nums1
total = len(nums1) + len(nums2)
half = (total + 1) // 2
low, high = 0, len(nums1)
while True:
    i = (low + high) // 2
    j = half - i
    left1 = nums1[i - 1] if i > 0 else float('-inf')
    right1 = nums1[i] if i < len(nums1) else float('inf')
    left2 = nums2[j - 1] if j > 0 else float('-inf')
    right2 = nums2[j] if j < len(nums2) else float('inf')
    if left1 > right2:
        high = i - 1
    elif left2 > right1:
        low = i + 1
    elif total % 2:
        return float(max(left1, left2))
    else:
        return (max(left1, left2) + min(right1, right2)) / 2
''', [
    (RET, 'return float(max(left1, left2))', 'return float(min(right1, right2))',
     'half rounds up, so for an odd total the median is the largest value on the left, not the smallest on the right'),
    (EDGE, "left1 = nums1[i - 1] if i > 0 else float('-inf')", 'left1 = nums1[i - 1]',
     'when i is 0 this reads index -1, the last element'),
], median_args, ('O((m + n) log(m + n))', '''
merged = sorted(nums1 + nums2)
mid = len(merged) // 2
if len(merged) % 2:
    return float(merged[mid])
return (merged[mid - 1] + merged[mid]) / 2
'''), variants=['find-the-median-of-the-uniqueness-array', 'find-k-th-smallest-pair-distance'])

P('first-missing-positive', 'hash set, cyclic sort, sorting', '''
n = len(nums)
for i in range(n):
    while 1 <= nums[i] <= n and nums[nums[i] - 1] != nums[i]:
        home = nums[i] - 1
        nums[i], nums[home] = nums[home], nums[i]
for i in range(n):
    if nums[i] != i + 1:
        return i + 1
return n + 1
''', [
    (RET, 'return n + 1', 'return n', 'when 1 to n are all present, the first missing value is n + 1'),
    (COND, 'while 1 <= nums[i] <= n and', 'if 1 <= nums[i] <= n and',
     'swaps once per index, so the value swapped in may never be put in place'),
], lambda r: [ints(r, 1, 7, -2, 7)], ('O(n^2)', '''
smallest = 1
while smallest in nums:
    smallest += 1
return smallest
'''), variants=['find-the-duplicate-number', 'find-all-duplicates-in-an-array', 'kth-missing-positive-number'])

P('longest-valid-parentheses', 'stack, dynamic programming', '''
stack = [-1]
best = 0
for i, ch in enumerate(s):
    if ch == '(':
        stack.append(i)
    else:
        stack.pop()
        if not stack:
            stack.append(i)
        else:
            best = max(best, i - stack[-1])
return best
''', [
    (INIT, 'stack = [-1]', 'stack = [0]', 'the base should sit before the string, so runs from index 0 come out one short'),
    (COND, 'best = max(best, i - stack[-1])', 'best = i - stack[-1]',
     'overwrites best, so an earlier longer run is forgotten'),
], lambda r: [word(r, 0, 9, '()')], ('O(n^3)', '''
def valid(part):
    depth = 0
    for ch in part:
        depth += 1 if ch == '(' else -1
        if depth < 0:
            return False
    return depth == 0
best = 0
for i in range(len(s)):
    for j in range(i + 2, len(s) + 1, 2):
        if valid(s[i:j]):
            best = max(best, j - i)
return best
'''), variants=['score-of-parentheses', 'minimum-remove-to-make-valid-parentheses'])

P('word-ladder', 'bfs, queue', '''
words = set(wordList)
if endWord not in words:
    return 0
level, steps = {beginWord}, 1
while level:
    if endWord in level:
        return steps
    words -= level
    level = {w[:i] + ch + w[i + 1:] for w in level for i in range(len(w))
             for ch in 'abcdefghijklmnopqrstuvwxyz'} & words
    steps += 1
return 0
''', [
    (INIT, 'level, steps = {beginWord}, 1', 'level, steps = {beginWord}, 0',
     'the answer counts words, including beginWord, so steps must start at 1'),
    (RET, '    steps += 1\nreturn 0', '    steps += 1\nreturn -1', 'must return 0, not -1, when there is no path'),
], ladder, variants=['word-ladder-ii', 'minimum-genetic-mutation', 'open-the-lock'])

P('merge-k-sorted-lists', 'heap, divide and conquer', '''
heap = []
for i, node in enumerate(lists):
    if node:
        heapq.heappush(heap, (node.val, i, node))
dummy = tail = ListNode()
while heap:
    _, i, node = heapq.heappop(heap)
    tail.next = node
    tail = node
    if node.next:
        heapq.heappush(heap, (node.next.val, i, node.next))
return dummy.next
''', [
    (EDGE, '    if node:\n        heapq.heappush(heap, (node.val, i, node))',
     '    heapq.heappush(heap, (node.val, i, node))', 'crashes when one of the lists is empty'),
    (COND, 'heapq.heappush(heap, (node.next.val, i, node.next))', 'heapq.heappush(heap, (node.val, i, node.next))',
     'orders the next node by the current value, so nodes come out in the wrong order'),
], lambda r: [[sorted(ints(r, 0, 4, -9, 9)) for _ in range(r.randint(0, 4))]], ('O(N * k)', '''
dummy = tail = ListNode()
while any(lists):
    smallest = -1
    for i, node in enumerate(lists):
        if node and (smallest == -1 or node.val < lists[smallest].val):
            smallest = i
    tail.next = lists[smallest]
    tail = tail.next
    lists[smallest] = lists[smallest].next
return dummy.next
'''), variants=['merge-two-sorted-lists', 'smallest-range-covering-elements-from-k-lists', 'sort-list'])

P('binary-tree-maximum-path-sum', 'dfs, recursion, dynamic programming', '''
best = float('-inf')
def gain(node):
    nonlocal best
    if not node:
        return 0
    left = max(gain(node.left), 0)
    right = max(gain(node.right), 0)
    best = max(best, node.val + left + right)
    return node.val + max(left, right)
gain(root)
return best
''', [
    (INIT, "best = float('-inf')", 'best = 0', 'best starts at 0, which is wrong when every node is negative'),
    (RET, 'return node.val + max(left, right)', 'return node.val + left + right',
     'passes both branches up to the parent, but a path can only continue through one'),
], lambda r: [tree(r, r.randint(1, 8), -9, 6)], variants=['diameter-of-binary-tree', 'path-sum', 'path-sum-ii',
                                                           'path-sum-iii', 'longest-univalue-path'])

P('burst-balloons', 'dynamic programming, divide and conquer', '''
nums = [1] + nums + [1]
n = len(nums)
dp = [[0] * n for _ in range(n)]
for gap in range(2, n):
    for left in range(n - gap):
        right = left + gap
        for last in range(left + 1, right):
            coins = nums[left] * nums[last] * nums[right]
            dp[left][right] = max(dp[left][right], dp[left][last] + coins + dp[last][right])
return dp[0][n - 1]
''', [
    (COND, 'nums[left] * nums[last] * nums[right]', 'nums[last - 1] * nums[last] * nums[last + 1]',
     'the last balloon burst in a range is next to left and right, not to its original neighbours'),
    (OFF, 'for gap in range(2, n):', 'for gap in range(2, n - 1):', 'never fills in the full range, so it returns 0'),
], lambda r: [ints(r, 1, 5, 0, 8)], ('O(n!)', '''
if not nums:
    return 0
best = 0
for i in range(len(nums)):
    left = nums[i - 1] if i > 0 else 1
    right = nums[i + 1] if i < len(nums) - 1 else 1
    best = max(best, left * nums[i] * right + self.maxCoins(nums[:i] + nums[i + 1:]))
return best
'''), variants=['minimum-cost-to-merge-stones', 'remove-boxes', 'minimum-cost-tree-from-leaf-values'])

P('candy', 'greedy', '''
candies = [1] * len(ratings)
for i in range(1, len(ratings)):
    if ratings[i] > ratings[i - 1]:
        candies[i] = candies[i - 1] + 1
for i in range(len(ratings) - 2, -1, -1):
    if ratings[i] > ratings[i + 1]:
        candies[i] = max(candies[i], candies[i + 1] + 1)
return sum(candies)
''', [
    (COND, 'max(candies[i], candies[i + 1] + 1)', 'candies[i + 1] + 1',
     'the second pass overwrites a larger count needed for the left neighbour'),
    (OFF, 'range(len(ratings) - 2, -1, -1)', 'range(len(ratings) - 2, 0, -1)', 'the backward pass never fixes the first child'),
], lambda r: [ints(r, 1, 7, 0, 5)], ('O(n^2)', '''
candies = [1] * len(ratings)
changed = True
while changed:
    changed = False
    for i in range(len(ratings)):
        for j in (i - 1, i + 1):
            if 0 <= j < len(ratings) and ratings[i] > ratings[j] and candies[i] <= candies[j]:
                candies[i] = candies[j] + 1
                changed = True
return sum(candies)
'''))

P('split-array-largest-sum', 'binary search, dynamic programming, greedy', '''
low, high = max(nums), sum(nums)
while low < high:
    limit = (low + high) // 2
    parts, total = 1, 0
    for num in nums:
        if total + num > limit:
            parts += 1
            total = 0
        total += num
    if parts <= k:
        high = limit
    else:
        low = limit + 1
return low
''', [
    (INIT, 'parts, total = 1, 0', 'parts, total = 0, 0', 'never counts the final part, so it allows one split too many'),
    (INIT, 'low, high = max(nums), sum(nums)', 'low, high = 0, sum(nums)',
     'low can fall below the largest element, and no part can hold that element'),
], split_args, ('exponential', '''
if k == 1:
    return sum(nums)
best = sum(nums)
for i in range(1, len(nums) - k + 2):
    best = min(best, max(sum(nums[:i]), self.splitArray(nums[i:], k - 1)))
return best
'''), variants=['capacity-to-ship-packages-within-d-days', 'divide-chocolate', 'minimize-max-distance-to-gas-station',
                'minimized-maximum-of-products-distributed-to-any-store'])

P('longest-increasing-path-in-a-matrix', 'dfs, dynamic programming, memoization, topological sort', '''
rows, cols = len(matrix), len(matrix[0])
memo = {}
def longest(r, c):
    if (r, c) not in memo:
        best = 1
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= nr < rows and 0 <= nc < cols and matrix[nr][nc] > matrix[r][c]:
                best = max(best, 1 + longest(nr, nc))
        memo[(r, c)] = best
    return memo[(r, c)]
return max(longest(r, c) for r in range(rows) for c in range(cols))
''', [
    (INIT, '        best = 1\n', '        best = 0\n', 'a single cell is a path of length 1, so every answer is one short'),
    (RET, 'return max(longest(r, c) for r in range(rows) for c in range(cols))', 'return longest(0, 0)',
     'only considers paths that start in the top-left cell'),
], lambda r: [grid(r, range(0, 10))], ('exponential', '''
rows, cols = len(matrix), len(matrix[0])
def longest(r, c):
    best = 1
    for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
        if 0 <= nr < rows and 0 <= nc < cols and matrix[nr][nc] > matrix[r][c]:
            best = max(best, 1 + longest(nr, nc))
    return best
return max(longest(r, c) for r in range(rows) for c in range(cols))
'''), variants=['number-of-increasing-paths-in-a-grid', 'longest-increasing-path-in-a-matrix-ii'])
