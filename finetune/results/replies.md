# Real replies and script scores

Scripts check length, format, code and named techniques only. No judge has checked whether a reply is right.

# Haiku

## two-sum (hint, slow code)

```python
class Solution:
    def twoSum(self, nums: List[int], target: int) -> List[int]:
        for i in range(len(nums)):
            for j in range(i + 1, len(nums)):
                if nums[i] + nums[j] == target:
                    return [i, j]
        return []
```

**Learn 1** (FAIL: names hash map)

> Your nested loop is correct but O(n²); instead of checking every pair, store seen numbers in a dict so you only need one pass.

**Learn 2** (FAIL: 25 words or more)

> You're doing a nested loop to find pairs—instead, store seen numbers in a **hash table** so you can look up the complement in O(1) rather than rescanning.

**Learn 3** (FAIL: 25 words or more)

> Use a **dictionary** to store each number's value as the key and its index as the value—so you can check if `target - nums[i]` exists in O(1) instead of searching the rest of the array.

**Practice 1** (FAIL: 25 words or more)

> Your nested loop checks every pair, but you're doing redundant work—notice how for each `nums[i]`, you're searching through remaining elements to find a complement instead of just looking it up.

**Practice 2** (pass)

> Your nested loop is O(n²)—after checking `nums[i] + nums[j] == target`, think about storing values you've already seen so you can find the complement in one lookup instead.

**Practice 3** (FAIL: 25 words or more)

> Your nested loop checks every pair, but you're doing redundant work—when you find `nums[i]`, think about what complement you're searching for instead of scanning all remaining elements.

**Interview** (pass)

> Your nested loop checks every pair—what's the time complexity, and how would you reduce it by storing values you've already seen?

## valid-parentheses (hint, empty code)

```python
class Solution:
    def isValid(self, s: str) -> bool:
```

**Learn 1** (FAIL: 25 words or more)

> You need a way to match each closing bracket with its most recent opening bracket—think about what data structure lets you remember the last thing you saw.

**Learn 2** (pass)

> Use a **stack** — push opening brackets, pop and match them when you see closing ones.

**Learn 3** (pass)

> Use a **stack** to store opening brackets; when you see a closing bracket, check if the top matches its pair.

**Practice 1** (pass)

> Think about how you'd match each closing bracket with its most recent opening bracket.

**Practice 2** (pass)

> Start by thinking about how you'd track opening brackets so you can match them with closing ones later.

**Practice 3** (pass)

> You need a way to track opening brackets and match them against closing ones as you scan left to right through the string.

**Interview** (pass)

> When you encounter a closing bracket, how will you know which opening bracket it should match?

## best-time-to-buy-and-sell-stock (hint, partial code)

```python
class Solution:
    def maxProfit(self, prices: List[int]) -> int:
        lowest = prices[0]
        best = 0
        for price in prices:
```

**Learn 1** (pass)

> Track the minimum price you've seen so far, then update `best` when the profit from selling at the current `price` beats it.

**Learn 2** (pass)

> Track the lowest price seen so far and update `best` with the maximum profit from selling at the current `price`.

**Learn 3** (pass)

> You need a **single integer variable to track the maximum profit seen so far**; update it inside the loop by comparing `price - lowest` to `best`.

**Practice 1** (pass)

> Inside the loop, track what profit you'd make if you sold at the current price, then update `best` if that beats your record.

**Practice 2** (pass)

> You're tracking the lowest price seen so far—now update `best` by comparing it to the profit you'd make selling at the current `price`.

**Practice 3** (FAIL: 25 words or more)

> Your loop needs to track the best profit seen so far by comparing each `price` against `lowest`, then update `lowest` if you find a smaller one.

**Interview** (pass)

> What happens inside your loop—how do you plan to update `lowest` and `best` as you iterate through each price?

## contains-duplicate (hint, slow code)

```python
class Solution:
    def containsDuplicate(self, nums: List[int]) -> bool:
        for i in range(len(nums)):
            for j in range(i + 1, len(nums)):
                if nums[i] == nums[j]:
                    return True
        return False
```

**Learn 1** (FAIL: 25 words or more)

> Your nested loops check every pair, but you're doing O(n²) work when you could track seen numbers in a single pass using a structure that answers "have I seen this before?" in constant time.

**Learn 2** (FAIL: 25 words or more)

> Your nested loop is O(n²), which will time out on large inputs; use a **hash set** to track seen values in a single pass instead.

**Learn 3** (FAIL: 25 words or more)

> Use a **set** to track which numbers you've already seen; return True the moment you encounter a duplicate, because a set tells you instantly if a value exists.

**Practice 1** (pass)

> Your nested loop checks every pair, which works but is slow; think about whether you've already seen a number before you check it again.

**Practice 2** (FAIL: 25 words or more)

> Your nested loop checks every pair, which works but is slow for large arrays—think about whether you need to compare each element to all others, or if you could track what you've already seen.

**Practice 3** (FAIL: 25 words or more)

> Your nested loop checks every pair, which works but is slow; think about whether you need to compare `nums[i]` against all remaining elements or if you could track what you've already seen.

**Interview** (pass)

> Your nested loop checks every pair—what's the time complexity, and how does that scale against the constraint of up to 10^5 elements?

## valid-anagram (hint, buggy code)

```python
class Solution:
    def isAnagram(self, s: str, t: str) -> bool:
        count = {}
        for ch in s:
            count[ch] = count.get(ch, 0) + 1
        for ch in t:
            if count.get(ch, 0) == 0:
                return False
            count[ch] -= 1
        return True
```

Known bug: never compares lengths, so t may be missing letters that s has and still pass

**Learn 1** (FAIL: 25 words or more)

> Your logic catches missing or extra characters in `t`, but you're not checking whether `s` has leftover characters after processing `t`—what if `s` is longer?

**Learn 2** (FAIL: 25 words or more)

> Your logic counts characters correctly, but you're missing a final check: `return True` should verify that all counts are zero, since `t` could be longer than `s`.

**Learn 3** (FAIL: 25 words or more)

> Your `count` dict tracks character frequencies from `s`, but you never verify that `t` consumed all of them—you're missing a final check that every count reaches zero.

**Practice 1** (FAIL: 25 words or more)

> Your logic correctly checks if `t`'s characters exist in `s`, but you're not verifying that all counts in `count` reach zero by the end—what if `s` has leftover characters?

**Practice 2** (FAIL: 25 words or more)

> Your logic correctly builds and decrements the counts, but you're not checking whether all counts reached zero by the end—you only validated `t` against `s`.

**Practice 3** (pass)

> After you decrement each character in `t`, you need to verify that all counts ended at zero—`return True` doesn't check that yet.

**Interview** (FAIL: 25 words or more)

> What happens to your `count` dict after you finish iterating through `t`—could it still contain non-zero values, and if so, should that affect your answer?

## binary-search (hint, empty code)

```python
class Solution:
    def search(self, nums: List[int], target: int) -> int:
```

**Learn 1** (pass)

> You need two pointers to track the search range and repeatedly eliminate half the remaining candidates by comparing the middle element to your target.

**Learn 2** (pass)

> **Binary search** — maintain left and right pointers, compare the middle element to target, and eliminate half the search space each iteration.

**Learn 3** (FAIL: 25 words or more)

> You need a **dictionary mapping each value to its index**, so O(1) lookup lets you skip binary search—wait, that violates the O(log n) requirement; use **two pointers (left, right)** to maintain a search range, and repeatedly compare `nums[mid]` to `target` to shrink it.

**Practice 1** (pass)

> You need two pointers to track the search range and repeatedly narrow it by comparing the middle element to your target.

**Practice 2** (pass)

> You have a sorted array and need O(log n)—think about repeatedly cutting your search space in half by comparing `target` to the middle element.

**Practice 3** (pass)

> You need three variables to track boundaries and repeatedly narrow your search space by comparing `target` to the middle value.

**Interview** (pass)

> Walk me through how you'd use the sorted property and O(log n) requirement to narrow down where the target could be—what's your first move?

## climbing-stairs (hint, slow code)

```python
class Solution:
    def climbStairs(self, n: int) -> int:
        if n <= 2:
            return n
        return self.climbStairs(n - 1) + self.climbStairs(n - 2)
```

**Learn 1** (pass)

> Your recursion is correct, but it recalculates the same subproblems many times—store results you've already found to avoid redundant work.

**Learn 2** (pass)

> **Memoization** — your recursion recalculates the same subproblems (e.g., `climbStairs(3)` appears twice when solving `climbStairs(5)`), so cache results to avoid exponential calls.

**Learn 3** (pass)

> You need a **dictionary** to store already-computed results for each step count, so `self.climbStairs(n - 1)` doesn't recalculate the same values thousands of times.

**Practice 1** (pass)

> Your recursion recalculates the same subproblems many times—store results you've already computed to avoid redoing that work.

**Practice 2** (pass)

> Your recursion recalculates the same subproblems many times—store results you've already computed instead of recalculating them.

**Practice 3** (pass)

> Your recursion recalculates the same subproblems many times—store results you've already computed to avoid redoing that work.

**Interview** (pass)

> What happens to your recursion tree when n = 45—how many times do you recalculate the same subproblems?

## majority-element (hint, partial code)

```python
class Solution:
    def majorityElement(self, nums: List[int]) -> int:
        candidate, count = None, 0
        for num in nums:
            if count == 0:
```

**Learn 1** (pass)

> When `count == 0`, you need a new candidate — but after you pick one, what should `count` become so the next identical number increments it?

**Learn 2** (pass)

> **Boyer-Moore Voting Algorithm** — when the count drops to zero, switch candidates because the majority element will survive all cancellations.

**Learn 3** (FAIL: 25 words or more)

> Use a **hash map (dictionary)** to store each number as the key and its frequency as the value, then return the key with frequency greater than `n / 2`.

**Practice 1** (pass)

> When `count == 0`, you need to pick a new candidate—what should happen next?

**Practice 2** (pass)

> You've set up `candidate` and `count`—now think about what happens to `count` when you see the same number again versus a different one.

**Practice 3** (pass)

> Your `if count == 0:` block needs to set `candidate = num`, then handle what happens when `count` isn't zero—increment or decrement based on whether `num` matches `candidate`.

**Interview** (FAIL: 25 words or more)

> When `count` reaches zero and you pick a new candidate, what happens on the next iteration if that candidate appears again—does your logic correctly increment `count` to reflect it?

## move-zeroes (hint, buggy code)

```python
class Solution:
    def moveZeroes(self, nums: List[int]) -> None:
        """
        Do not return anything, modify nums in-place instead.
        """
        write = 0
        for read in range(len(nums)):
            if nums[read] > 0:
                nums[write], nums[read] = nums[read], nums[write]
                write += 1
```

Known bug: skips negative numbers, which are not zeroes

**Learn 1** (pass)

> Your condition `if nums[read] > 0:` only catches positive numbers, but you need to move *all* non-zero elements.

**Learn 2** (pass)

> Your condition `if nums[read] > 0:` only catches positive numbers, but you need to move all non-zero elements (including negatives).

**Learn 3** (pass)

> Your condition `if nums[read] > 0` only catches positive numbers, but you need to move *all* non-zero elements—including negative ones.

**Practice 1** (pass)

> Your condition `if nums[read] > 0` only handles positive numbers—what about negative non-zero values?

**Practice 2** (pass)

> Your condition `if nums[read] > 0:` skips negative numbers—you need to move all non-zero elements, not just positive ones.

**Practice 3** (pass)

> Your condition `if nums[read] > 0` only handles positive numbers—what about negative non-zeros?

**Interview** (pass)

> Your condition checks `if nums[read] > 0`, but what happens to negative numbers in your swap logic?

## single-number (hint, slow code)

```python
class Solution:
    def singleNumber(self, nums: List[int]) -> int:
        for num in nums:
            if nums.count(num) == 1:
                return num
```

**Learn 1** (FAIL: 25 words or more; more than one sentence)

> Your `nums.count(num)` approach works but violates the constant extra space rule—it rescans the array each time, making it O(n²) instead of O(n).
> 
> Think about an operation where `x op x = 0` and `x op 0 = x`, so pairs cancel out naturally.

**Learn 2** (pass)

> You're using `count()` inside a loop, which breaks the constant space and linear time requirements — think about XOR's property that `a ^ a = 0` and `a ^ 0 = a`.

**Learn 3** (FAIL: 25 words or more)

> You need a **single integer variable** to store the running XOR result, because XOR cancels paired numbers (a ^ a = 0) and leaves only the unpaired one.

**Practice 1** (FAIL: 25 words or more)

> Your `nums.count(num)` call scans the entire array for each element, violating the linear time requirement—think about an operator that can combine numbers so duplicates cancel out.

**Practice 2** (pass)

> Your `nums.count(num)` call repeats work you've already done—it recounts elements inside the loop, violating the linear time requirement.

**Practice 3** (pass)

> Your `nums.count(num)` call repeats work across the loop — think about what property lets you combine all numbers in a single pass instead.

**Interview** (pass)

> Your solution counts occurrences for every element—what's the time complexity of that approach, and does it meet the problem's linear requirement?

## reverse-linked-list (hint, empty code)

```python
# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next
class Solution:
    def reverseList(self, head: Optional[ListNode]) -> Optional[ListNode]:
```

**Learn 1** (FAIL: 25 words or more)

> To reverse a list, you need to flip the direction each node points—so think about how to redirect a node's `next` pointer to point *backward* instead of forward.

**Learn 2** (pass)

> You need a **stack** (or recursion's call stack) to process nodes in reverse order—push during traversal, pop to rebuild with flipped pointers.

**Learn 3** (FAIL: 25 words or more)

> You need a **dictionary mapping each node to the node that should point to it**, so you can rebuild links in reverse order after traversing the list.

**Practice 1** (pass)

> You need to track two things as you move through the list: the current node and the node that should come before it.

**Practice 2** (FAIL: 25 words or more)

> Start by thinking about what you need to track as you move through the list—specifically, what the current node's `next` pointer should point to after you've processed it.

**Practice 3** (FAIL: 25 words or more; names recursion)

> Your base case should return `head` when the list is empty or has one node; then think about what happens after you recursively reverse the rest.

**Interview** (pass)

> How would you describe the state you need to track as you move through the list—what pointers or values matter at each step?

## maximum-depth-of-binary-tree (hint, partial code)

```python
# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class Solution:
    def maxDepth(self, root: Optional[TreeNode]) -> int:
        if not root:
```

**Learn 1** (pass)

> When `root` is `None`, the depth is 0; otherwise, the depth is 1 plus the maximum depth of its subtrees.

**Learn 2** (pass)

> **Recursion** — each subtree's max depth builds from its children's depths, so return `1 + max(left, right)` after your base case.

**Learn 3** (FAIL: 25 words or more)

> Use a **queue** (list with popleft or deque) storing `(node, depth)` tuples, so you track each node's depth as you explore level-by-level—BFS naturally finds max depth by updating it when you hit a leaf.

**Practice 1** (pass)

> What does the depth equal when you reach a leaf node, and how do you combine depths from left and right subtrees?

**Practice 2** (pass)

> You've handled the base case—now think about what you return for each subtree and how you combine those results.

**Practice 3** (FAIL: 25 words or more)

> Your base case returns correctly for an empty tree—now make each recursive call on `root.left` and `root.right`, then combine them to find the longest path.

**Interview** (FAIL: 25 words or more)

> When `root` is `None`, what should the maximum depth be, and how does that base case connect to your recursive logic for a node that has children?

## merge-two-sorted-lists (hint, buggy code)

```python
# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next
class Solution:
    def mergeTwoLists(self, list1: Optional[ListNode], list2: Optional[ListNode]) -> Optional[ListNode]:
        dummy = tail = ListNode()
        while list1 and list2:
            if list1.val <= list2.val:
                tail.next, list1 = list1, list1.next
            else:
                tail.next, list2 = list2, list2.next
            tail = tail.next
        return dummy.next
```

Known bug: drops whatever is left in the longer list once the other runs out

**Learn 1** (pass)

> After your while loop exits, you've only merged nodes from whichever list ran out first — attach the remainder of the non-empty list to `tail.next`.

**Learn 2** (pass)

> You're not attaching the remaining list after one becomes empty—add `tail.next = list1 or list2` before the return.

**Learn 3** (pass)

> You're missing the tail after the loop—attach whichever list still has nodes left.

**Practice 1** (pass)

> You're not attaching the remaining nodes after the while loop exits.

**Practice 2** (pass)

> After the while loop exits, you're missing the step of attaching whichever list still has remaining nodes to `tail.next`.

**Practice 3** (pass)

> After the loop exits, `tail.next` is still `None`, but one of `list1` or `list2` might have remaining nodes—attach whichever one isn't empty.

**Interview** (pass)

> What happens to your `dummy.next` when one list is empty but the other still has nodes remaining after your while loop exits?

## missing-number (hint, empty code)

```python
class Solution:
    def missingNumber(self, nums: List[int]) -> int:
```

**Learn 1** (pass)

> You know the range [0, n] should sum to a specific value—compare that to what `nums` actually sums to.

**Learn 2** (FAIL: 25 words or more)

> You know the sum of all numbers in the range [0, n] should be a fixed value—use **XOR** or **math** to find what's missing by comparing expected vs. actual.

**Learn 3** (pass)

> A **set** stores the numbers present in `nums`; then iterate [0, n] and return the first integer not in that set.

**Practice 1** (FAIL: 25 words or more)

> You have n numbers in range [0, n], so their sum follows a predictable pattern—what should that sum be, and how does it compare to what you actually have?

**Practice 2** (FAIL: 25 words or more)

> You have n+1 numbers from 0 to n, so one is missing—what's the sum of all numbers that *should* be there, and how does it compare to the sum you actually have?

**Practice 3** (FAIL: 25 words or more)

> You know the range is [0, n] where n = len(nums); find what the sum of that complete range should be, then compare it to what you actually have.

**Interview** (FAIL: 25 words or more)

> When you have n numbers spanning a range [0, n], what's the mathematical relationship between the sum of all numbers that *should* be there versus what actually is?

## first-unique-character-in-a-string (hint, partial code)

```python
class Solution:
    def firstUniqChar(self, s: str) -> int:
        count = {}
        for ch in s:
            count[ch] = count.get(ch, 0) + 1
```

**Learn 1** (pass)

> You've counted each character's frequency—now iterate through `s` again to find the first one where `count[ch]` equals 1.

**Learn 2** (pass)

> You've counted each character's frequency—now loop through `s` again and return the index of the first character whose `count` is 1.

**Learn 3** (pass)

> You've counted frequencies correctly; now iterate through `s` again and return the index of the first character where `count[ch] == 1`.

**Practice 1** (pass)

> You've counted frequencies—now iterate through `s` again to find the first character where `count[ch]` equals 1.

**Practice 2** (pass)

> You've counted frequencies—now iterate through `s` again and return the index of the first character where `count[ch]` equals 1.

**Practice 3** (pass)

> You've counted each character's frequency—now iterate through `s` again to find the first character where `count[ch]` equals 1.

**Interview** (FAIL: 25 words or more)

> You've built the frequency map—now what's your plan for finding the *first* non-repeating character, and how will you preserve the original order of characters in the string?

## longest-substring-without-repeating-characters (hint, slow code)

```python
class Solution:
    def lengthOfLongestSubstring(self, s: str) -> int:
        best = 0
        for i in range(len(s)):
            for j in range(i, len(s)):
                if len(set(s[i:j + 1])) == j - i + 1:
                    best = max(best, j - i + 1)
        return best
```

**Learn 1** (FAIL: 25 words or more)

> Your brute force works, but you're checking every substring from scratch—you need to track *which character* caused a duplicate so you can skip ahead instead of restarting.

**Learn 2** (FAIL: 25 words or more)

> Your nested-loop approach checks every substring but rescans for duplicates each time; use a **sliding window** with a hash table to track characters in the current window and shrink it only when a duplicate appears.

**Learn 3** (FAIL: 25 words or more; more than one sentence)

> Your brute force approach is correct but slow—you're checking every substring twice. Use a **dict mapping each character to its most recent index**, and slide your left pointer forward when you hit a duplicate instead of restarting from scratch.

**Practice 1** (FAIL: 25 words or more)

> Your brute force works, but you're checking `len(set(s[i:j + 1])) == j - i + 1` inside the innermost loop — think about what happens once a duplicate appears and whether you need to keep looping through `j` for that `i`.

**Practice 2** (FAIL: 25 words or more)

> Your approach generates all substrings and checks validity—that works but is slow; think about whether you need to recheck the same characters repeatedly when you slide `j` forward.

**Practice 3** (FAIL: 25 words or more; more than one sentence)

> Your approach checks every substring but rebuilds `set(s[i:j + 1])` from scratch each time—that's expensive for large inputs. Think about maintaining what you've seen as you expand `j`, then shrinking from the left only when you hit a duplicate.

**Interview** (FAIL: names sliding window)

> Your brute force checks every substring—what's the time complexity, and do you think sliding window could do better by reusing work across iterations?

## 3sum (hint, buggy code)

```python
class Solution:
    def threeSum(self, nums: List[int]) -> List[List[int]]:
        nums.sort()
        result = []
        for i in range(len(nums) - 2):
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
```

Known bug: does not skip repeated first values, so the same triplet is returned more than once

**Learn 1** (FAIL: 25 words or more)

> You're skipping duplicates for `left` but not for `i` or when you find a zero-sum triplet; add a check after appending to skip duplicate `right` values too.

**Learn 2** (FAIL: 25 words or more)

> You're skipping duplicates for `left` after finding a triplet, but not for the outer loop's `i` or when `right` moves—add those checks to avoid duplicate triplets in your result.

**Learn 3** (FAIL: 25 words or more)

> You're skipping duplicates for `left` but not checking if `nums[i]` itself repeats—add a guard after the outer loop assigns `i` to avoid processing the same first number twice.

**Practice 1** (FAIL: 25 words or more)

> You're skipping duplicates for the left pointer after finding a match, but not for the outer loop's `i` or the right pointer—try handling those too.

**Practice 2** (pass)

> You're skipping duplicates for `left` after a match, but not checking if the outer loop itself encounters the same `nums[i]` twice.

**Practice 3** (FAIL: 25 words or more)

> Your outer loop skips duplicate values for `nums[i]`, but you never skip them when you first enter—add a check after `for i in range(len(nums) - 2):` to avoid processing the same `nums[i]` twice.

**Interview** (pass)

> What happens when `nums[i]` itself is a duplicate of the previous iteration's outer loop value—do you skip it, and if not, why should you?

## container-with-most-water (hint, empty code)

```python
class Solution:
    def maxArea(self, height: List[int]) -> int:
```

**Learn 1** (pass)

> You need to track the widest possible container first, then shrink it strategically by moving the pointer at the shorter wall inward.

**Learn 2** (FAIL: 25 words or more)

> Use two pointers starting at opposite ends of the array, moving the pointer at the shorter line inward each time—this shrinks width but gives the taller remaining line a chance at a larger area.

**Learn 3** (FAIL: 25 words or more)

> Use a **two-pointer list** storing `[left_index, right_index]` and update it whenever you find a container with greater area than your current max, so you can track which two lines form the answer.

**Practice 1** (FAIL: 25 words or more)

> The area between two lines depends on their distance apart and the shorter one's height—think about how to explore all distances efficiently without checking every pair.

**Practice 2** (FAIL: 25 words or more)

> Start with pointers at both ends of the array and calculate the area they form, then decide which pointer to move inward based on which height is smaller.

**Practice 3** (FAIL: 25 words or more)

> Start with pointers at both ends of the array, then repeatedly move the pointer pointing to the shorter line inward while tracking the maximum area.

**Interview** (pass)

> What's your strategy for avoiding checking every possible pair of lines?

## group-anagrams (hint, slow code)

```python
class Solution:
    def groupAnagrams(self, strs: List[str]) -> List[List[str]]:
        result = []
        for word in strs:
            for group in result:
                if sorted(group[0]) == sorted(word):
                    group.append(word)
                    break
            else:
                result.append([word])
        return result
```

**Learn 1** (FAIL: 25 words or more; names hash map)

> Your nested loop approach works but rescans and re-sorts existing groups; use a dictionary keyed by `sorted(word)` to map each anagram signature directly to its group in O(1) lookup instead.

**Learn 2** (pass)

> Your nested loop approach is O(n² log n); use a **hash map** keyed by sorted characters to group in one pass instead.

**Learn 3** (FAIL: 25 words or more)

> Use a **dictionary mapping sorted characters to a list of anagrams** — sort each word to create a key, then append it to the list at that key, because all anagrams produce identical sorted forms.

**Practice 1** (FAIL: 25 words or more)

> Your approach compares each word against existing groups, but you're sorting `group[0]` repeatedly—even for the same group you've already checked; use a key that lets you look up groups instantly instead of looping.

**Practice 2** (FAIL: 25 words or more)

> Your approach checks every existing group for each word, but you're sorting repeatedly—consider storing a canonical form once per word so you can look it up instantly.

**Practice 3** (FAIL: 25 words or more)

> Your approach works but rescans and re-sorts everything for each word; think about precomputing a consistent key for each word so you can look it up instantly instead of looping through `result`.

**Interview** (FAIL: 25 words or more; names hash map)

> What's the time complexity of your nested loop approach, and how does it compare to using a hash map where anagrams share the same key?

## maximum-subarray (hint, partial code)

```python
class Solution:
    def maxSubArray(self, nums: List[int]) -> int:
        best = current = nums[0]
        for num in nums[1:]:
```

**Learn 1** (FAIL: 25 words or more)

> At each step, decide whether to extend the current subarray by adding `num`, or start fresh from `num` alone—track whichever choice gives a larger sum.

**Learn 2** (FAIL: 25 words or more; more than one sentence)

> **Kadane's algorithm** — track the best sum ending *here* by deciding whether to extend the current subarray or start fresh.
> 
> At each `num`, update `current` to `max(num, current + num)`, then update `best`.

**Learn 3** (FAIL: 25 words or more)

> Use a single variable (not an array) to track the maximum sum *ending at the current position*, then update it by choosing: extend the previous sum or start fresh at this number.

**Practice 1** (pass)

> At each step, decide: should `current` include this `num`, or start fresh from it?

**Practice 2** (pass)

> You need to decide at each step whether to extend `current` or reset it—what comparison should you make with `num`?

**Practice 3** (pass)

> Inside the loop, decide whether to extend `current` with `num` or start fresh — then update `best`.

**Interview** (FAIL: 25 words or more)

> What's your strategy for updating `current` as you iterate—how do you decide whether to extend the existing subarray or start fresh from the next number?

## product-of-array-except-self (hint, buggy code)

```python
class Solution:
    def productExceptSelf(self, nums: List[int]) -> List[int]:
        n = len(nums)
        result = [1] * n
        before = 1
        for i in range(n):
            before *= nums[i]
            result[i] = before
        after = 1
        for i in range(n - 1, -1, -1):
            result[i] *= after
            after *= nums[i]
        return result
```

Known bug: multiplies nums[i] in before storing, so each element is included in its own product

**Learn 1** (pass)

> You're multiplying `before` into `result[i]` *after* updating it with `nums[i]`, so `result[i]` includes `nums[i]` itself—but you need the product *except* that element.

**Learn 2** (pass)

> You're computing prefix products correctly, but `result[i] = before` overwrites what should stay there—you need the prefix product *before* index i, not through it.

**Learn 3** (FAIL: 25 words or more)

> You're storing cumulative products in `result`, but you need two separate structures: one for all prefix products (left of each index) and one for all suffix products (right of each index), then multiply them together.

**Practice 1** (pass)

> Your first loop stores the running product *including* `nums[i]`, but `result[i]` should hold the product of everything *before* position `i`.

**Practice 2** (pass)

> Your first loop stores the product of all elements *up to and including* `nums[i]`, but `result[i]` should exclude `nums[i]` itself—shift when you assign.

**Practice 3** (pass)

> Your `result[i] = before` step stores the product of all elements *up to and including* `nums[i]`, but you need the product of all elements *before* `nums[i]`.

**Interview** (pass)

> Walk me through your first loop: what does `result[i]` actually contain after you assign `result[i] = before`?

## search-in-rotated-sorted-array (hint, slow code)

```python
class Solution:
    def search(self, nums: List[int], target: int) -> int:
        for i, num in enumerate(nums):
            if num == target:
                return i
        return -1
```

**Learn 1** (FAIL: 25 words or more)

> Your linear scan ignores the O(log n) requirement—you need to identify which half of the array is sorted, then decide which half contains the target.

**Learn 2** (FAIL: 25 words or more; more than one sentence)

> You need **binary search**, not linear iteration—your loop is O(n), but the constraint demands O(log n).
> 
> The key insight: even though the array is rotated, one half is always sorted; check which half holds the target, then eliminate the other.

**Learn 3** (FAIL: 25 words or more)

> Use a **dictionary mapping each value to its index** — store every num as a key during a single pass, so lookup becomes O(1) instead of O(n).

**Practice 1** (pass)

> Your loop is O(n), but the problem requires O(log n)—you need to exploit that one half of the array is always sorted.

**Practice 2** (FAIL: 25 words or more)

> Your loop is O(n), but the problem requires O(log n)—you need to use the sorted structure to eliminate half the search space with each step.

**Practice 3** (pass)

> Your loop is O(n), but you need O(log n)—use `left` and `right` pointers to eliminate half the search space each iteration.

**Interview** (pass)

> What's the runtime of your current approach, and how does it compare to what the problem requires?

## find-minimum-in-rotated-sorted-array (hint, empty code)

```python
class Solution:
    def findMin(self, nums: List[int]) -> int:
```

**Learn 1** (FAIL: 25 words or more)

> You need to find where the sorted sequence "breaks" — where a larger number is followed by a smaller one, since that's where the rotation happened.

**Learn 2** (pass)

> **Binary search** — the O(log n) requirement and sorted-then-rotated structure mean you shrink the search space by half each iteration, not scan linearly.

**Learn 3** (pass)

> Use binary search with `left` and `right` pointers; store the `mid` index to compare which half contains the rotation point where the minimum lies.

**Practice 1** (pass)

> The array has two sorted segments—find which side contains the minimum by comparing endpoints to `nums[mid]`.

**Practice 2** (FAIL: 25 words or more)

> Start by thinking about what tells you which half of the array contains the minimum: compare `nums[left]`, `nums[mid]`, and `nums[right]` to decide where the rotation point lies.

**Practice 3** (FAIL: 25 words or more)

> You need a loop that narrows `left` and `right` pointers by comparing the middle element to the boundaries and deciding which half contains the minimum.

**Interview** (pass)

> What's your plan for identifying which half of the array contains the rotation point where the minimum lies?

## coin-change (hint, partial code)

```python
class Solution:
    def coinChange(self, coins: List[int], amount: int) -> int:
        fewest = [0] + [float('inf')] * amount
        for total in range(1, amount + 1):
            for coin in coins:
```

**Learn 1** (pass)

> You need to check whether `coin` fits into `total`, then update `fewest[total]` by comparing it to `fewest[total - coin] + 1`.

**Learn 2** (FAIL: 25 words or more; more than one sentence)

> **Dynamic Programming** — build up from smaller amounts to `amount` by tracking the minimum coins needed at each step.
> 
> For each `total`, consider using each `coin` and check `fewest[total - coin]` to decide the best choice.

**Learn 3** (FAIL: 25 words or more)

> Use a list indexed by amount: `fewest[i]` stores the minimum coins needed to make amount `i`, so update each total by taking the minimum of skipping or using a coin.

**Practice 1** (pass)

> Inside the loop, consider what happens when `coin` is small enough to subtract from `total`—what prior state in `fewest` should you check?

**Practice 2** (FAIL: 25 words or more)

> You've built `fewest` correctly; now inside the nested loop, check if you can use the current `coin` to reach `total`, and update `fewest[total]` with the minimum coins needed.

**Practice 3** (pass)

> Your loop over `coin` needs to check if using that coin gets you to `total`, then update `fewest[total]` with the minimum count.

**Interview** (FAIL: 25 words or more)

> What condition do you need to check before using a coin at value `total`, and why would skipping that check cause your solution to fail on amount = 3 with coins = [2]?

## house-robber (hint, slow code)

```python
class Solution:
    def rob(self, nums: List[int]) -> int:
        def best_from(i):
            if i >= len(nums):
                return 0
            return max(nums[i] + best_from(i + 2), best_from(i + 1))
        return best_from(0)
```

**Learn 1** (FAIL: names dynamic programming)

> Your recursive logic is correct, but you're recalculating the same subproblems many times—memoize the results of `best_from(i)` to avoid redundant work.

**Learn 2** (pass)

> Your recursive logic is sound, but you're recalculating `best_from(i)` many times—use **memoization** to cache results so each index is solved once, not repeatedly.

**Learn 3** (FAIL: 25 words or more)

> You're recalculating the same subproblems repeatedly—use a **dictionary mapping each index to its maximum robbery amount from that house onward**, which memoization will fill as you recurse.

**Practice 1** (pass)

> Your recursive logic is correct, but you're recalculating the same subproblems many times—`best_from(2)` gets called repeatedly from different branches.

**Practice 2** (pass)

> Your recursive logic is correct, but you're recalculating the same subproblems many times—`best_from(2)` gets called repeatedly from different branches.

**Practice 3** (pass)

> Your recursive approach recalculates the same subproblems many times—`best_from(2)` gets called repeatedly from different branches, so store results instead of recomputing.

**Interview** (pass)

> What's the time complexity of calling `best_from(i)` multiple times with the same index value?

## number-of-islands (hint, buggy code)

```python
class Solution:
    def numIslands(self, grid: List[List[str]]) -> int:
        rows, cols = len(grid), len(grid[0])
        def sink(r, c):
            if r < 0 or r > rows or c < 0 or c >= cols or grid[r][c] != '1':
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
```

Known bug: r > rows lets r equal rows, which reads past the last row

**Learn 1** (pass)

> Your boundary check `r > rows` should be `r >= rows` because valid row indices go from 0 to rows−1.

**Learn 2** (pass)

> Your boundary check `r > rows` should be `r >= rows` — you're allowing an out-of-bounds row to slip through.

**Learn 3** (pass)

> You're checking `r > rows` when you should check `r >= rows` — that boundary lets one invalid row through before rejecting it.

**Practice 1** (pass)

> Your boundary check `r > rows` should be `r >= rows` — you're allowing one row past the grid.

**Practice 2** (pass)

> Your boundary check `r > rows` should be `r >= rows` — you're allowing access to an out-of-bounds row.

**Practice 3** (pass)

> Your boundary check `r > rows` should be `r >= rows` to avoid accessing an invalid row.

**Interview** (pass)

> In your boundary check `r < 0 or r > rows`, why are you using `>` instead of `>=`?

## rotting-oranges (hint, empty code)

```python
class Solution:
    def orangesRotting(self, grid: List[List[int]]) -> int:
```

**Learn 1** (FAIL: 25 words or more; names queue)

> You need to track all rotten oranges at the start and spread outward level-by-level, so a queue captures the simultaneous rotting that happens each minute.

**Learn 2** (FAIL: 25 words or more)

> This is a multi-source shortest path problem — use **BFS** to spread rot from all rotten oranges simultaneously, tracking the time each fresh orange gets infected.

**Learn 3** (FAIL: 25 words or more)

> Use a **queue** to store the positions (row, column) of all rotten oranges at the start, so you can process them level-by-level and track how many minutes each layer of freshly-rotted oranges takes.

**Practice 1** (pass)

> Start by counting fresh oranges and collecting all rotten ones — you need to know when you're done and where rotting spreads from.

**Practice 2** (FAIL: 25 words or more)

> Start by counting fresh oranges and collecting the positions of all rotten ones—you'll need both to know when you're done and where to begin spreading.

**Practice 3** (pass)

> Start by collecting all rotten oranges and counting fresh ones in a single pass through the grid.

**Interview** (pass)

> What data structure would let you process all rotten oranges at the same "time step" before moving to the next minute?

## course-schedule (hint, partial code)

```python
class Solution:
    def canFinish(self, numCourses: int, prerequisites: List[List[int]]) -> bool:
        unlocks = [[] for _ in range(numCourses)]
        needs = [0] * numCourses
        for course, pre in prerequisites:
            unlocks[pre].append(course)
            needs[course] += 1
        ready = [c for c in range(numCourses) if needs[c] == 0]
        done = 0
```

**Learn 1** (pass)

> You've built the graph and found courses with no prerequisites—now process them by removing their dependents' needs, tracking how many courses you actually complete.

**Learn 2** (FAIL: 25 words or more; more than one sentence)

> You're building for **topological sort via Kahn's algorithm (BFS)** — detect cycles by checking if all courses can be taken when prerequisites are satisfied.
> 
> Process each course in `ready`, decrement dependents' `needs`, and move newly-ready courses to `ready`; if `done` never reaches `numCourses`, a cycle exists.

**Learn 3** (FAIL: 25 words or more)

> Use a **queue** to store courses with no prerequisites — process each one, decrement dependent courses' prerequisite counts, and add newly ready courses back to the queue until it empties, because you need to simulate taking courses in dependency order to detect cycles.

**Practice 1** (pass)

> You've built the foundation correctly—now process `ready` courses and update what becomes available as you go, tracking whether you finish all of them.

**Practice 2** (FAIL: 25 words or more)

> You've built `ready` with courses that have no prerequisites—now process them to knock down the `needs` count for dependent courses, and check if `done` reaches `numCourses`.

**Practice 3** (pass)

> You've built `ready` correctly, but `done` just sits there—you need to process the courses in `ready` and update what becomes unblocked as you go.

**Interview** (pass)

> What happens to `done` after you initialize it, and how does processing `ready` courses change whether you can complete all `numCourses`?

## kth-largest-element-in-an-array (hint, buggy code)

```python
class Solution:
    def findKthLargest(self, nums: List[int], k: int) -> int:
        heap = []
        for num in nums:
            heapq.heappush(heap, num)
            if len(heap) >= k:
                heapq.heappop(heap)
        return heap[0]
```

Known bug: keeps only k - 1 elements, so it returns the wrong rank

**Learn 1** (FAIL: 25 words or more)

> Your heap maintains exactly `k` elements, but you're popping when `len(heap) >= k`—try popping only when it *exceeds* k to keep the smallest of the k largest on top.

**Learn 2** (FAIL: 25 words or more)

> You're using a **min-heap of size k** — the smallest element in that heap is your answer, but only if you're maintaining the right invariant: keep the `k` largest elements, discard the rest.

**Learn 3** (FAIL: 25 words or more)

> You're using a min-heap, but `heap[0]` after popping returns the smallest element in that heap—not the kth largest overall; use a max-heap (negate values) so the top stays your answer.

**Practice 1** (pass)

> Your heap maintains size `k`, but you're popping when `len(heap) >= k`—shouldn't you pop *after* you've added the element?

**Practice 2** (pass)

> Your heap maintains size `k`, but you're popping *before* checking if the heap is full — reconsider when you should pop.

**Practice 3** (FAIL: 25 words or more)

> Your `heap` is staying at size `k`, but you're popping *before* checking if the heap is full enough to guarantee `heap[0]` holds what you need.

**Interview** (FAIL: 25 words or more)

> Your heap maintains k elements by popping when the size exceeds k—what invariant does that preserve, and does `heap[0]` reliably give you the kth largest?

## top-k-frequent-elements (hint, empty code)

```python
class Solution:
    def topKFrequent(self, nums: List[int], k: int) -> List[int]:
```

**Learn 1** (FAIL: names hash map)

> You need to count how often each number appears—a dict with elements as keys and frequencies as values will let you rank them.

**Learn 2** (pass)

> **Hash table + heap (or bucket sort):** count frequencies first, then extract the k largest—a frequency-selection problem, not a full sort.

**Learn 3** (FAIL: 25 words or more)

> Use a **hash map** to store each number as a key and its frequency as the value, so you can count occurrences in one pass.

**Practice 1** (pass)

> Start by counting how many times each number appears in `nums`.

**Practice 2** (pass)

> Start by counting how many times each number appears in `nums`.

**Practice 3** (pass)

> Build a map of each number to how many times it appears, then extract the k elements with the highest counts.

**Interview** (pass)

> What's your first step—how will you identify which elements appear most often?

## daily-temperatures (hint, slow code)

```python
class Solution:
    def dailyTemperatures(self, temperatures: List[int]) -> List[int]:
        answer = [0] * len(temperatures)
        for i in range(len(temperatures)):
            for j in range(i + 1, len(temperatures)):
                if temperatures[j] > temperatures[i]:
                    answer[i] = j - i
                    break
        return answer
```

**Learn 1** (FAIL: 25 words or more; names stack)

> Your nested loop is O(n²)—you're rechecking earlier days even after finding their answer; use a stack to remember *unmatched* days and pop them when you find a warmer temperature.

**Learn 2** (FAIL: 25 words or more)

> Your nested loop is O(n²) in the worst case; use a **monotonic stack** to process temperatures right-to-left, so each day's answer depends only on days you've already solved.

**Learn 3** (FAIL: 25 words or more)

> A **stack storing indices** (not temperatures) lets you match each day with its warmer future in one pass, because you can pop unmatched days when you find a warmer one.

**Practice 1** (FAIL: 25 words or more)

> Your nested loop scans forward from each day, which works but rescans the same future days repeatedly—think about whether you could process temperatures backward and reuse information you've already computed.

**Practice 2** (FAIL: 25 words or more)

> Your nested loop scans forward for each day, which works but is O(n²)—think about how you could process temperatures from *right to left* instead, remembering warmer days you've already seen.

**Practice 3** (FAIL: 25 words or more)

> Your nested loop works but rescans from the start for every day—you need to process temperatures from right to left so you already know future answers when you reach each day.

**Interview** (FAIL: 25 words or more; names stack)

> Your nested loop solution works, but what's the time complexity when every day gets colder—and how does that compare to what a stack approach could achieve?

## koko-eating-bananas (hint, partial code)

```python
class Solution:
    def minEatingSpeed(self, piles: List[int], h: int) -> int:
        low, high = 1, max(piles)
        while low < high:
            speed = (low + high) // 2
            hours = sum((pile + speed - 1) // speed for pile in piles)
```

**Learn 1** (pass)

> You have the binary search bounds and time calculation—now decide: if `hours` exceeds `h`, should you search faster speeds or slower ones?

**Learn 2** (FAIL: 25 words or more)

> You're using binary search correctly, but after calculating `hours`, you need to adjust `low` or `high` based on whether that speed is fast enough — compare `hours` to `h` and move your search boundaries.

**Learn 3** (FAIL: 25 words or more)

> You need a **dictionary mapping each speed to the total hours required** — store the hours calculation result so you can compare it against `h` and adjust your binary search bounds.

**Practice 1** (pass)

> You've calculated `hours` for a candidate speed, but haven't decided whether to search faster or slower based on that result.

**Practice 2** (pass)

> You've calculated `hours` for a given `speed`, but you're not updating `low` or `high` based on whether that speed works.

**Practice 3** (pass)

> Your `hours` calculation is correct, but you need to compare it against `h` and adjust your search bounds accordingly.

**Interview** (pass)

> Your binary search setup looks right—what happens after you calculate `hours`, and how does that value determine whether you should search slower or faster?

## subarray-sum-equals-k (hint, buggy code)

```python
class Solution:
    def subarraySum(self, nums: List[int], k: int) -> int:
        seen = {}
        total = count = 0
        for num in nums:
            total += num
            count += seen.get(total - k, 0)
            seen[total] = seen.get(total, 0) + 1
        return count
```

Known bug: without an entry for sum 0, subarrays starting at index 0 are missed

**Learn 1** (FAIL: 25 words or more)

> Your logic is sound—you're tracking prefix sums and counting matches—but walk through it with `nums = [1,1,1], k = 2` to verify `seen` holds what you expect at each step.

**Learn 2** (FAIL: 25 words or more)

> Your solution uses **prefix sum with a hash map** — tracking cumulative sums to avoid recalculating subarrays, since `total - k` tells you if a matching subarray ended here.

**Learn 3** (FAIL: 25 words or more)

> You've built the right structure — a **hash map storing cumulative sum frequencies** — because finding subarrays with sum k reduces to: "how many times have I seen `current_sum - k` before?"

**Practice 1** (FAIL: 25 words or more)

> Your logic for counting matches is solid, but think about what `total - k` represents—why does finding that value in `seen` tell you how many subarrays end at the current position with sum k?

**Practice 2** (FAIL: 25 words or more)

> Your logic is sound—you're tracking cumulative sums and checking for a match—but trace through Example 1 `[1,1,1], k=2` step-by-step to see if `seen` has the right initial state when you first check `seen.get(total - k, 0)`.

**Practice 3** (pass)

> Your logic for tracking and querying is sound—but `seen` needs to account for the empty prefix (sum = 0) before the loop starts.

**Interview** (FAIL: 25 words or more)

> Your prefix sum logic is sound—walk me through: when you do `count += seen.get(total - k, 0)`, what are you actually counting, and why does that number of *previous* prefix sums tell you how many subarrays end at the current position with sum k?

## longest-consecutive-sequence (hint, slow code)

```python
class Solution:
    def longestConsecutive(self, nums: List[int]) -> int:
        best = 0
        for num in nums:
            length = 1
            while num + length in nums:
                length += 1
            best = max(best, length)
        return best
```

**Learn 1** (FAIL: names hash set)

> Your `while num + length in nums` checks membership in a list every iteration, which is O(n) per check—convert `nums` to a set first so lookup is O(1).

**Learn 2** (FAIL: 25 words or more)

> Your `while num + length in nums` checks membership in a list every iteration — convert `nums` to a **set** so lookups are O(1) instead of O(n), making the whole algorithm O(n).

**Learn 3** (FAIL: 25 words or more)

> Your `while num + length in nums` checks membership in a list every iteration, which is O(n) per check—use a **set** to store all numbers instead, so lookups are O(1).

**Practice 1** (pass)

> Your `while num + length in nums` checks membership in a list every iteration, which is O(n) per check—making the whole solution O(n²) instead of O(n).

**Practice 2** (pass)

> Checking `num + length in nums` repeatedly is O(n) per number—you're doing O(n²) work instead of O(n).

**Practice 3** (pass)

> Your `while num + length in nums` checks membership in a list every iteration, which is O(n) per lookup—making the whole solution O(n²) instead of O(n).

**Interview** (pass)

> What's the time complexity of checking `num + length in nums` inside your while loop, and how does that affect your overall runtime?

## jump-game (hint, empty code)

```python
class Solution:
    def canJump(self, nums: List[int]) -> bool:
```

**Learn 1** (pass)

> You need to track the farthest index you can reach as you move forward, stopping when you can't go any farther.

**Learn 2** (pass)

> **Greedy** — track the furthest index you can reach as you iterate left-to-right, and check if you ever can't go further.

**Learn 3** (FAIL: 25 words or more)

> Use a **greedy variable** to track the furthest index you can reach as you iterate left-to-right, updating it with `max(furthest, i + nums[i])` at each step — this avoids revisiting positions and runs in O(n) time.

**Practice 1** (pass)

> Track the furthest index you can reach as you iterate through the array—if you ever can't move forward from your current position, you're stuck.

**Practice 2** (pass)

> The editor is empty, so start by tracking the furthest index you can currently reach as you iterate through the array.

**Practice 3** (pass)

> Track the furthest index you can reach as you iterate through `nums`, and check whether you can ever move past it.

**Interview** (FAIL: 25 words or more)

> Walk me through your approach: what state do you need to track as you move through the array, and how does each element tell you whether the next positions remain reachable?

## merge-intervals (hint, partial code)

```python
class Solution:
    def merge(self, intervals: List[List[int]]) -> List[List[int]]:
        intervals.sort()
        merged = [intervals[0]]
        for start, end in intervals[1:]:
            if start <= merged[-1][1]:
```

**Learn 1** (pass)

> When `start <= merged[-1][1]`, update the end of the last merged interval to `max(end, merged[-1][1])` instead of adding a new one.

**Learn 2** (pass)

> You're on the right track with sorting—now when `start <= merged[-1][1]`, extend the last interval's end to `max(end, merged[-1][1])` rather than adding a new one.

**Learn 3** (FAIL: 25 words or more)

> You need a **list of lists** to store merged intervals, where each inner list holds `[start, end]` of a merged region — this lets you update the last interval's end when overlaps occur.

**Practice 1** (pass)

> When `start <= merged[-1][1]`, you need to extend the end of the last merged interval—what should the new end be?

**Practice 2** (pass)

> When `start <= merged[-1][1]`, you need to extend the end of the current merged interval — what should the new end be?

**Practice 3** (FAIL: 25 words or more)

> Your condition checks overlap correctly, but you need to handle what happens inside that `if` block — update the end of the last merged interval to be the maximum of its current end and the new `end`.

**Interview** (FAIL: 25 words or more)

> When `start <= merged[-1][1]`, what should happen to the end value of the interval you're currently merging—do you need to compare it against the merged interval's end, or just blindly extend?

## unique-paths (hint, slow code)

```python
class Solution:
    def uniquePaths(self, m: int, n: int) -> int:
        if m == 1 or n == 1:
            return 1
        return self.uniquePaths(m - 1, n) + self.uniquePaths(m, n - 1)
```

**Learn 1** (FAIL: names dynamic programming)

> Your recursion recalculates the same subproblems many times—memoize `(m, n)` pairs to avoid exponential blowup, since you'll see `uniquePaths(2, 3)` from multiple call paths.

**Learn 2** (FAIL: 25 words or more)

> Your recursion recomputes the same subproblems millions of times; you need **memoization** to cache results so each (m, n) pair is solved once instead of exponentially many times.

**Learn 3** (FAIL: 25 words or more)

> You're recalculating the same subproblems repeatedly—use a **2D DP table** storing path counts at each cell, because each cell's value is the sum of paths from above and left.

**Practice 1** (pass)

> Your recursion recalculates the same (m, n) pairs repeatedly—store results to avoid recomputing them.

**Practice 2** (pass)

> Your recursion recalculates the same (m, n) pairs repeatedly—`uniquePaths(2, 2)` gets called many times—making this exponentially slow; store results you've already computed.

**Practice 3** (pass)

> Your recursive calls will recalculate the same subproblems many times—you need to store results you've already computed so you don't recompute them.

**Interview** (pass)

> Your recursion recalculates the same (m, n) pairs repeatedly—how many times would `uniquePaths(2, 2)` get called for m=3, n=7?

## longest-common-subsequence (hint, buggy code)

```python
class Solution:
    def longestCommonSubsequence(self, text1: str, text2: str) -> int:
        rows, cols = len(text1), len(text2)
        dp = [[0] * (cols + 1) for _ in range(rows + 1)]
        for i in range(1, rows + 1):
            for j in range(1, cols + 1):
                if text1[i - 1] == text2[j - 1]:
                    dp[i][j] = dp[i - 1][j - 1] + 1
                else:
                    dp[i][j] = 0
        return dp[rows][cols]
```

Known bug: resets to 0 on a mismatch, which measures a common substring, not a subsequence

**Learn 1** (pass)

> When characters don't match, `dp[i][j] = 0` discards all prior progress—you need to carry forward the best result from either excluding text1[i-1] or text2[j-1].

**Learn 2** (pass)

> When characters don't match, `dp[i][j] = 0` discards all prior progress—you need to carry forward the best LCS found so far in either direction.

**Learn 3** (pass)

> When characters don't match, `dp[i][j] = 0` discards all prior progress; instead, take the maximum of the two directions you could have come from.

**Practice 1** (FAIL: 25 words or more)

> When characters don't match, you're setting `dp[i][j] = 0`, but you should consider the best result from either skipping the current character in text1 or skipping it in text2.

**Practice 2** (pass)

> When characters don't match, `dp[i][j] = 0` discards all prior progress—but you should consider what you've already found in the cells around it.

**Practice 3** (FAIL: 25 words or more)

> When characters don't match, `dp[i][j] = 0` discards all prior progress; instead, it should take the best result from either skipping text1's current character or skipping text2's.

**Interview** (FAIL: 25 words or more)

> When characters don't match in your else branch, why are you setting `dp[i][j] = 0` instead of considering the LCS found by skipping one character from either string?

## word-break (hint, empty code)

```python
class Solution:
    def wordBreak(self, s: str, wordDict: List[str]) -> bool:
```

**Learn 1** (FAIL: 25 words or more)

> You need to track which positions in the string can be the start of a valid segmentation, so think about how to build that knowledge forward from position 0.

**Learn 2** (pass)

> **Dynamic programming** — build up from position 0, tracking which indices you can reach using only dictionary words.

**Learn 3** (FAIL: 25 words or more)

> Use a **boolean array** indexed by position in `s`, where `dp[i]` stores whether `s[0:i]` can be segmented — because you need to track which prefixes are valid to build up to the full string.

**Practice 1** (pass)

> Think about what state you need to track as you move through the string — which positions have you confirmed can be segmented so far?

**Practice 2** (FAIL: 25 words or more)

> Start by thinking about how to check if a prefix of `s` matches a word in `wordDict`, then build up from position 0 to the end of the string.

**Practice 3** (pass)

> You need a way to track which positions in `s` can be the start of a valid segmentation—build that bottom-up from index 0.

**Interview** (FAIL: 25 words or more)

> Before you code: what subproblems would you solve to build up to whether the full string `s` can be segmented, and how would you know you've solved a subproblem?

## decode-ways (hint, slow code)

```python
class Solution:
    def numDecodings(self, s: str) -> int:
        if not s:
            return 1
        if s[0] == '0':
            return 0
        ways = self.numDecodings(s[1:])
        if len(s) > 1 and int(s[:2]) <= 26:
            ways += self.numDecodings(s[2:])
        return ways
```

**Learn 1** (FAIL: names dynamic programming)

> Your recursion recalculates the same subproblems many times—memoize the result for each substring to avoid exponential work.

**Learn 2** (FAIL: 25 words or more)

> Your recursion recalculates the same substrings repeatedly—use memoization to cache results by string suffix, or switch to bottom-up DP building from the end of `s`.

**Learn 3** (FAIL: 25 words or more)

> You're recalculating the same subproblems repeatedly—use a **dictionary mapping each index to the number of ways to decode from that point forward**, so you compute each suffix only once.

**Practice 1** (pass)

> Your recursion recalculates the same subproblems many times—for "12", you're solving `numDecodings("2")` and `numDecodings("")` repeatedly across different branches.

**Practice 2** (FAIL: 25 words or more; more than one sentence)

> Your recursive approach recalculates the same subproblems many times—`numDecodings(s[1:])` and `numDecodings(s[2:])` will both eventually compute `numDecodings(s[3:])` again, making this exponentially slow.
> 
> Store results as you compute them so you don't recompute the same suffix twice.

**Practice 3** (FAIL: 25 words or more; more than one sentence)

> Your recursive calls recalculate the same subproblems repeatedly—`numDecodings(s[1:])` for "226" and `numDecodings(s[2:])` for "22" both end up solving "6" from scratch multiple times. Store results as you compute them.

**Interview** (pass)

> What's the time complexity of your recursive solution, and how many times are you solving the same subproblems?

## validate-binary-search-tree (hint, partial code)

```python
# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class Solution:
    def isValidBST(self, root: Optional[TreeNode]) -> bool:
        def valid(node, low, high):
            if not node:
                return True
```

**Learn 1** (pass)

> You need to check whether the current node's value falls within the valid range `(low, high)` before recursing into its children.

**Learn 2** (pass)

> You're on the right track with `valid(node, low, high)`—now check if `node.val` is within the bounds, then recurse on children with *updated* bounds.

**Learn 3** (pass)

> Use a tuple `(min_bound, max_bound)` on a stack to track the valid range each node must fall into as you traverse.

**Practice 1** (pass)

> You're on the right track with `low` and `high` bounds—now check if the current node's value actually respects them before recursing.

**Practice 2** (pass)

> You've set up the right signature with `low` and `high` bounds—now check whether `node.val` actually respects them before recursing.

**Practice 3** (pass)

> Your `valid` function needs to check whether `node.val` stays within the `low` and `high` bounds, then recurse on its children with updated bounds.

**Interview** (FAIL: 25 words or more)

> When you recurse into the left subtree, what constraint should that subtree's values satisfy — and how will you enforce it through your `low` and `high` parameters?

## binary-tree-level-order-traversal (hint, buggy code)

```python
# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class Solution:
    def levelOrder(self, root: Optional[TreeNode]) -> List[List[int]]:
        if not root:
            return []
        result = []
        level = [root]
        while level:
            result.append([node.val for node in level])
            level = [child for node in level for child in (node.right, node.left) if child]
        return result
```

Known bug: visits each level right to left

**Learn 1** (FAIL: 25 words or more)

> Your loop structure is right, but `level = [child for node in level for child in (node.right, node.left) if child]` builds the next level all at once—you need to process nodes one at a time to keep them truly level-ordered.

**Learn 2** (FAIL: 25 words or more)

> You're using a list and rebuilding it each loop, but **queue** (FIFO) is the idiomatic tool for BFS—it makes the per-level logic clearer and more efficient.

**Learn 3** (FAIL: 25 words or more)

> You're doing level-order traversal correctly, but `level = [child for node in level for child in (node.right, node.left) if child]` builds the next level as a list—use a **queue** (like `collections.deque`) to process nodes one at a time and track level boundaries cleanly.

**Practice 1** (pass)

> Your `level` list correctly gathers all nodes at each depth, but the order within each level matters—check whether `(node.right, node.left)` visits children left-to-right.

**Practice 2** (pass)

> Your order of children in the list comprehension `(node.right, node.left)` doesn't match left-to-right traversal.

**Practice 3** (pass)

> Your child-collection line `[child for node in level for child in (node.right, node.left) if child]` processes children in the wrong order.

**Interview** (pass)

> In your line `level = [child for node in level for child in (node.right, node.left) if child]`, why are you iterating through `node.right` before `node.left`?

## longest-increasing-subsequence (hint, empty code)

```python
class Solution:
    def lengthOfLIS(self, nums: List[int]) -> int:
```

**Learn 1** (pass)

> You need to track the longest increasing subsequence *ending at each position*, so you can build on that when you encounter each new number.

**Learn 2** (pass)

> **Dynamic Programming** — track the longest sequence ending at each position, then update it whenever you find a smaller previous element.

**Learn 3** (FAIL: 25 words or more)

> You need a **list of tail values**, where `tails[i]` stores the smallest ending number of all increasing subsequences of length `i+1`, so binary search can find where each new number fits.

**Practice 1** (FAIL: 25 words or more)

> Start by thinking about what you need to track as you iterate through each number: what information from previous numbers helps you decide the longest increasing sequence ending at the current one?

**Practice 2** (FAIL: 25 words or more)

> Start by thinking about what you need to track as you iterate through each number: what information from the past helps you decide the longest sequence ending at the current position?

**Practice 3** (pass)

> You need a way to track the smallest ending value for each possible subsequence length as you iterate through `nums`.

**Interview** (FAIL: names binary search, dynamic programming)

> What's your plan — are you thinking dynamic programming where each position tracks its own longest subsequence, or binary search on something you're maintaining?

## spiral-matrix (hint, partial code)

```python
class Solution:
    def spiralOrder(self, matrix: List[List[int]]) -> List[int]:
        result = []
        top, bottom, left, right = 0, len(matrix) - 1, 0, len(matrix[0]) - 1
        while top <= bottom and left <= right:
            for c in range(left, right + 1):
                result.append(matrix[top][c])
            top += 1
            for r in range(top, bottom + 1):
                result.append(matrix[r][right])
            right -= 1
```

**Learn 1** (FAIL: 25 words or more)

> You're traversing right and down correctly, but after moving `right`, you need to complete the spiral by going left and then up—add those two loops before the next iteration.

**Learn 2** (FAIL: 25 words or more)

> You've nailed the top and right traversals—now complete the spiral by traversing the bottom row *leftward* and the left column *upward*, checking bounds before each to avoid duplicates.

**Learn 3** (FAIL: 25 words or more)

> You're traversing three boundaries correctly, but after `right -= 1` you need to handle the bottom row and left column before looping again—add those two loops to complete one full spiral.

**Practice 1** (pass)

> You've traced right and down; now think about what happens after `right -= 1`—you still need to traverse back left and up to complete the spiral.

**Practice 2** (FAIL: 25 words or more)

> You've traversed top, right, and started shrinking boundaries—now add the bottom row (right to left) and left column (bottom to top) before the loop repeats.

**Practice 3** (FAIL: 25 words or more)

> You've traversed the top row and right column, but after `right -= 1` you need to handle the bottom row and left column before the loop repeats.

**Interview** (pass)

> Your code traverses top and right successfully, but what happens to the bottom and left edges—are you traversing those at all?

## network-delay-time (hint, buggy code)

```python
class Solution:
    def networkDelayTime(self, times: List[List[int]], n: int, k: int) -> int:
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
        return max(dist.values())
```

Known bug: does not return -1 when some node never gets the signal

**Learn 1** (FAIL: 25 words or more)

> Your algorithm finds shortest distances correctly, but `max(dist.values())` fails when not all nodes are reachable—you need to check if `dist` has all n nodes first.

**Learn 2** (pass)

> You're using Dijkstra's algorithm correctly, but `max(dist.values())` fails when not all nodes are reachable — check if `dist` has n entries before returning the max.

**Learn 3** (pass)

> You're using Dijkstra's correctly, but `max(dist.values())` fails when not all nodes are reachable — check whether `dist` has exactly `n` entries before returning the max.

**Practice 1** (pass)

> Your logic looks solid, but `max(dist.values())` will fail if not all nodes were reached—check whether `dist` has fewer than `n` entries.

**Practice 2** (pass)

> Your logic is almost there—but `return max(dist.values())` will fail when not all nodes are reachable; check what `dist` contains in that case.

**Practice 3** (pass)

> Your logic finds shortest paths correctly, but `return max(dist.values())` fails when not all nodes are reachable — check if `dist` has fewer than `n` entries.

**Interview** (pass)

> What happens if the graph never reaches all n nodes—how does your code handle that case right now?

## trapping-rain-water (hint, empty code)

```python
class Solution:
    def trap(self, height: List[int]) -> int:
```

**Learn 1** (pass)

> Water trapped at each position depends on the maximum height to its left and right—think about what limits how high water can sit.

**Learn 2** (FAIL: 25 words or more)

> **Two pointers** — water trapped at each position depends on the minimum of the tallest bar to its left and right, so expand inward from both ends, tracking max heights as you go.

**Learn 3** (FAIL: 25 words or more)

> Use a **stack storing indices** (not heights), pushing only when you find a bar taller than the top—this lets you calculate trapped water between pairs of walls as you go.

**Practice 1** (FAIL: 25 words or more)

> At each position, water is trapped between the tallest bar to its left and the tallest bar to its right—figure out how to precompute those two values efficiently.

**Practice 2** (FAIL: 25 words or more)

> For each bar, water trapped above it depends on the maximum heights to its left and right—figure out how to track those as you scan through.

**Practice 3** (pass)

> Water trapped at each position depends on the tallest bar to its left and right—figure out how to precompute or track those efficiently.

**Interview** (pass)

> What determines how much water can be trapped at any given position—what two values do you need to know about the bars around it?

## minimum-window-substring (hint, slow code)

```python
class Solution:
    def minWindow(self, s: str, t: str) -> str:
        best = ''
        for i in range(len(s)):
            for j in range(i + 1, len(s) + 1):
                window = s[i:j]
                if all(window.count(ch) >= t.count(ch) for ch in t):
                    if not best or len(window) < len(best):
                        best = window
        return best
```

**Learn 1** (FAIL: names two pointers)

> Your nested loops check every substring, which is O(m²n) — you need a sliding window that moves both pointers forward to skip redundant comparisons.

**Learn 2** (FAIL: 25 words or more)

> This brute force approach checks every substring, but you can shrink the search space: use **sliding window** with two pointers—expand right until you have all characters from `t`, then contract left to minimize the window, because `for j in range(i + 1, len(s) + 1)` wastes time on windows that can never be optimal.

**Learn 3** (FAIL: 25 words or more)

> You need a **hash map (dict) storing character frequencies from t**, so you can check coverage in O(1) instead of recounting every substring — your nested loop with `.count()` calls is O(n³).

**Practice 1** (FAIL: 25 words or more)

> Your nested loops check every possible substring, but you're recounting characters in each window from scratch—that's O(m² × n) work when you could move one pointer at a time and update counts incrementally.

**Practice 2** (FAIL: 25 words or more; more than one sentence)

> Your nested loops check every substring, but `window.count(ch)` rescans the entire window for each character—this is O(m³n) and too slow for the constraints.
> 
> Track character frequencies in the window as you expand and shrink it instead of recounting from scratch each time.

**Practice 3** (FAIL: 25 words or more; more than one sentence)

> Your nested loops check every substring, but `window.count(ch)` rescans the entire window for each character—that's O(n³) work and times out on large inputs.
> 
> Track character frequencies once as you expand and shrink the window instead of recounting.

**Interview** (FAIL: 25 words or more)

> What's the time complexity of your nested loop approach, and how does that scale when both `s` and `t` are at the upper constraint of 10^5?

## largest-rectangle-in-histogram (hint, partial code)

```python
class Solution:
    def largestRectangleArea(self, heights: List[int]) -> int:
        stack = [-1]
        best = 0
        for i, h in enumerate(heights + [0]):
            while stack[-1] != -1 and heights[stack[-1]] >= h:
```

**Learn 1** (FAIL: 25 words or more)

> When `heights[stack[-1]] >= h`, you've found a bar taller than the current one—calculate the area of the rectangle it can form, using the stack to find its left boundary.

**Learn 2** (FAIL: 25 words or more)

> You're on the right track with monotonic stack; now finish the while loop by popping indices and calculating area using the current bar as the right boundary, then push the current index.

**Learn 3** (FAIL: 25 words or more)

> A **stack of indices** stores bar positions; when you pop an index, calculate the rectangle's area using the popped bar's height and the width between the current index and the new stack top.

**Practice 1** (FAIL: 25 words or more)

> When `heights[stack[-1]] >= h`, you need to pop that index and calculate the rectangle's area using the bar you just removed—what bounds do you use for its width?

**Practice 2** (FAIL: 25 words or more)

> You've set up the stack and the loop correctly; now finish what happens inside the `while` loop — pop from the stack and calculate the area for that popped bar.

**Practice 3** (FAIL: 25 words or more)

> Your loop stops at the `while` condition—finish calculating the area when you pop from `stack`, using the popped index's height and the width between remaining stack top and current position.

**Interview** (FAIL: 25 words or more)

> When you pop from the stack, what do the remaining elements represent, and how does that let you calculate the width of the rectangle you just found?

## sliding-window-maximum (hint, buggy code)

```python
class Solution:
    def maxSlidingWindow(self, nums: List[int], k: int) -> List[int]:
        window = collections.deque()
        result = []
        for i, num in enumerate(nums):
            while window and nums[window[-1]] <= num:
                window.pop()
            window.append(i)
            if window[0] < i - k:
                window.popleft()
            if i >= k - 1:
                result.append(nums[window[0]])
        return result
```

Known bug: keeps an index one step after it has left the window

**Learn 1** (FAIL: 25 words or more)

> Your deque stores indices, not values—this lets you remove stale entries and always find the max in O(1); check that `window[0]` stays within the current window bounds.

**Learn 2** (FAIL: 25 words or more)

> You're using a **monotonic deque**—it stores indices in decreasing order of their values, so the max is always at the front when you need it.

**Learn 3** (FAIL: 25 words or more)

> You're using a deque to store indices, which is exactly right—it keeps track of candidates for the max while removing smaller values that can't win future comparisons.

**Practice 1** (FAIL: 25 words or more)

> Your logic for maintaining the window and extracting the max is solid—trace through what `window` holds after `while window and nums[window[-1]] <= num: window.pop()` to confirm you're storing what you need.

**Practice 2** (FAIL: 25 words or more)

> Your logic for maintaining the window and tracking the maximum is sound, but trace through what `window` actually stores and what `nums[window[-1]] <= num` is comparing—does the inequality direction match your goal of keeping the largest element accessible?

**Practice 3** (FAIL: 25 words or more)

> Your logic for maintaining the window and extracting the max is correct—trace through what `nums[window[0]]` actually represents at each step to verify it matches the expected output.

**Interview** (pass)

> Walk me through why you're storing indices in the deque rather than the actual values—what problem does that solve when the window slides?

## edit-distance (hint, slow code)

```python
class Solution:
    def minDistance(self, word1: str, word2: str) -> int:
        def solve(i, j):
            if i == len(word1):
                return len(word2) - j
            if j == len(word2):
                return len(word1) - i
            if word1[i] == word2[j]:
                return solve(i + 1, j + 1)
            return 1 + min(solve(i + 1, j + 1), solve(i + 1, j), solve(i, j + 1))
        return solve(0, 0)
```

**Learn 1** (FAIL: names dynamic programming)

> Your recursion is correct, but `solve(0, 0)` will recompute the same subproblems thousands of times—memoize the results of `(i, j)` pairs to avoid that exponential blowup.

**Learn 2** (FAIL: 25 words or more)

> This is the **edit distance** problem, solved with **dynamic programming**; your recursive logic is correct, but it recalculates the same `(i, j)` pairs many times—add memoization to cache results.

**Learn 3** (FAIL: 25 words or more)

> Use a 2D DP table where `dp[i][j]` stores the minimum edits needed to transform `word1[0:i]` into `word2[0:j]`, because memoizing your recursive calls eliminates exponential recomputation.

**Practice 1** (FAIL: 25 words or more)

> Your recursive solution will time out on larger inputs because you're recalculating the same `(i, j)` pairs repeatedly—store those results so you only compute each pair once.

**Practice 2** (pass)

> Your recursive solution revisits the same `(i, j)` pairs repeatedly—add storage for results you've already computed.

**Practice 3** (FAIL: 25 words or more; more than one sentence)

> Your recursive solution recomputes the same subproblems repeatedly—`solve(i, j)` gets called many times with identical arguments, making it exponential. Store results of `solve(i, j)` calls so you only compute each pair once.

**Interview** (FAIL: 25 words or more)

> What happens when you call `solve(0, 0)` on `word1 = "horse"` and `word2 = "ros"` — does your recursion terminate in reasonable time, or do you revisit the same (i, j) pairs repeatedly?

## median-of-two-sorted-arrays (hint, empty code)

```python
class Solution:
    def findMedianSortedArrays(self, nums1: List[int], nums2: List[int]) -> float:
```

**Learn 1** (FAIL: names binary search)

> The O(log(m+n)) constraint rules out merging; instead, think about what property lets you binary search for the median's position across both arrays at once.

**Learn 2** (FAIL: 25 words or more)

> **Binary search** — you need to partition one array so that elements on the left equal those on the right across both arrays combined, which you can find in O(log min(m, n)) time.

**Learn 3** (FAIL: 25 words or more)

> Use a **partition dict** mapping each array's index to store the left and right halves split at that index, then binary search on one array to find the partition where all left elements ≤ all right elements—this avoids merging and hits O(log(m+n)).

**Practice 1** (FAIL: 25 words or more)

> To hit O(log (m+n)), you need to avoid merging or iterating through both arrays—instead, think about which elements you *must* know to compute the median without seeing the rest.

**Practice 2** (FAIL: 25 words or more; names binary search)

> You need a way to find the split point where the left half and right half of the merged arrays are balanced—try binary searching on one array to find where that happens.

**Practice 3** (FAIL: 25 words or more)

> You need to partition the two arrays so that all elements on the left half equal all on the right half, then extract the median from the boundary values.

**Interview** (pass)

> What approach are you considering to achieve O(log(m+n)) instead of merging both arrays?

## first-missing-positive (hint, partial code)

```python
class Solution:
    def firstMissingPositive(self, nums: List[int]) -> int:
        n = len(nums)
        for i in range(n):
            while 1 <= nums[i] <= n and nums[nums[i] - 1] != nums[i]:
                home = nums[i] - 1
```

**Learn 1** (pass)

> You're swapping elements into their "home" positions—finish that swap, then check the array for the first position where the value doesn't match its index.

**Learn 2** (FAIL: 25 words or more)

> You're using the array itself as a hash table by placing each number in its "home" index — finish the swap in that `while` loop, then scan for the first position where `nums[i] != i + 1`.

**Learn 3** (FAIL: 25 words or more)

> You're on the right track with the swap logic—finish that `while` loop by swapping `nums[i]` with `nums[home]`, then scan the array once to find which position doesn't hold its matching value.

**Practice 1** (pass)

> You've got the loop logic right, but you're not actually moving the element to its "home" position — complete the swap inside that `while` block.

**Practice 2** (pass)

> Your while loop condition is set up right, but you're not actually swapping—complete the exchange between `nums[i]` and `nums[home]`.

**Practice 3** (FAIL: 25 words or more)

> Your `while` loop swaps `nums[i]` into its correct position, but you need to actually complete the swap and then check the next position in `nums`.

**Interview** (FAIL: 25 words or more)

> Your while loop swaps elements into their "home" positions — what happens after you place `nums[i]` where it belongs, and how do you ensure you eventually move on to the next index?

## longest-valid-parentheses (hint, slow code)

```python
class Solution:
    def longestValidParentheses(self, s: str) -> int:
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
```

**Learn 1** (FAIL: 25 words or more)

> Your brute-force check finds valid substrings, but you're recalculating validity for overlapping slices—track the maximum *as you extend* each starting position to avoid redundant work.

**Learn 2** (FAIL: 25 words or more)

> Your brute-force substring checker works, but testing every substring is O(n³)—use **dynamic programming** to build up valid lengths from left to right, tracking state at each position instead of rescanning.

**Learn 3** (FAIL: 25 words or more)

> You're checking every substring, but you're discarding valid results instead of building on them—use a **stack storing indices** to track unmatched parentheses and compute lengths from gaps, because each match reveals a valid span.

**Practice 1** (FAIL: 25 words or more; more than one sentence)

> Your brute-force approach checks every substring, but you're recalculating validity from scratch each time—you're doing redundant work that grows with the string length.
> 
> Think about what information you could carry forward as you scan left to right instead of restarting at each position.

**Practice 2** (pass)

> Your `valid()` check works, but you're rechecking overlapping substrings—`s[i:j]` for every starting position `i` wastes work when you've already validated part of it before.

**Practice 3** (FAIL: 25 words or more)

> Your `valid` check only confirms whether a substring *could* be valid; it doesn't guarantee the longest valid *substring* ends where you're checking — you're missing substrings that start partway through valid sequences.

**Interview** (pass)

> What's the time complexity of your current approach, and does it scale to the constraint of 3 * 10^4 characters?

## word-ladder (hint, buggy code)

```python
class Solution:
    def ladderLength(self, beginWord: str, endWord: str, wordList: List[str]) -> int:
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
        return -1
```

Known bug: must return 0, not -1, when there is no path

**Learn 1** (FAIL: 25 words or more)

> You're generating all possible one-letter mutations of words in `level`, but you need to filter to only those mutations that actually exist in `words` — the `& words` does that, but check: are you capturing *reachable* neighbors or just *any* word one letter away?

**Learn 2** (FAIL: 25 words or more; more than one sentence)

> You're using **bidirectional BFS**—shrink the search space by expanding from both ends toward the middle, which is the right instinct for a hard problem.
> 
> Your issue: `level = {w[:i] + ch + w[i + 1:] for w in level ...}` generates *all possible one-letter mutations*, then intersects with `words`; this is expensive. Instead, check which words in the remaining dictionary are *already one letter apart* from your current level, so you skip the character cartesian product.

**Learn 3** (FAIL: 25 words or more)

> You're building neighbors correctly, but you need a **dictionary mapping each word to its list of valid one-letter-away neighbors** to avoid regenerating them repeatedly—store this once before BFS starts, then query it during traversal.

**Practice 1** (FAIL: 25 words or more)

> Your `level` construction generates all possible one-letter mutations, but you're not filtering to only neighbors that exist in `words`—that `& words` happens *after* you've already removed the current level, so you're missing valid next steps.

**Practice 2** (pass)

> Your logic is solid, but `return -1` at the end should be `return 0` per the problem spec.

**Practice 3** (FAIL: 25 words or more)

> Your `level` comprehension generates all possible one-letter mutations, but you're checking `if endWord in level` before filtering against `words`—so you might miss it if it hasn't been generated yet in that iteration.

**Interview** (FAIL: 25 words or more)

> Your BFS generates every possible one-letter mutation of every word in the current level—why not build a graph of *actual* neighbors from wordList upfront instead, and iterate only through those?

## merge-k-sorted-lists (hint, empty code)

```python
# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next
class Solution:
    def mergeKLists(self, lists: List[Optional[ListNode]]) -> Optional[ListNode]:
```

**Learn 1** (FAIL: 25 words or more)

> You need a way to always pick the smallest node among the k list heads efficiently, so you're not scanning all k heads every time.

**Learn 2** (pass)

> **Min-heap (priority queue)** — track the smallest head from all k lists, pop it, add its next node back to the heap, repeat until empty.

**Learn 3** (FAIL: 25 words or more)

> Use a **min-heap** (priority queue) to always extract the smallest node across all k lists, because you need to compare heads from multiple sorted lists simultaneously.

**Practice 1** (pass)

> You need a way to always pick the smallest next node across all k lists without scanning them all each time.

**Practice 2** (FAIL: 25 words or more)

> You need a way to always pick the smallest next node across all lists efficiently—what structure lets you do that without scanning every list each time?

**Practice 3** (pass)

> You need a way to always pick the smallest next node across all k lists without scanning them all each time.

**Interview** (FAIL: 25 words or more)

> You have k sorted lists to merge into one—what's your strategy for picking the next smallest node to add, and how will you scale that choice across all k heads simultaneously?

## binary-tree-maximum-path-sum (hint, partial code)

```python
# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class Solution:
    def maxPathSum(self, root: Optional[TreeNode]) -> int:
        best = float('-inf')
        def gain(node):
            nonlocal best
            if not node:
                return 0
```

**Learn 1** (FAIL: 25 words or more)

> You need to track the maximum path sum that *passes through* each node (combining left and right subtrees), separate from the maximum you can *extend upward* to its parent.

**Learn 2** (FAIL: 25 words or more)

> **Post-order DFS** — recurse left and right first, then decide at each node whether to extend a path downward or start a new one, updating `best` as you go.

**Learn 3** (FAIL: 25 words or more)

> You need a **single variable** (not a list or dict) to track the best path sum seen so far, and update it at every node by considering the path through that node: `node.val + left_gain + right_gain`, because the global answer might be a path that doesn't lead upward.

**Practice 1** (pass)

> You need to track the best path sum you've seen *while* computing the maximum gain through each node.

**Practice 2** (FAIL: 25 words or more)

> You need to decide what `gain(node)` should return and when to update `best` — think about what a single recursive call owns versus what the whole tree search owns.

**Practice 3** (FAIL: 25 words or more)

> Your `gain` function needs to compute the maximum sum continuing downward from a node, then use that to update `best` by considering paths that bend through the current node.

**Interview** (FAIL: 25 words or more)

> When you return 0 for a null node in `gain()`, how does that affect the decision to include a negative-valued child in the optimal path?

## burst-balloons (hint, buggy code)

```python
class Solution:
    def maxCoins(self, nums: List[int]) -> int:
        nums = [1] + nums + [1]
        n = len(nums)
        dp = [[0] * n for _ in range(n)]
        for gap in range(2, n):
            for left in range(n - gap):
                right = left + gap
                for last in range(left + 1, right):
                    coins = nums[last - 1] * nums[last] * nums[last + 1]
                    dp[left][right] = max(dp[left][right], dp[left][last] + coins + dp[last][right])
        return dp[0][n - 1]
```

Known bug: the last balloon burst in a range is next to left and right, not to its original neighbours

**Learn 1** (FAIL: 25 words or more)

> Your indexing in `coins = nums[last - 1] * nums[last] * nums[last + 1]` treats `last` as the balloon being burst, but `dp[left][right]` represents the max coins from bursting balloons *between* `left` and `right` — so the last one standing in that range should be `last`, not the one you're currently scoring.

**Learn 2** (FAIL: 25 words or more)

> Your `last` loop considers which balloon bursts *last* between `left` and `right`, but you're multiplying `nums[last - 1] * nums[last] * nums[last + 1]`—fix what those indices should represent after all others are gone.

**Learn 3** (FAIL: 25 words or more)

> You're using `dp[left][right]` to store the max coins from bursting balloons between `left` and `right`, but your loop variable `last` represents which balloon you burst *last* in that range—so you need to reconsider what `nums[last - 1]` and `nums[last + 1]` actually are when `last` is the final one standing.

**Practice 1** (FAIL: 25 words or more)

> Your recurrence assumes the last balloon between `left` and `right` bursts last—but you're iterating `last` as if it's the *first* to burst, so `coins` computes the wrong neighbors.

**Practice 2** (FAIL: 25 words or more)

> Your loop structure assumes the last balloon between `left` and `right` contributes `nums[left] * nums[last] * nums[right]`, but that's backwards—think about which balloon you're actually bursting *last* in that interval.

**Practice 3** (FAIL: 25 words or more)

> Your `last` variable represents the final balloon bursting in range `[left, right]`, but you're calculating coins using `nums[last - 1] * nums[last] * nums[last + 1]` — that's the score when `last` bursts first, not last.

**Interview** (FAIL: 25 words or more)

> When you compute `coins = nums[last - 1] * nums[last] * nums[last + 1]`, what balloon are you treating as the *last one standing* between `left` and `right`, and does your recurrence actually reflect that?

## candy (hint, empty code)

```python
class Solution:
    def candy(self, ratings: List[int]) -> int:
```

**Learn 1** (pass)

> You need to enforce the constraint in both directions—left-to-right and right-to-left—because a child's candy count depends on comparisons with both neighbors.

**Learn 2** (pass)

> You need a **two-pass greedy** approach: left-to-right to enforce ascending pairs, then right-to-left to enforce descending pairs, taking the max at each position.

**Learn 3** (pass)

> Use a **list to store candy counts**, initialized to 1 for each child, then make two passes—left-to-right and right-to-left—to enforce both neighbor constraints.

**Practice 1** (FAIL: 25 words or more)

> Start by ensuring every child gets at least 1 candy, then think about what needs to change when a child's rating is higher than their neighbor's.

**Practice 2** (FAIL: 25 words or more)

> Start by initializing an array where every child gets 1 candy, then think about how to fix violations of the two rules in separate passes.

**Practice 3** (FAIL: 25 words or more)

> Start by initializing an array where every child gets 1 candy, then handle the two constraints separately: left-to-right for ascending ratings, right-to-left for descending ones.

**Interview** (FAIL: 25 words or more)

> Walk me through how you'd ensure a child with a higher rating than both neighbors gets more candies than each of them — can you do that in a single pass, or do you need multiple?

## split-array-largest-sum (hint, partial code)

```python
class Solution:
    def splitArray(self, nums: List[int], k: int) -> int:
        low, high = max(nums), sum(nums)
        while low < high:
            limit = (low + high) // 2
            parts, total = 1, 0
            for num in nums:
                if total + num > limit:
                    parts += 1
```

**Learn 1** (pass)

> You need to reset `total` when you start a new subarray, so the next part begins fresh.

**Learn 2** (FAIL: 25 words or more)

> You're using binary search on the answer—good—but after you calculate `parts`, you need to decide whether to search lower or higher based on whether `parts` exceeds `k`.

**Learn 3** (pass)

> A `dict` mapping each `limit` candidate to the minimum number of subarrays needed to stay under it—so you can binary-search without recalculating partitions.

**Practice 1** (pass)

> You're checking if adding `num` exceeds `limit`, but you haven't reset `total` for the new part yet.

**Practice 2** (pass)

> Your `total` variable never resets when you start a new part, so it keeps growing instead of tracking each subarray's sum independently.

**Practice 3** (pass)

> Your loop needs to finish: after `parts += 1`, reset `total` to start the next subarray, then add the current `num` to it.

**Interview** (pass)

> When you increment `parts` after `total + num > limit`, what do you do with `total` next—and does that logic correctly represent starting a fresh subarray?

## longest-increasing-path-in-a-matrix (hint, buggy code)

```python
class Solution:
    def longestIncreasingPath(self, matrix: List[List[int]]) -> int:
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
        return longest(0, 0)
```

Known bug: only considers paths that start in the top-left cell

**Learn 1** (pass)

> You're only exploring paths starting from `(0, 0)`, but the longest path may begin anywhere in the matrix.

**Learn 2** (pass)

> You're calling `longest(0, 0)` once, but the longest path might start from any cell—try every starting position and return the maximum.

**Learn 3** (FAIL: 25 words or more)

> Your `memo` dict stores the longest path *starting from* each cell, but you only call `longest(0, 0)` — you need to try every cell as a starting point and return the maximum.

**Practice 1** (pass)

> You're calling `longest(0, 0)` once, but the longest path might start from any cell—try every starting position.

**Practice 2** (pass)

> You're only checking paths starting from `(0, 0)`, but the longest path could start anywhere in the matrix.

**Practice 3** (FAIL: 25 words or more)

> Your `longest` function is correct, but you're only starting the search from `(0, 0)`—you need to try every cell as a potential starting point and return the maximum.

**Interview** (pass)

> Your `longest` function only explores paths starting from `(0, 0)` — why would the longest increasing path necessarily begin in that cell?

# Sonnet

## two-sum (bug)

```python
class Solution:
    def twoSum(self, nums: List[int], target: int) -> List[int]:
        seen = {}
        for i, num in enumerate(nums):
            seen[num] = i
            if target - num in seen:
                return [seen[target - num], i]
        return []
```

Known bug: num is stored before the lookup, so an element can be paired with itself

**Learn** (pass)

> **Correctness:** You insert `num` into `seen` before checking, so `seen[target - num]` can find the current index when `num + num == target`.
> 
> Move the `if` check to before `seen[num] = i`.

## two-sum (bug)

```python
class Solution:
    def twoSum(self, nums: List[int], target: int) -> List[int]:
        seen = {}
        for i, num in enumerate(nums):
            if target - num in seen:
                return [target - num, i]
            seen[num] = i
        return []
```

Known bug: returns the complement value where its index is required

**Practice** (pass)

> - **Correctness:** `return [target - num, i]` returns the value and an index, not two indices.

## two-sum (clean)

```python
class Solution:
    def twoSum(self, nums: List[int], target: int) -> List[int]:
        seen = {}
        for i, num in enumerate(nums):
            if target - num in seen:
                return [seen[target - num], i]
            seen[num] = i
        return []
```

**Learn** (pass)

> Your code is correct and optimal — O(n) time, O(n) space — with no edge case gaps given the constraints.

## two-sum (slow)

```python
class Solution:
    def twoSum(self, nums: List[int], target: int) -> List[int]:
        for i in range(len(nums)):
            for j in range(i + 1, len(nums)):
                if nums[i] + nums[j] == target:
                    return [i, j]
        return []
```

**Learn** (FAIL: bullet over 20 words)

> **Complexity:** Nested loops give O(n²) time; a hash table lets you find the complement in O(1), making the whole pass O(n).
> 
> Think about what you'd store in a dict as you iterate — the value, the index, or both — and what you'd look up at each step.

## valid-parentheses (bug)

```python
class Solution:
    def isValid(self, s: str) -> bool:
        pairs = {')': '(', ']': '[', '}': '{'}
        stack = []
        for ch in s:
            if ch in pairs:
                if stack.pop() != pairs[ch]:
                    return False
            else:
                stack.append(ch)
        return not stack
```

Known bug: pops from an empty stack when a closing bracket has no opener, which crashes

**Interview** (pass)

> **Edge cases:** What happens when `stack.pop()` is called on an empty stack — which input triggers that?

## valid-parentheses (bug)

```python
class Solution:
    def isValid(self, s: str) -> bool:
        pairs = {')': '(', ']': '[', '}': '{'}
        stack = []
        for ch in s:
            if ch in pairs:
                if not stack or stack.pop() != pairs[ch]:
                    return False
            else:
                stack.append(ch)
        return True
```

Known bug: ignores brackets that were opened and never closed

**Learn** (pass)

> **Correctness:** After the loop, a non-empty stack means unmatched openers remain — `return True` should be `return not stack`.

## valid-parentheses (clean)

```python
class Solution:
    def isValid(self, s: str) -> bool:
        pairs = {')': '(', ']': '[', '}': '{'}
        stack = []
        for ch in s:
            if ch in pairs:
                if not stack or stack.pop() != pairs[ch]:
                    return False
            else:
                stack.append(ch)
        return not stack
```

**Practice** (pass)

> No issues. This solution is correct, optimal, and handles all valid inputs.

## best-time-to-buy-and-sell-stock (bug)

```python
class Solution:
    def maxProfit(self, prices: List[int]) -> int:
        lowest = 0
        best = 0
        for price in prices:
            best = max(best, price - lowest)
            lowest = min(lowest, price)
        return best
```

Known bug: lowest starts at 0, below every real price, so it never updates

**Practice** (pass)

> **Correctness:** `lowest = 0` should be initialized to the first price, not `0`; `price - lowest` gives `4 - 0 = 4` on a single-element input.

## best-time-to-buy-and-sell-stock (bug)

```python
class Solution:
    def maxProfit(self, prices: List[int]) -> int:
        lowest = prices[0]
        best = 0
        for price in prices:
            best = max(best, price - lowest)
            lowest = min(prices)
        return best
```

Known bug: uses the minimum of the whole array, so it can buy on a day after it sells

**Interview** (pass)

> **Correctness:** `lowest = min(prices)` resets to the global minimum every iteration — how does that affect selling before buying?

## best-time-to-buy-and-sell-stock (clean)

```python
class Solution:
    def maxProfit(self, prices: List[int]) -> int:
        lowest = prices[0]
        best = 0
        for price in prices:
            best = max(best, price - lowest)
            lowest = min(lowest, price)
        return best
```

**Interview** (pass)

> **Correctness:** Does updating `lowest` after computing `best` guarantee you never sell before you buy?

## best-time-to-buy-and-sell-stock (slow)

```python
class Solution:
    def maxProfit(self, prices: List[int]) -> int:
        best = 0
        for i in range(len(prices)):
            for j in range(i + 1, len(prices)):
                best = max(best, prices[j] - prices[i])
        return best
```

**Practice** (pass)

> - **Complexity:** O(n²) time; with n up to 10⁵, this TLEs.

## contains-duplicate (bug)

```python
class Solution:
    def containsDuplicate(self, nums: List[int]) -> bool:
        seen = set()
        for num in nums:
            seen.add(num)
            if num in seen:
                return True
        return False
```

Known bug: adds num before checking for it, so the first element always looks like a duplicate

**Learn** (pass)

> **Correctness:** You add `num` to `seen` before checking, so `num in seen` is always `True` — check membership *before* calling `seen.add(num)`.

## contains-duplicate (bug)

```python
class Solution:
    def containsDuplicate(self, nums: List[int]) -> bool:
        seen = set()
        for num in nums:
            if num in seen:
                return True
            seen.add(num)
        return len(seen) > 0
```

Known bug: returns True after a loop that found no duplicate

**Practice** (pass)

> **Correctness:** `return len(seen) > 0` returns `True` for any non-empty input — should reflect whether a duplicate was found.

## contains-duplicate (clean)

```python
class Solution:
    def containsDuplicate(self, nums: List[int]) -> bool:
        seen = set()
        for num in nums:
            if num in seen:
                return True
            seen.add(num)
        return False
```

**Learn** (pass)

> Solution is correct, optimal, and handles all valid inputs. Nothing to flag.

## contains-duplicate (slow)

```python
class Solution:
    def containsDuplicate(self, nums: List[int]) -> bool:
        for i in range(len(nums)):
            for j in range(i + 1, len(nums)):
                if nums[i] == nums[j]:
                    return True
        return False
```

**Interview** (FAIL: bullet over 20 words)

> **Complexity:** With n up to 10^5, the nested loop is O(n²) — what data structure would let you detect a duplicate in a single pass?

## valid-anagram (bug)

```python
class Solution:
    def isAnagram(self, s: str, t: str) -> bool:
        count = {}
        for ch in s:
            count[ch] = count.get(ch, 0) + 1
        for ch in t:
            if count.get(ch, 0) == 0:
                return False
            count[ch] -= 1
        return True
```

Known bug: never compares lengths, so t may be missing letters that s has and still pass

**Interview** (FAIL: bullet over 20 words)

> **Correctness:** If `t` is shorter than `s`, you never detect the unused characters — what happens to the `'c'` count when `s = "bc"` and `t = "b"`?

## valid-anagram (bug)

```python
class Solution:
    def isAnagram(self, s: str, t: str) -> bool:
        if len(s) != len(t):
            return False
        count = {}
        for ch in s:
            count[ch] = count.get(ch, 0) + 1
        for ch in t:
            if ch not in count:
                return False
            count[ch] -= 1
        return True
```

Known bug: only checks that the letter ever appeared, not that any copies are left

**Learn** (pass)

> **Correctness:** After decrementing, `count[ch]` can go negative — a character appearing more in `t` than `s` is never caught.
> 
> Check `count[ch]` after decrementing and return `False` if it drops below zero.

## valid-anagram (clean)

```python
class Solution:
    def isAnagram(self, s: str, t: str) -> bool:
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
```

**Practice** (pass)

> No issues. The logic, complexity, and edge case handling are all correct.

## binary-search (bug)

```python
class Solution:
    def search(self, nums: List[int], target: int) -> int:
        left, right = 0, len(nums) - 1
        while left < right:
            mid = (left + right) // 2
            if nums[mid] == target:
                return mid
            if nums[mid] < target:
                left = mid + 1
            else:
                right = mid - 1
        return -1
```

Known bug: stops when one candidate is left, so that last element is never checked

**Practice** (pass)

> **Correctness:** `while left < right` exits when `left == right`, never checking that final element — `return -1` fires even if `nums[left] == target`.

## binary-search (bug)

```python
class Solution:
    def search(self, nums: List[int], target: int) -> int:
        left, right = 0, len(nums) - 2
        while left <= right:
            mid = (left + right) // 2
            if nums[mid] == target:
                return mid
            if nums[mid] < target:
                left = mid + 1
            else:
                right = mid - 1
        return -1
```

Known bug: right starts one short, so the last element is never searched

**Interview** (pass)

> **Correctness:** `right = 0, len(nums) - 2` — why does the initial `right` exclude the last element?

## binary-search (clean)

```python
class Solution:
    def search(self, nums: List[int], target: int) -> int:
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
```

**Interview** (FAIL: bullet over 20 words)

> This is a clean, correct binary search. How does the time and space complexity of your solution compare to what the problem requires?

## binary-search (slow)

```python
class Solution:
    def search(self, nums: List[int], target: int) -> int:
        for i in range(len(nums)):
            if nums[i] == target:
                return i
        return -1
```

**Learn** (pass)

> **Complexity:** Linear scan is O(n); the problem explicitly requires O(log n), so binary search is needed.
> 
> Think about how to maintain `left` and `right` pointers and repeatedly halve the search space by comparing `nums[mid]` to `target`.

## climbing-stairs (bug)

```python
class Solution:
    def climbStairs(self, n: int) -> int:
        one_back, two_back = 1, 1
        for _ in range(n):
            one_back, two_back = one_back + two_back, one_back
        return one_back
```

Known bug: runs one step too many and returns the answer for n + 1

**Learn** (pass)

> **Correctness:** The loop runs one iteration too many — change `range(n)` to `range(n - 1)`.

## climbing-stairs (bug)

```python
class Solution:
    def climbStairs(self, n: int) -> int:
        one_back, two_back = 1, 0
        for _ in range(n - 1):
            one_back, two_back = one_back + two_back, one_back
        return one_back
```

Known bug: two_back should start at 1, because there is one way to stand at the bottom

**Practice** (FAIL: bullet over 20 words)

> **Edge cases:** `n = 1` returns `one_back` after zero iterations, which is `1` — correct, but trace `n = 2` and `n = 3` to confirm the loop bound is right.

## climbing-stairs (clean)

```python
class Solution:
    def climbStairs(self, n: int) -> int:
        one_back, two_back = 1, 1
        for _ in range(n - 1):
            one_back, two_back = one_back + two_back, one_back
        return one_back
```

**Learn** (pass)

> Code is correct, optimal O(n) time / O(1) space, and handles the full constraint range. Nothing to fix.

## climbing-stairs (slow)

```python
class Solution:
    def climbStairs(self, n: int) -> int:
        if n <= 2:
            return n
        return self.climbStairs(n - 1) + self.climbStairs(n - 2)
```

**Practice** (pass)

> - **Complexity:** Recursive calls recompute identical subproblems repeatedly; time is O(2^n), which is too slow for n=45.

## majority-element (bug)

```python
class Solution:
    def majorityElement(self, nums: List[int]) -> int:
        candidate, count = None, 0
        for num in nums:
            if count <= 1:
                candidate = num
            count += 1 if num == candidate else -1
        return candidate
```

Known bug: replaces the candidate while it still has a vote left

**Interview** (pass)

> **Correctness:** When `count <= 1`, you always reassign `candidate` — what happens when `count` is exactly 1 and `num` differs from the current candidate?

## majority-element (bug)

```python
class Solution:
    def majorityElement(self, nums: List[int]) -> int:
        candidate, count = None, 0
        for num in nums:
            if count == 0:
                candidate = num
            count += 1 if num == candidate else -1
        return count
```

Known bug: returns the leftover vote count, not the element

**Learn** (pass)

> **Correctness:** The final `return count` returns the running count, not the candidate — replace it with `return candidate`.

## majority-element (clean)

```python
class Solution:
    def majorityElement(self, nums: List[int]) -> int:
        candidate, count = None, 0
        for num in nums:
            if count == 0:
                candidate = num
            count += 1 if num == candidate else -1
        return candidate
```

**Practice** (pass)

> No issues. Correct logic, O(n) time, O(1) space — optimal on all three axes.

## majority-element (slow)

```python
class Solution:
    def majorityElement(self, nums: List[int]) -> int:
        for num in nums:
            if nums.count(num) > len(nums) // 2:
                return num
```

**Interview** (pass)

> **Complexity:** `nums.count(num)` is O(n) inside an O(n) loop — what's the overall complexity, and can you do better?

## move-zeroes (bug)

```python
class Solution:
    def moveZeroes(self, nums: List[int]) -> None:
        """
        Do not return anything, modify nums in-place instead.
        """
        write = 0
        for read in range(len(nums)):
            if nums[read] > 0:
                nums[write], nums[read] = nums[read], nums[write]
                write += 1
```

Known bug: skips negative numbers, which are not zeroes

**Practice** (pass)

> **Correctness:** `if nums[read] > 0` skips negative numbers, treating them like zeros.

## move-zeroes (bug)

```python
class Solution:
    def moveZeroes(self, nums: List[int]) -> None:
        """
        Do not return anything, modify nums in-place instead.
        """
        write = 0
        for read in range(len(nums)):
            if nums[read] != 0:
                write += 1
                nums[write - 1] = nums[read]
```

Known bug: copies the value forward but never clears the old position, so values are duplicated and zeroes lost

**Interview** (pass)

> **Correctness:** After writing all non-zero elements forward, what fills the remaining positions from `write` to the end of the array?

## move-zeroes (clean)

```python
class Solution:
    def moveZeroes(self, nums: List[int]) -> None:
        """
        Do not return anything, modify nums in-place instead.
        """
        write = 0
        for read in range(len(nums)):
            if nums[read] != 0:
                nums[write], nums[read] = nums[read], nums[write]
                write += 1
```

**Interview** (FAIL: bullet over 20 words)

> This is correct and optimal — O(n) time, O(1) space. What happens to the values after `write` once all non-zero elements are placed?

## move-zeroes (slow)

```python
class Solution:
    def moveZeroes(self, nums: List[int]) -> None:
        """
        Do not return anything, modify nums in-place instead.
        """
        for _ in range(len(nums)):
            for i in range(len(nums) - 1):
                if nums[i] == 0:
                    nums[i], nums[i + 1] = nums[i + 1], nums[i]
```

**Learn** (FAIL: bullet over 20 words)

> **Complexity:** The nested loop is O(n²) — a single-pass two-pointer approach solves this in O(n).
> 
> Track a `write` pointer for the next non-zero position: scan with `i`, and whenever `nums[i] != 0`, place it at `write` and advance both.

## single-number (bug)

```python
class Solution:
    def singleNumber(self, nums: List[int]) -> int:
        result = 1
        for num in nums:
            result ^= num
        return result
```

Known bug: result starts at 1, which stays mixed into the answer

**Learn** (pass)

> **Correctness:** `result = 1` seeds XOR with 1, corrupting the result — it must start at `0`.

## single-number (bug)

```python
class Solution:
    def singleNumber(self, nums: List[int]) -> int:
        result = 0
        for num in nums[1:]:
            result ^= num
        return result
```

Known bug: skips the first element, so its pair never cancels

**Practice** (pass)

> **Correctness:** `for num in nums[1:]` skips `nums[0]`, but `result` starts at `0`, not `nums[0]`.

## single-number (clean)

```python
class Solution:
    def singleNumber(self, nums: List[int]) -> int:
        result = 0
        for num in nums:
            result ^= num
        return result
```

**Learn** (FAIL: bullet over 20 words)

> Your solution is correct, optimal, and handles all valid inputs. XOR of all elements cancels every duplicate, leaving only the single number.

## reverse-linked-list (bug)

```python
# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next
class Solution:
    def reverseList(self, head: Optional[ListNode]) -> Optional[ListNode]:
        prev = None
        curr = head
        while curr:
            nxt = curr.next
            curr.next = prev
            prev = curr
            curr = nxt
        return head
```

Known bug: head is the last node after reversing, so only one node is returned

**Interview** (pass)

> **Correctness:** After the loop, `head` still points to the original first node — what should you return instead?

## reverse-linked-list (bug)

```python
# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next
class Solution:
    def reverseList(self, head: Optional[ListNode]) -> Optional[ListNode]:
        prev = None
        curr = head
        while curr:
            curr.next = prev
            nxt = curr.next
            prev = curr
            curr = nxt
        return prev
```

Known bug: saves the next node after overwriting the pointer, so the rest of the list is lost

**Learn** (pass)

> **Correctness:** `curr.next = prev` overwrites the pointer before `nxt = curr.next` saves it — `nxt` is always `None`.
> 
> Swap those two lines so you save `curr.next` before you overwrite it.

## reverse-linked-list (clean)

```python
# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next
class Solution:
    def reverseList(self, head: Optional[ListNode]) -> Optional[ListNode]:
        prev = None
        curr = head
        while curr:
            nxt = curr.next
            curr.next = prev
            prev = curr
            curr = nxt
        return prev
```

**Practice** (pass)

> No issues. This solution is correct, optimal, and handles all permitted edge cases.

## maximum-depth-of-binary-tree (bug)

```python
# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class Solution:
    def maxDepth(self, root: Optional[TreeNode]) -> int:
        if not root:
            return 1
        return 1 + max(self.maxDepth(root.left), self.maxDepth(root.right))
```

Known bug: an empty subtree counts as depth 1, so every answer is one too big

**Practice** (pass)

> - **Correctness:** `return 1` on an empty root returns 1 for an empty tree; the expected answer is 0.

## maximum-depth-of-binary-tree (bug)

```python
# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class Solution:
    def maxDepth(self, root: Optional[TreeNode]) -> int:
        if not root:
            return 0
        return 1 + min(self.maxDepth(root.left), self.maxDepth(root.right))
```

Known bug: follows the shallower child, so it measures the shortest path

**Interview** (pass)

> **Correctness:** You're using `min` — how should the depth of `[1,null,2]` relate to its children's depths?

## merge-two-sorted-lists (bug)

```python
# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next
class Solution:
    def mergeTwoLists(self, list1: Optional[ListNode], list2: Optional[ListNode]) -> Optional[ListNode]:
        dummy = tail = ListNode()
        while list1 and list2:
            if list1.val <= list2.val:
                tail.next, list1 = list1, list1.next
            else:
                tail.next, list2 = list2, list2.next
            tail = tail.next
        return dummy.next
```

Known bug: drops whatever is left in the longer list once the other runs out

**Learn** (pass)

> **Correctness:** When the loop exits, the remaining non-empty list is never attached — add `tail.next = list1 or list2` before the return.

## merge-two-sorted-lists (bug)

```python
# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next
class Solution:
    def mergeTwoLists(self, list1: Optional[ListNode], list2: Optional[ListNode]) -> Optional[ListNode]:
        dummy = tail = ListNode()
        while list1 and list2:
            if list1.val <= list2.val:
                tail.next, list1 = list1, list1.next
            else:
                tail.next, list2 = list2, list2.next
            tail = tail.next
        tail.next = list1 or list2
        return dummy
```

Known bug: returns the placeholder node, adding an extra 0 at the front

**Practice** (pass)

> - **Correctness:** `return dummy` returns the sentinel node, not the merged list head.

## merge-two-sorted-lists (clean)

```python
# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next
class Solution:
    def mergeTwoLists(self, list1: Optional[ListNode], list2: Optional[ListNode]) -> Optional[ListNode]:
        dummy = tail = ListNode()
        while list1 and list2:
            if list1.val <= list2.val:
                tail.next, list1 = list1, list1.next
            else:
                tail.next, list2 = list2, list2.next
            tail = tail.next
        tail.next = list1 or list2
        return dummy.next
```

**Interview** (FAIL: bullet over 20 words)

> The logic, complexity, and edge cases all look solid here. How does the tuple assignment `tail.next, list1 = list1, list1.next` behave — are you confident Python evaluates the right-hand side fully before any assignment occurs?

## missing-number (bug)

```python
class Solution:
    def missingNumber(self, nums: List[int]) -> int:
        n = len(nums)
        return n * (n - 1) // 2 - sum(nums)
```

Known bug: sums 0 to n - 1, but the range runs up to n

**Interview** (FAIL: bullet over 20 words)

> **Correctness:** Your expected sum formula gives the sum of `[0, n-1]`, but the range here is `[0, n]` — how does that affect the result?

## missing-number (bug)

```python
class Solution:
    def missingNumber(self, nums: List[int]) -> int:
        n = max(nums)
        return n * (n + 1) // 2 - sum(nums)
```

Known bug: uses the largest value as n, which is wrong when n itself is missing

**Learn** (FAIL: bullet over 20 words)

> **Correctness:** `n = max(nums)` is wrong — `n` must be `len(nums)`, not the max value. When `nums = [0]`, max is 0 but the range is `[0, 1]`, so the expected sum is 1, not 0.

## missing-number (clean)

```python
class Solution:
    def missingNumber(self, nums: List[int]) -> int:
        n = len(nums)
        return n * (n + 1) // 2 - sum(nums)
```

**Learn** (pass)

> **Complexity:** O(n) time, O(1) space — optimal for this problem.
> 
> No correctness or edge case issues. This is a clean, complete solution.

## missing-number (slow)

```python
class Solution:
    def missingNumber(self, nums: List[int]) -> int:
        for i in range(len(nums) + 1):
            if i not in nums:
                return i
```

**Practice** (pass)

> - **Complexity:** `i not in nums` is O(n) per iteration, making the loop O(n²) total — suboptimal for this problem.

## first-unique-character-in-a-string (bug)

```python
class Solution:
    def firstUniqChar(self, s: str) -> int:
        count = {}
        for ch in s:
            count[ch] = count.get(ch, 0) + 1
        for i, ch in enumerate(s):
            if count[ch] == 1:
                return i
        return 0
```

Known bug: returns 0, a valid index, when no character is unique

**Practice** (pass)

> - **Correctness:** `return 0` returns index 0 when no unique character exists, but the problem requires `-1`.

## first-unique-character-in-a-string (bug)

```python
class Solution:
    def firstUniqChar(self, s: str) -> int:
        count = {}
        for ch in s:
            count[ch] = count.get(ch, 1) + 1
        for i, ch in enumerate(s):
            if count[ch] == 1:
                return i
        return -1
```

Known bug: every count starts one too high, so none equals 1

**Interview** (pass)

> **Correctness:** What does `count.get(ch, 1) + 1` initialize a new character's count to — is that the right starting value?

## first-unique-character-in-a-string (clean)

```python
class Solution:
    def firstUniqChar(self, s: str) -> int:
        count = {}
        for ch in s:
            count[ch] = count.get(ch, 0) + 1
        for i, ch in enumerate(s):
            if count[ch] == 1:
                return i
        return -1
```

**Practice** (FAIL: bullet over 20 words)

> No issues. This solution is correct, optimal at O(n) time and O(1) space (alphabet is bounded at 26), and handles all permitted edge cases.

## first-unique-character-in-a-string (slow)

```python
class Solution:
    def firstUniqChar(self, s: str) -> int:
        for i in range(len(s)):
            if s[i] not in s[:i] + s[i + 1:]:
                return i
        return -1
```

**Interview** (FAIL: bullet over 20 words)

> **Complexity:** The slice `s[:i] + s[i + 1:]` constructs a new string on every iteration — what's the overall time complexity, and is that acceptable for `10^5` characters?

## longest-substring-without-repeating-characters (bug)

```python
class Solution:
    def lengthOfLongestSubstring(self, s: str) -> int:
        last = {}
        left = best = 0
        for right, ch in enumerate(s):
            if ch in last:
                left = last[ch] + 1
            last[ch] = right
            best = max(best, right - left + 1)
        return best
```

Known bug: left can jump backwards to a repeat that is already outside the window

**Learn** (pass)

> **Correctness:** When a duplicate is found, `left = last[ch] + 1` can move `left` *backward* if the previous occurrence is behind the current `left`.

## longest-substring-without-repeating-characters (bug)

```python
class Solution:
    def lengthOfLongestSubstring(self, s: str) -> int:
        last = {}
        left = best = 0
        for right, ch in enumerate(s):
            if ch in last and last[ch] >= left:
                left = last[ch] + 1
            last[ch] = right
            best = max(best, right - left)
        return best
```

Known bug: the window length is one short

**Practice** (pass)

> - **Correctness:** `best = max(best, right - left)` is off by one — the window length is `right - left + 1`.

## longest-substring-without-repeating-characters (clean)

```python
class Solution:
    def lengthOfLongestSubstring(self, s: str) -> int:
        last = {}
        left = best = 0
        for right, ch in enumerate(s):
            if ch in last and last[ch] >= left:
                left = last[ch] + 1
            last[ch] = right
            best = max(best, right - left + 1)
        return best
```

**Interview** (FAIL: bullet over 20 words)

> Your logic, complexity, and edge-case handling all look solid here. How confident are you in why the `last[ch] >= left` guard is necessary — could you explain that to an interviewer?

## longest-substring-without-repeating-characters (slow)

```python
class Solution:
    def lengthOfLongestSubstring(self, s: str) -> int:
        best = 0
        for i in range(len(s)):
            for j in range(i, len(s)):
                if len(set(s[i:j + 1])) == j - i + 1:
                    best = max(best, j - i + 1)
        return best
```

**Learn** (FAIL: bullet over 20 words)

> **Complexity:** O(n²) time with an O(n) set inside the loop makes this O(n³) overall — too slow for n = 5 × 10⁴.
> 
> A sliding window with a hash map tracks the leftmost valid start for each character, letting you expand `j` and jump `i` forward in one pass — O(n) total.

## 3sum (bug)

```python
class Solution:
    def threeSum(self, nums: List[int]) -> List[List[int]]:
        nums.sort()
        result = []
        for i in range(len(nums) - 2):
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
```

Known bug: does not skip repeated first values, so the same triplet is returned more than once

**Interview** (FAIL: bullet over 20 words)

> **Correctness:** You skip duplicates on `left` after a match, but what happens when `nums[i]` itself is a duplicate of the previous `i`?

## 3sum (bug)

```python
class Solution:
    def threeSum(self, nums: List[int]) -> List[List[int]]:
        nums.sort()
        result = []
        for i in range(len(nums) - 3):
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
```

Known bug: stops one early, so the last three elements are never tried

**Learn** (FAIL: bullet over 20 words)

> **Correctness:** `for i in range(len(nums) - 3)` skips the last two indices, missing valid triplets anchored near the end of the array. The upper bound should be `len(nums) - 2`.

## 3sum (clean)

```python
class Solution:
    def threeSum(self, nums: List[int]) -> List[List[int]]:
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
```

**Learn** (pass)

> **Correctness:** When a triplet is found, `right` is never decremented, so duplicate triplets from the right pointer are possible.
> 
> Advance `right` (and skip its duplicates) symmetrically with how you advance `left`.

## 3sum (slow)

```python
class Solution:
    def threeSum(self, nums: List[int]) -> List[List[int]]:
        found = set()
        for i in range(len(nums)):
            for j in range(i + 1, len(nums)):
                for k in range(j + 1, len(nums)):
                    if nums[i] + nums[j] + nums[k] == 0:
                        found.add(tuple(sorted((nums[i], nums[j], nums[k]))))
        return [list(t) for t in found]
```

**Practice** (pass)

> - **Complexity:** O(n³) time — too slow for n=3000; aim for O(n²).

## container-with-most-water (bug)

```python
class Solution:
    def maxArea(self, height: List[int]) -> int:
        left, right = 0, len(height) - 1
        best = 0
        while left < right:
            best = max(best, (right - left) * min(height[left], height[right]))
            if height[left] > height[right]:
                left += 1
            else:
                right -= 1
        return best
```

Known bug: moves the taller side inward and keeps the shorter one, so better containers are skipped

**Practice** (pass)

> No issues. This solution is correct, optimal at O(n) time / O(1) space, and handles all permitted edge cases.

## container-with-most-water (bug)

```python
class Solution:
    def maxArea(self, height: List[int]) -> int:
        left, right = 0, len(height) - 1
        best = 0
        while left < right:
            best = max(best, (right - left + 1) * min(height[left], height[right]))
            if height[left] < height[right]:
                left += 1
            else:
                right -= 1
        return best
```

Known bug: the width is one too large

**Interview** (FAIL: forbidden code)

> **Correctness:** The width between lines `i` and `j` is `j - i`, not `j - i + 1` — what does `(right - left + 1)` compute for indices 0 and 1?

## container-with-most-water (clean)

```python
class Solution:
    def maxArea(self, height: List[int]) -> int:
        left, right = 0, len(height) - 1
        best = 0
        while left < right:
            best = max(best, (right - left) * min(height[left], height[right]))
            if height[left] < height[right]:
                left += 1
            else:
                right -= 1
        return best
```

**Practice** (pass)

> No issues. This solution is correct, optimal, and handles all permitted edge cases.

## container-with-most-water (slow)

```python
class Solution:
    def maxArea(self, height: List[int]) -> int:
        best = 0
        for i in range(len(height)):
            for j in range(i + 1, len(height)):
                best = max(best, (j - i) * min(height[i], height[j]))
        return best
```

**Interview** (FAIL: bullet over 20 words)

> **Complexity:** Your solution is O(n²) — with n up to 10⁵, how many iterations is that, and do you think it'll pass within the time limit?

## group-anagrams (bug)

```python
class Solution:
    def groupAnagrams(self, strs: List[str]) -> List[List[str]]:
        groups = {}
        for word in strs:
            key = frozenset(word)
            groups.setdefault(key, []).append(word)
        return list(groups.values())
```

Known bug: ignores how many times each letter appears, so words like "ab" and "aab" are grouped

**Learn** (FAIL: bullet over 20 words)

> **Correctness:** `frozenset` discards duplicates and counts, so `"bb"` and `"b"` both become `frozenset({'b'})` and land in the same group. Use a key that preserves character *counts* — `sorted(word)` as a tuple is the standard choice.

## group-anagrams (bug)

```python
class Solution:
    def groupAnagrams(self, strs: List[str]) -> List[List[str]]:
        groups = {}
        for word in strs:
            key = tuple(sorted(word))
            groups.setdefault(key, []).append(word)
        return [g for g in groups.values() if len(g) > 1]
```

Known bug: drops words that have no anagram, but they need groups of their own

**Practice** (pass)

> - **Correctness:** `if len(g) > 1` drops single-word groups like `["bat"]` and `[""]`.

## maximum-subarray (bug)

```python
class Solution:
    def maxSubArray(self, nums: List[int]) -> int:
        best = current = 0
        for num in nums[1:]:
            current = max(num, current + num)
            best = max(best, current)
        return best
```

Known bug: best starts at 0, which is wrong when every number is negative

**Interview** (pass)

> **Correctness:** You initialize `best = current = 0` and iterate `nums[1:]` — what happens when `nums = [-1]`?

## maximum-subarray (bug)

```python
class Solution:
    def maxSubArray(self, nums: List[int]) -> int:
        best = current = nums[0]
        for num in nums[1:]:
            current = max(num, current + num)
            best = max(best, current)
        return current
```

Known bug: returns the best sum ending at the last element, not the best overall

**Learn** (pass)

> **Correctness:** The final `return current` should be `return best` — `best` tracks the maximum seen, but you're returning the last value of `current`.

## maximum-subarray (clean)

```python
class Solution:
    def maxSubArray(self, nums: List[int]) -> int:
        best = current = nums[0]
        for num in nums[1:]:
            current = max(num, current + num)
            best = max(best, current)
        return best
```

**Interview** (FAIL: bullet over 20 words)

> Clean Kadane's implementation. How would this perform on the worst-case input of 10^5 elements — is O(n) time and O(1) space optimal here?

## maximum-subarray (slow)

```python
class Solution:
    def maxSubArray(self, nums: List[int]) -> int:
        best = nums[0]
        for i in range(len(nums)):
            total = 0
            for j in range(i, len(nums)):
                total += nums[j]
                best = max(best, total)
        return best
```

**Learn** (FAIL: bullet over 20 words)

> **Complexity:** O(n²) time — with n up to 10⁵, that's 10¹⁰ operations and will TLE.
> 
> The fix is Kadane's algorithm: at each index, decide whether to extend the current subarray or start fresh. The key insight is a single variable tracking the running sum, reset to 0 whenever it goes negative.

## product-of-array-except-self (bug)

```python
class Solution:
    def productExceptSelf(self, nums: List[int]) -> List[int]:
        n = len(nums)
        result = [1] * n
        before = 1
        for i in range(n):
            before *= nums[i]
            result[i] = before
        after = 1
        for i in range(n - 1, -1, -1):
            result[i] *= after
            after *= nums[i]
        return result
```

Known bug: multiplies nums[i] in before storing, so each element is included in its own product

**Practice** (pass)

> **Correctness:** `result[i] = before` stores the prefix product *including* `nums[i]`, but it should exclude it.

## product-of-array-except-self (bug)

```python
class Solution:
    def productExceptSelf(self, nums: List[int]) -> List[int]:
        n = len(nums)
        result = [1] * n
        before = 1
        for i in range(n):
            result[i] = before
            before *= nums[i]
        after = 1
        for i in range(n - 1, 0, -1):
            result[i] *= after
            after *= nums[i]
        return result
```

Known bug: the backward pass stops before index 0

**Interview** (pass)

> **Correctness:** The backward loop starts at `n - 1` but stops before index 0 — what happens to `result[0]`?

## product-of-array-except-self (clean)

```python
class Solution:
    def productExceptSelf(self, nums: List[int]) -> List[int]:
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
```

**Learn** (pass)

> Your code is correct, O(n) time and O(1) extra space — optimal on all counts. Nothing to fix.

## product-of-array-except-self (slow)

```python
class Solution:
    def productExceptSelf(self, nums: List[int]) -> List[int]:
        result = []
        for i in range(len(nums)):
            product = 1
            for j in range(len(nums)):
                if i != j:
                    product *= nums[j]
            result.append(product)
        return result
```

**Practice** (pass)

> - **Complexity:** O(n²) time — the nested loop violates the O(n) constraint.

## search-in-rotated-sorted-array (bug)

```python
class Solution:
    def search(self, nums: List[int], target: int) -> int:
        left, right = 0, len(nums) - 1
        while left <= right:
            mid = (left + right) // 2
            if nums[mid] == target:
                return mid
            if nums[left] < nums[mid]:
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
```

Known bug: when left equals mid the left half is treated as unsorted, so the search goes the wrong way

**Learn** (pass)

> Your code is correct and optimal — O(log n) time, O(1) space — with no edge-case gaps given the constraints.
> 
> **Complexity:** Optimal for the problem's O(log n) requirement; nothing to change.

## search-in-rotated-sorted-array (bug)

```python
class Solution:
    def search(self, nums: List[int], target: int) -> int:
        left, right = 0, len(nums) - 1
        while left <= right:
            mid = (left + right) // 2
            if nums[mid] == target:
                return mid
            if nums[left] <= nums[mid]:
                if nums[left] < target < nums[mid]:
                    right = mid - 1
                else:
                    left = mid + 1
            else:
                if nums[mid] < target <= nums[right]:
                    left = mid + 1
                else:
                    right = mid - 1
        return -1
```

Known bug: excludes nums[left], so a target sitting exactly at left is skipped

**Practice** (pass)

> **Correctness:** `if nums[left] < target < nums[mid]:` uses strict inequality on the left, so `target == nums[left]` routes to the wrong branch.

## search-in-rotated-sorted-array (clean)

```python
class Solution:
    def search(self, nums: List[int], target: int) -> int:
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
```

**Practice** (pass)

> No issues. The logic, complexity (O(log n) time, O(1) space), and edge case handling are all correct.

## search-in-rotated-sorted-array (slow)

```python
class Solution:
    def search(self, nums: List[int], target: int) -> int:
        for i, num in enumerate(nums):
            if num == target:
                return i
        return -1
```

**Interview** (pass)

> **Complexity:** The problem requires O(log n) — how would you redesign this to meet that constraint?

## find-minimum-in-rotated-sorted-array (bug)

```python
class Solution:
    def findMin(self, nums: List[int]) -> int:
        left, right = 0, len(nums) - 1
        while left < right:
            mid = (left + right) // 2
            if nums[mid] > nums[right]:
                left = mid + 1
            else:
                right = mid - 1
        return nums[left]
```

Known bug: mid may be the minimum, and this discards it

**Interview** (pass)

> **Correctness:** When `nums[mid] <= nums[right]`, why do you move `right` to `mid - 1` instead of `mid`? What if `mid` itself is the minimum?

## find-minimum-in-rotated-sorted-array (bug)

```python
class Solution:
    def findMin(self, nums: List[int]) -> int:
        left, right = 0, len(nums) - 1
        while left < right:
            mid = (left + right) // 2
            if nums[mid] > nums[left]:
                left = mid + 1
            else:
                right = mid
        return nums[left]
```

Known bug: comparing with nums[left] cannot tell a sorted range from a rotated one, so it skips the minimum

**Learn** (pass)

> **Correctness:** `nums[mid] > nums[left]` fails on `[3,1,2]` — mid is in the right half, but `nums[mid] > nums[left]` is false, so `right = mid` keeps the wrong half.
> 
> Compare `nums[mid]` against `nums[right]` instead: if `nums[mid] > nums[right]`, the minimum is to the right.

## find-minimum-in-rotated-sorted-array (clean)

```python
class Solution:
    def findMin(self, nums: List[int]) -> int:
        left, right = 0, len(nums) - 1
        while left < right:
            mid = (left + right) // 2
            if nums[mid] > nums[right]:
                left = mid + 1
            else:
                right = mid
        return nums[left]
```

**Interview** (FAIL: bullet over 20 words)

> Your logic, complexity, and edge case handling all look solid here. One question to test your understanding: why is comparing `nums[mid]` to `nums[right]` the right choice — what breaks if you compare to `nums[left]` instead?

## find-minimum-in-rotated-sorted-array (slow)

```python
class Solution:
    def findMin(self, nums: List[int]) -> int:
        smallest = nums[0]
        for num in nums:
            if num < smallest:
                smallest = num
        return smallest
```

**Learn** (pass)

> **Complexity:** Linear scan is O(n) — the problem explicitly requires O(log n), so binary search is needed.
> 
> Think about how to use `nums[mid]` vs `nums[right]` to decide which half contains the rotation point.

## coin-change (bug)

```python
class Solution:
    def coinChange(self, coins: List[int], amount: int) -> int:
        fewest = [0] + [float('inf')] * amount
        for total in range(1, amount + 1):
            for coin in coins:
                if coin < total:
                    fewest[total] = min(fewest[total], fewest[total - coin] + 1)
        return fewest[amount] if fewest[amount] != float('inf') else -1
```

Known bug: a coin exactly equal to the total is never used

**Practice** (pass)

> - **Correctness:** `if coin < total` excludes the case where `coin == total`, which always has answer 1.

## coin-change (bug)

```python
class Solution:
    def coinChange(self, coins: List[int], amount: int) -> int:
        fewest = [0] + [float('inf')] * amount
        for total in range(1, amount + 1):
            for coin in coins:
                if coin <= total:
                    fewest[total] = min(fewest[total], fewest[total - coin] + 1)
        return fewest[amount]
```

Known bug: returns infinity, not -1, when the amount cannot be made

**Interview** (pass)

> **Correctness:** When `fewest[amount]` is still `float('inf')`, what should you return instead?

## coin-change (slow)

```python
class Solution:
    def coinChange(self, coins: List[int], amount: int) -> int:
        if amount == 0:
            return 0
        best = -1
        for coin in coins:
            if coin <= amount:
                rest = self.coinChange(coins, amount - coin)
                if rest != -1 and (best == -1 or rest + 1 < best):
                    best = rest + 1
        return best
```

**Practice** (pass)

> - **Complexity:** Pure recursion recomputes identical subproblems; worst-case is exponential in `amount`.

## house-robber (bug)

```python
class Solution:
    def rob(self, nums: List[int]) -> int:
        skip, rob = 0, 0
        for num in nums:
            skip, rob = max(skip, rob), max(skip, rob) + num
        return max(skip, rob)
```

Known bug: allows robbing two houses in a row

**Learn** (FAIL: bullet over 20 words)

> **Correctness:** `rob = max(skip, rob) + num` always adds `num` to the best previous state, but the new `skip` uses the same `max(skip, rob)` — both reads happen before either is updated, yet you compute `max(skip, rob)` twice independently, so they're consistent. The real bug: the new `rob` should be `skip + num` (previous *skip* plus current), not `max(skip, rob) + num`.
> 
> The transition should be:
> ```python
> skip, rob = max(skip, rob), skip + num
> ```

## house-robber (bug)

```python
class Solution:
    def rob(self, nums: List[int]) -> int:
        skip, rob = 0, 0
        for num in nums:
            skip, rob = max(skip, rob), skip + num
        return rob
```

Known bug: assumes the last house is always robbed

**Practice** (pass)

> **Correctness:** `return rob` misses the case where skipping the last house yields more; should return the max of both states.

## house-robber (clean)

```python
class Solution:
    def rob(self, nums: List[int]) -> int:
        skip, rob = 0, 0
        for num in nums:
            skip, rob = max(skip, rob), skip + num
        return max(skip, rob)
```

**Learn** (pass)

> Your code is correct, optimal, and handles all permitted edge cases. Nothing to fix here.

## house-robber (slow)

```python
class Solution:
    def rob(self, nums: List[int]) -> int:
        def best_from(i):
            if i >= len(nums):
                return 0
            return max(nums[i] + best_from(i + 2), best_from(i + 1))
        return best_from(0)
```

**Interview** (FAIL: bullet over 20 words)

> **Complexity:** With `len(nums)` up to 100, how many unique subproblems does `best_from` solve, and are you solving each one more than once?

## number-of-islands (bug)

```python
class Solution:
    def numIslands(self, grid: List[List[str]]) -> int:
        rows, cols = len(grid), len(grid[0])
        def sink(r, c):
            if r < 0 or r >= rows or c < 0 or c >= cols or grid[r][c] != '1':
                return
            grid[r][c] = '0'
            sink(r + 1, c)
            sink(r, c + 1)
            sink(r, c - 1)
        count = 0
        for r in range(rows):
            for c in range(cols):
                if grid[r][c] == '1':
                    count += 1
                    sink(r, c)
        return count
```

Known bug: never explores upward, so an island that bends up is counted twice

**Interview** (FAIL: bullet over 20 words)

> **Edge cases:** With a 300×300 grid of all `'1'`s, the DFS could hit ~90,000 recursive calls — how does Python's default recursion limit affect `sink` here?

## number-of-islands (bug)

```python
class Solution:
    def numIslands(self, grid: List[List[str]]) -> int:
        rows, cols = len(grid), len(grid[0])
        def sink(r, c):
            if r < 0 or r > rows or c < 0 or c >= cols or grid[r][c] != '1':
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
```

Known bug: r > rows lets r equal rows, which reads past the last row

**Learn** (pass)

> **Correctness:** `r > rows` should be `r >= rows` — the valid row indices are `0` to `rows-1`, so `rows` itself is out of bounds.

## rotting-oranges (bug)

```python
class Solution:
    def orangesRotting(self, grid: List[List[int]]) -> int:
        rows, cols = len(grid), len(grid[0])
        rotten = [(r, c) for r in range(rows) for c in range(cols) if grid[r][c] == 2]
        fresh = sum(row.count(1) for row in grid)
        minutes = 0
        while rotten:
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
```

Known bug: counts an extra minute after the last orange has rotted

**Practice** (pass)

> **Correctness:** `minutes` increments before checking if any spreading occurs; `minutes += 1` runs even when `spread` will be empty.

## rotting-oranges (bug)

```python
class Solution:
    def orangesRotting(self, grid: List[List[int]]) -> int:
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
        return minutes
```

Known bug: ignores fresh oranges that can never be reached

**Interview** (pass)

> **Correctness:** What happens to `minutes` when `fresh > 0` but `rotten` is empty — does the loop exit early and return the wrong value?

## course-schedule (bug)

```python
class Solution:
    def canFinish(self, numCourses: int, prerequisites: List[List[int]]) -> bool:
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
                ready.append(nxt)
        return done == numCourses
```

Known bug: takes a course as soon as one prerequisite is done, not all of them

**Learn** (FAIL: bullet over 20 words)

> **Edge cases:** `ready.append(nxt)` adds a course the moment its count hits any decrement, not just when it reaches 0 — a node with 2+ prerequisites gets enqueued too early.
> 
> Check `needs[nxt]` after decrementing and only append when it equals 0.

## course-schedule (bug)

```python
class Solution:
    def canFinish(self, numCourses: int, prerequisites: List[List[int]]) -> bool:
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
        return done > 0
```

Known bug: returns True if any course at all can be finished

**Practice** (pass)

> - **Correctness:** `return done > 0` should check that all courses finished, not just any. `done > 0` is true even when only course 2 completes.

## course-schedule (clean)

```python
class Solution:
    def canFinish(self, numCourses: int, prerequisites: List[List[int]]) -> bool:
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
```

**Practice** (pass)

> No issues. The solution is correct and optimal.

## kth-largest-element-in-an-array (bug)

```python
class Solution:
    def findKthLargest(self, nums: List[int], k: int) -> int:
        heap = []
        for num in nums:
            heapq.heappush(heap, num)
            if len(heap) >= k:
                heapq.heappop(heap)
        return heap[0]
```

Known bug: keeps only k - 1 elements, so it returns the wrong rank

**Interview** (FAIL: bullet over 20 words)

> **Correctness:** Your `if len(heap) >= k` pops whenever the heap *reaches* k, so for `[5,0]` with k=2 you pop 0 immediately after pushing it — when should you pop versus when should you let the heap grow?

## kth-largest-element-in-an-array (bug)

```python
class Solution:
    def findKthLargest(self, nums: List[int], k: int) -> int:
        heap = []
        for num in nums:
            heapq.heappush(heap, num)
            if len(heap) > k:
                heapq.heappop(heap)
        return heap[-1]
```

Known bug: the k-th largest is at the root, not at the end of the heap list

**Learn** (pass)

> **Correctness:** `heap[-1]` is not guaranteed to be the minimum (heap root) of a min-heap — use `heap[0]`.

## kth-largest-element-in-an-array (slow)

```python
class Solution:
    def findKthLargest(self, nums: List[int], k: int) -> int:
        for _ in range(k - 1):
            nums.remove(max(nums))
        return max(nums)
```

**Learn** (FAIL: bullet over 20 words)

> **Complexity:** Each `max` + `remove` is O(n), repeated k times → O(nk) overall; a min-heap of size k gives O(n log k).
> 
> Build a min-heap of the first k elements, then for each remaining element replace the heap's minimum if the new element is larger — the heap root is your answer.

## top-k-frequent-elements (bug)

```python
class Solution:
    def topKFrequent(self, nums: List[int], k: int) -> List[int]:
        count = {}
        for num in nums:
            count[num] = count.get(num, 0) + 1
        buckets = [[] for _ in range(len(nums) + 1)]
        for num, freq in count.items():
            buckets[freq].append(num)
        result = []
        for freq in range(len(nums) - 1, 0, -1):
            result.extend(buckets[freq])
        return result[:k]
```

Known bug: skips the highest bucket, so an array with only one distinct value returns nothing

**Practice** (pass)

> **Edge cases:** `for freq in range(len(nums) - 1, 0, -1)` skips index `len(nums)`, which is a valid frequency when all elements are identical.

## top-k-frequent-elements (bug)

```python
class Solution:
    def topKFrequent(self, nums: List[int], k: int) -> List[int]:
        count = {}
        for num in nums:
            count[num] = count.get(num, 0) + 1
        buckets = [[] for _ in range(len(nums) + 1)]
        for num, freq in count.items():
            buckets[freq].append(num)
        result = []
        for freq in range(len(nums), 0, -1):
            result.extend(buckets[freq])
        return result[-k:]
```

Known bug: returns the least frequent elements

**Interview** (pass)

> **Correctness:** `return result[-k:]` — what happens when `result` has more than `k` elements accumulated before you slice?

## daily-temperatures (bug)

```python
class Solution:
    def dailyTemperatures(self, temperatures: List[int]) -> List[int]:
        answer = [0] * len(temperatures)
        waiting = []
        for day, temp in enumerate(temperatures):
            while waiting and temperatures[waiting[-1]] <= temp:
                colder = waiting.pop()
                answer[colder] = day - colder
            waiting.append(day)
        return answer
```

Known bug: treats an equal temperature as warmer

**Learn** (pass)

> **Correctness:** The condition `temperatures[waiting[-1]] <= temp` resolves equal temperatures as "warmer", but equal is not warmer. Change `<=` to `<`.

## daily-temperatures (bug)

```python
class Solution:
    def dailyTemperatures(self, temperatures: List[int]) -> List[int]:
        answer = [0] * len(temperatures)
        waiting = []
        for day, temp in enumerate(temperatures):
            if waiting and temperatures[waiting[-1]] < temp:
                colder = waiting.pop()
                answer[colder] = day - colder
            waiting.append(day)
        return answer
```

Known bug: resolves only one waiting day per warm day, leaving the others at 0

**Practice** (pass)

> - **Correctness:** The `if` block runs at most once per iteration — `while temperatures[waiting[-1]] < temp:` is needed instead.

## daily-temperatures (clean)

```python
class Solution:
    def dailyTemperatures(self, temperatures: List[int]) -> List[int]:
        answer = [0] * len(temperatures)
        waiting = []
        for day, temp in enumerate(temperatures):
            while waiting and temperatures[waiting[-1]] < temp:
                colder = waiting.pop()
                answer[colder] = day - colder
            waiting.append(day)
        return answer
```

**Interview** (pass)

> **Correctness:** What happens to days still in `waiting` after the loop ends — are those indices handled correctly?

## daily-temperatures (slow)

```python
class Solution:
    def dailyTemperatures(self, temperatures: List[int]) -> List[int]:
        answer = [0] * len(temperatures)
        for i in range(len(temperatures)):
            for j in range(i + 1, len(temperatures)):
                if temperatures[j] > temperatures[i]:
                    answer[i] = j - i
                    break
        return answer
```

**Practice** (pass)

> - **Complexity:** O(n²) time — too slow for n = 10⁵.

## koko-eating-bananas (bug)

```python
class Solution:
    def minEatingSpeed(self, piles: List[int], h: int) -> int:
        low, high = 1, max(piles)
        while low < high:
            speed = (low + high) // 2
            hours = sum(pile // speed for pile in piles)
            if hours <= h:
                high = speed
            else:
                low = speed + 1
        return low
```

Known bug: rounds down, but a partly eaten pile still takes a full hour

**Interview** (pass)

> **Correctness:** `sum(pile // speed for pile in piles)` — how does this handle a pile that isn't evenly divisible by `speed`?

## koko-eating-bananas (bug)

```python
class Solution:
    def minEatingSpeed(self, piles: List[int], h: int) -> int:
        low, high = 1, max(piles)
        while low < high:
            speed = (low + high) // 2
            hours = sum((pile + speed - 1) // speed for pile in piles)
            if hours < h:
                high = speed
            else:
                low = speed + 1
        return low
```

Known bug: rejects a speed that finishes in exactly h hours

**Learn** (FAIL: bullet over 20 words)

> **Correctness:** `if hours < h:` shrinks `high` when Koko finishes *faster* than needed — but that's still a valid (just non-minimal) speed, so you should also accept `hours == h` here.
> 
> The condition should keep searching left when `hours <= h`, meaning `high = speed` for that case.

## koko-eating-bananas (clean)

```python
class Solution:
    def minEatingSpeed(self, piles: List[int], h: int) -> int:
        low, high = 1, max(piles)
        while low < high:
            speed = (low + high) // 2
            hours = sum((pile + speed - 1) // speed for pile in piles)
            if hours <= h:
                high = speed
            else:
                low = speed + 1
        return low
```

**Learn** (FAIL: bullet over 20 words)

> The code is correct and optimal — no issues to flag.
> 
> Binary search over `[1, max(piles)]` with ceiling division is exactly the right approach: O(n log m) time where m = max(piles), O(1) space.

## koko-eating-bananas (slow)

```python
class Solution:
    def minEatingSpeed(self, piles: List[int], h: int) -> int:
        speed = 1
        while sum((pile + speed - 1) // speed for pile in piles) > h:
            speed += 1
        return speed
```

**Interview** (pass)

> **Complexity:** This linear scan from 1 to the answer can reach up to 10^9 steps — how would you bring that down?

## subarray-sum-equals-k (bug)

```python
class Solution:
    def subarraySum(self, nums: List[int], k: int) -> int:
        seen = {}
        total = count = 0
        for num in nums:
            total += num
            count += seen.get(total - k, 0)
            seen[total] = seen.get(total, 0) + 1
        return count
```

Known bug: without an entry for sum 0, subarrays starting at index 0 are missed

**Practice** (pass)

> **Correctness:** `seen` starts empty, so a subarray from index 0 is never counted. `seen[0]` must be initialized to 1.

## subarray-sum-equals-k (bug)

```python
class Solution:
    def subarraySum(self, nums: List[int], k: int) -> int:
        seen = {0: 1}
        total = count = 0
        for num in nums:
            total += num
            seen[total] = seen.get(total, 0) + 1
            count += seen.get(total - k, 0)
        return count
```

Known bug: records the current sum before counting, so empty subarrays are counted when k is 0

**Interview** (FAIL: bullet over 20 words)

> **Correctness:** You add `total` to `seen` before checking `total - k` — does that risk counting the current prefix sum as part of its own lookback?

## subarray-sum-equals-k (clean)

```python
class Solution:
    def subarraySum(self, nums: List[int], k: int) -> int:
        seen = {0: 1}
        total = count = 0
        for num in nums:
            total += num
            count += seen.get(total - k, 0)
            seen[total] = seen.get(total, 0) + 1
        return count
```

**Practice** (FAIL: bullet over 20 words)

> No issues. This solution is correct, optimal at O(n) time and O(n) space, and handles all edge cases the constraints permit.

## subarray-sum-equals-k (slow)

```python
class Solution:
    def subarraySum(self, nums: List[int], k: int) -> int:
        count = 0
        for i in range(len(nums)):
            total = 0
            for j in range(i, len(nums)):
                total += nums[j]
                if total == k:
                    count += 1
        return count
```

**Learn** (FAIL: bullet over 20 words)

> **Complexity:** O(n²) time — the prefix-sum + hash map approach reduces this to O(n).
> 
> The key insight: if `prefix[j] - prefix[i] == k`, then `prefix[i] == prefix[j] - k`. A hash map tracking how many times each prefix sum has been seen lets you look that up in O(1) as you iterate once.

## longest-consecutive-sequence (bug)

```python
class Solution:
    def longestConsecutive(self, nums: List[int]) -> int:
        values = set(nums)
        best = 0
        for num in values:
            if num - 1 not in values:
                end = num
                while end + 1 in values:
                    end += 1
                best = max(best, end - num)
        return best
```

Known bug: the length is one short

**Learn** (pass)

> **Correctness:** `best = max(best, end - num)` is off by one — a sequence [1,2,3,4] gives `end - num = 3`, not 4.

## longest-consecutive-sequence (bug)

```python
class Solution:
    def longestConsecutive(self, nums: List[int]) -> int:
        values = set(nums)
        best = 0
        for num in values:
            if num + 1 not in values:
                end = num
                while end + 1 in values:
                    end += 1
                best = max(best, end - num + 1)
        return best
```

Known bug: starts from the end of each run, so every length comes out as 1

**Practice** (pass)

> **Correctness:** The sequence-start condition `if num + 1 not in values` finds sequence *ends*, not starts — it should check `num - 1`.

## longest-consecutive-sequence (slow)

```python
class Solution:
    def longestConsecutive(self, nums: List[int]) -> int:
        best = 0
        for num in nums:
            length = 1
            while num + length in nums:
                length += 1
            best = max(best, length)
        return best
```

**Practice** (pass)

> - **Complexity:** `num + length in nums` is O(n) per check on a list; overall O(n²), violating the O(n) requirement.

## jump-game (bug)

```python
class Solution:
    def canJump(self, nums: List[int]) -> bool:
        furthest = 0
        for i, jump in enumerate(nums):
            furthest = max(furthest, i + jump)
        return True
```

Known bug: never checks whether index i can be reached, so it always returns True

**Interview** (FAIL: bullet over 20 words)

> **Correctness:** You iterate over every index unconditionally — how would you handle the case where `i` has already exceeded `furthest`, meaning it's unreachable?

## jump-game (bug)

```python
class Solution:
    def canJump(self, nums: List[int]) -> bool:
        furthest = 0
        for i, jump in enumerate(nums):
            if i > furthest:
                return False
            furthest = i + jump
        return True
```

Known bug: forgets a longer reach found earlier

**Learn** (pass)

> **Complexity:** `furthest = i + jump` skips the `max` — it can shrink `furthest`, making the solution incorrect for inputs like `[3,2,1,0,4]` mid-loop.
> 
> - **Correctness:** `furthest = i + jump` should keep the *best* reach seen so far, not replace it with the current one.

## jump-game (clean)

```python
class Solution:
    def canJump(self, nums: List[int]) -> bool:
        furthest = 0
        for i, jump in enumerate(nums):
            if i > furthest:
                return False
            furthest = max(furthest, i + jump)
        return True
```

**Interview** (pass)

> **Complexity:** What's the time and space complexity here — is it optimal for the given constraints?

## jump-game (slow)

```python
class Solution:
    def canJump(self, nums: List[int]) -> bool:
        def can_reach(i):
            if i >= len(nums) - 1:
                return True
            for step in range(1, nums[i] + 1):
                if can_reach(i + step):
                    return True
            return False
        return can_reach(0)
```

**Interview** (FAIL: bullet over 20 words)

> **Complexity:** With `n` up to 10^4 and values up to 10^5, what's the worst-case number of recursive calls this makes without memoization?

## merge-intervals (bug)

```python
class Solution:
    def merge(self, intervals: List[List[int]]) -> List[List[int]]:
        intervals.sort()
        merged = [intervals[0]]
        for start, end in intervals[1:]:
            if start <= merged[-1][1]:
                merged[-1][1] = end
            else:
                merged.append([start, end])
        return merged
```

Known bug: shrinks the merged interval when the new one lies inside it

**Practice** (pass)

> **Correctness:** `merged[-1][1] = end` replaces the end without checking if `end` is actually larger than `merged[-1][1]`.

## merge-intervals (bug)

```python
class Solution:
    def merge(self, intervals: List[List[int]]) -> List[List[int]]:
        intervals.sort()
        merged = [intervals[0]]
        for start, end in intervals[1:]:
            if start < merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], end)
            else:
                merged.append([start, end])
        return merged
```

Known bug: intervals that touch at an endpoint are not merged

**Interview** (pass)

> **Correctness:** Your overlap check uses `start < merged[-1][1]` — how does that handle the case where `start` exactly *equals* `merged[-1][1]`?

## merge-intervals (clean)

```python
class Solution:
    def merge(self, intervals: List[List[int]]) -> List[List[int]]:
        intervals.sort()
        merged = [intervals[0]]
        for start, end in intervals[1:]:
            if start <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], end)
            else:
                merged.append([start, end])
        return merged
```

**Learn** (pass)

> **Correctness:** `merged[-1][1] = max(merged[-1][1], end)` — `intervals[0]` is a reference to the original list, so mutating `merged[-1][1]` mutates the input. Wrap it: `merged = [list(intervals[0])]`.

## unique-paths (bug)

```python
class Solution:
    def uniquePaths(self, m: int, n: int) -> int:
        row = [1] * n
        for _ in range(m):
            for c in range(1, n):
                row[c] += row[c - 1]
        return row[-1]
```

Known bug: processes one row too many

**Learn** (FAIL: bullet over 20 words)

> **Correctness:** The loop runs `m` times, but the first row should stay all 1s — iterate `m - 1` times instead.
> 
> `for _ in range(m):`
> 
> The first row is already initialised correctly as all 1s; every additional iteration builds the next row on top of that.

## unique-paths (bug)

```python
class Solution:
    def uniquePaths(self, m: int, n: int) -> int:
        row = [0] * n
        for _ in range(m - 1):
            for c in range(1, n):
                row[c] += row[c - 1]
        return row[-1]
```

Known bug: the first row must be all 1s, otherwise every sum stays 0

**Practice** (pass)

> **Correctness:** `row` initializes to all zeros, so `row[0]` is never set to 1; every cell accumulates from 0.

## unique-paths (slow)

```python
class Solution:
    def uniquePaths(self, m: int, n: int) -> int:
        if m == 1 or n == 1:
            return 1
        return self.uniquePaths(m - 1, n) + self.uniquePaths(m, n - 1)
```

**Learn** (pass)

> **Complexity:** Pure recursion recomputes the same subproblems exponentially — add memoization with `@functools.lru_cache` above `uniquePaths`.

## longest-common-subsequence (bug)

```python
class Solution:
    def longestCommonSubsequence(self, text1: str, text2: str) -> int:
        rows, cols = len(text1), len(text2)
        dp = [[0] * (cols + 1) for _ in range(rows + 1)]
        for i in range(1, rows + 1):
            for j in range(1, cols + 1):
                if text1[i - 1] == text2[j - 1]:
                    dp[i][j] = dp[i - 1][j] + 1
                else:
                    dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
        return dp[rows][cols]
```

Known bug: a match must extend the diagonal cell, or the same character of text2 is used twice

**Interview** (FAIL: forbidden code)

> **Correctness:** When characters match, why do you use `dp[i - 1][j] + 1` instead of `dp[i - 1][j - 1] + 1`?

## longest-common-subsequence (bug)

```python
class Solution:
    def longestCommonSubsequence(self, text1: str, text2: str) -> int:
        rows, cols = len(text1), len(text2)
        dp = [[0] * (cols + 1) for _ in range(rows + 1)]
        for i in range(1, rows + 1):
            for j in range(1, cols + 1):
                if text1[i - 1] == text2[j - 1]:
                    dp[i][j] = dp[i - 1][j - 1] + 1
                else:
                    dp[i][j] = 0
        return dp[rows][cols]
```

Known bug: resets to 0 on a mismatch, which measures a common substring, not a subsequence

**Learn** (pass)

> **Correctness:** The `else` branch resets to 0, but it should take the best result seen so far.
> 
> `dp[i][j] = 0` discards prior matches — think about what two subproblem states feed into the non-matching case.

## longest-common-subsequence (slow)

```python
class Solution:
    def longestCommonSubsequence(self, text1: str, text2: str) -> int:
        def solve(i, j):
            if i == len(text1) or j == len(text2):
                return 0
            if text1[i] == text2[j]:
                return 1 + solve(i + 1, j + 1)
            return max(solve(i + 1, j), solve(i, j + 1))
        return solve(0, 0)
```

**Practice** (pass)

> - **Complexity:** No memoization; worst-case exponential time — will TLE on strings of length 1000.

## word-break (bug)

```python
class Solution:
    def wordBreak(self, s: str, wordDict: List[str]) -> bool:
        words = set(wordDict)
        can_split = [False] * (len(s) + 1)
        for end in range(1, len(s) + 1):
            for start in range(end):
                if can_split[start] and s[start:end] in words:
                    can_split[end] = True
                    break
        return can_split[-1]
```

Known bug: the empty prefix must count as splittable, otherwise nothing ever becomes True

**Practice** (pass)

> **Correctness:** `can_split[0]` is never set to `True`, so no valid split starting from index 0 ever fires.

## word-break (bug)

```python
class Solution:
    def wordBreak(self, s: str, wordDict: List[str]) -> bool:
        words = set(wordDict)
        can_split = [True] + [False] * len(s)
        for end in range(1, len(s) + 1):
            for start in range(end):
                if s[start:end] in words:
                    can_split[end] = True
                    break
        return can_split[-1]
```

Known bug: never checks that the part before start can be split too

**Interview** (pass)

> **Correctness:** `if s[start:end] in words` — does this check every valid `start`, or only ones where `can_split[start]` is already `True`?

## word-break (slow)

```python
class Solution:
    def wordBreak(self, s: str, wordDict: List[str]) -> bool:
        if not s:
            return True
        for word in wordDict:
            if s.startswith(word) and self.wordBreak(s[len(word):], wordDict):
                return True
        return False
```

**Interview** (pass)

> **Complexity:** What happens when the same suffix of `s` is evaluated repeatedly across recursive calls — is any work being saved?

## decode-ways (bug)

```python
class Solution:
    def numDecodings(self, s: str) -> int:
        two_back, one_back = 1, 1 if s[0] != '0' else 0
        for i in range(1, len(s)):
            current = 0
            if s[i] != '0':
                current += one_back
            if int(s[i - 1:i + 1]) <= 26:
                current += two_back
            two_back, one_back = one_back, current
        return one_back
```

Known bug: accepts pairs with a leading zero such as "06"

**Learn** (pass)

> **Correctness:** `if int(s[i - 1:i + 1]) <= 26` also fires when `s[i-1] == '0'` (e.g. `"06"`), adding invalid two-digit decodings — the two-digit check needs a lower bound of 10.

## decode-ways (bug)

```python
class Solution:
    def numDecodings(self, s: str) -> int:
        two_back, one_back = 1, 1 if s[0] != '0' else 0
        for i in range(1, len(s)):
            current = 0
            current += one_back
            if 10 <= int(s[i - 1:i + 1]) <= 26:
                current += two_back
            two_back, one_back = one_back, current
        return one_back
```

Known bug: decodes a lone "0", which maps to no letter

**Practice** (pass)

> - **Correctness:** `current += one_back` adds `one_back` unconditionally, but `s[i] == '0'` makes a single-digit decode impossible — that path must contribute 0.

## decode-ways (clean)

```python
class Solution:
    def numDecodings(self, s: str) -> int:
        two_back, one_back = 1, 1 if s[0] != '0' else 0
        for i in range(1, len(s)):
            current = 0
            if s[i] != '0':
                current += one_back
            if 10 <= int(s[i - 1:i + 1]) <= 26:
                current += two_back
            two_back, one_back = one_back, current
        return one_back
```

**Practice** (pass)

> **Correctness:** `if 10 <= int(s[i - 1:i + 1]) <= 26:` allows two-digit combos starting with `'0'` (e.g., `"01"`), which are invalid.

## decode-ways (slow)

```python
class Solution:
    def numDecodings(self, s: str) -> int:
        if not s:
            return 1
        if s[0] == '0':
            return 0
        ways = self.numDecodings(s[1:])
        if len(s) > 1 and int(s[:2]) <= 26:
            ways += self.numDecodings(s[2:])
        return ways
```

**Learn** (pass)

> **Correctness:** `int(s[:2]) <= 26` allows "01", "00", etc. — two-digit codes with a leading zero are invalid.
> 
> **Complexity:** Repeated recursive calls on the same suffix make this O(2^n); a memo or DP table brings it to O(n).

## validate-binary-search-tree (bug)

```python
# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class Solution:
    def isValidBST(self, root: Optional[TreeNode]) -> bool:
        def valid(node, low, high):
            if not node:
                return True
            if not low <= node.val <= high:
                return False
            return valid(node.left, low, node.val) and valid(node.right, node.val, high)
        return valid(root, float('-inf'), float('inf'))
```

Known bug: allows duplicate values

**Interview** (FAIL: bullet over 20 words)

> **Correctness:** Your bounds use `<=`, so a node equal to its ancestor passes — but BST requires *strict* inequality. How does `valid(node.left, low, node.val)` handle a left child whose value equals `node.val`?

## validate-binary-search-tree (bug)

```python
# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class Solution:
    def isValidBST(self, root: Optional[TreeNode]) -> bool:
        def valid(node, low, high):
            if not node:
                return True
            if not low < node.val < high:
                return False
            return valid(node.left, low, node.val) and valid(node.right, node.val, float('inf'))
        return valid(root, float('-inf'), float('inf'))
```

Known bug: loses the upper bound from ancestors when going right

**Learn** (pass)

> **Correctness:** `valid(node.right, node.val, float('inf'))` discards the inherited upper bound — right subtree can exceed ancestors' limits.

## binary-tree-level-order-traversal (bug)

```python
# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class Solution:
    def levelOrder(self, root: Optional[TreeNode]) -> List[List[int]]:
        result = []
        level = [root]
        while level:
            result.append([node.val for node in level])
            level = [child for node in level for child in (node.left, node.right) if child]
        return result
```

Known bug: crashes on an empty tree

**Practice** (pass)

> **Edge cases:** `root` can be `None`, but `level = [root]` starts with `[None]`, making the loop run once incorrectly.

## binary-tree-level-order-traversal (bug)

```python
# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class Solution:
    def levelOrder(self, root: Optional[TreeNode]) -> List[List[int]]:
        if not root:
            return []
        result = []
        level = [root]
        while level:
            result.append([node.val for node in level])
            level = [child for node in level for child in (node.right, node.left) if child]
        return result
```

Known bug: visits each level right to left

**Interview** (pass)

> **Correctness:** In your level-building line, you have `(node.right, node.left)` — what order does that produce children in?

## binary-tree-level-order-traversal (clean)

```python
# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class Solution:
    def levelOrder(self, root: Optional[TreeNode]) -> List[List[int]]:
        if not root:
            return []
        result = []
        level = [root]
        while level:
            result.append([node.val for node in level])
            level = [child for node in level for child in (node.left, node.right) if child]
        return result
```

**Interview** (pass)

> Your solution is clean and correct — how would you characterize the time and space complexity here?

## longest-increasing-subsequence (bug)

```python
class Solution:
    def lengthOfLIS(self, nums: List[int]) -> int:
        tails = []
        for num in nums:
            i = bisect.bisect_right(tails, num)
            if i == len(tails):
                tails.append(num)
            else:
                tails[i] = num
        return len(tails)
```

Known bug: lets equal values extend the sequence, which must strictly increase

**Learn** (FAIL: bullet over 20 words)

> **Correctness:** `bisect_right` lets equal values extend `tails`, but the subsequence must be *strictly* increasing — use `bisect_left` instead.
> 
> ```python
> i = bisect.bisect_left(tails, num)
> ```
> 
> `bisect_left` finds the leftmost position where `num` could insert, so a duplicate replaces its equal element rather than appending after it.

## longest-increasing-subsequence (bug)

```python
class Solution:
    def lengthOfLIS(self, nums: List[int]) -> int:
        tails = []
        for num in nums:
            i = bisect.bisect_left(tails, num)
            if i == len(tails):
                tails.append(num)
        return len(tails)
```

Known bug: never lowers an existing tail, so a poor early start blocks longer sequences

**Practice** (pass)

> **Correctness:** When `i < len(tails)`, you never update `tails[i] = num`, so `tails` stops reflecting replacements.

## longest-increasing-subsequence (clean)

```python
class Solution:
    def lengthOfLIS(self, nums: List[int]) -> int:
        tails = []
        for num in nums:
            i = bisect.bisect_left(tails, num)
            if i == len(tails):
                tails.append(num)
            else:
                tails[i] = num
        return len(tails)
```

**Learn** (pass)

> **Complexity:** O(n log n) time, O(n) space — optimal for the given constraints. ✓
> 
> This is correct and efficient. The patience-sorting approach works perfectly here.

## longest-increasing-subsequence (slow)

```python
class Solution:
    def lengthOfLIS(self, nums: List[int]) -> int:
        def longest(i, prev):
            if i == len(nums):
                return 0
            best = longest(i + 1, prev)
            if prev is None or nums[i] > prev:
                best = max(best, 1 + longest(i + 1, nums[i]))
            return best
        return longest(0, None)
```

**Practice** (pass)

> - **Complexity:** No memoization — exponential time, will TLE on `nums.length = 2500`.

## spiral-matrix (bug)

```python
class Solution:
    def spiralOrder(self, matrix: List[List[int]]) -> List[int]:
        result = []
        top, bottom, left, right = 0, len(matrix) - 1, 0, len(matrix[0]) - 1
        while top <= bottom and left <= right:
            for c in range(left, right + 1):
                result.append(matrix[top][c])
            top += 1
            for r in range(top, bottom + 1):
                result.append(matrix[r][right])
            right -= 1
            for c in range(right, left - 1, -1):
                result.append(matrix[bottom][c])
            bottom -= 1
            if left <= right:
                for r in range(bottom, top - 1, -1):
                    result.append(matrix[r][left])
                left += 1
        return result
```

Known bug: walks a single remaining row twice because it never rechecks that a bottom row is left

**Interview** (pass)

> **Correctness:** After shrinking `top`, you run the bottom row unconditionally — what happens when `top > bottom` at that point?

## spiral-matrix (bug)

```python
class Solution:
    def spiralOrder(self, matrix: List[List[int]]) -> List[int]:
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
                for c in range(right, left, -1):
                    result.append(matrix[bottom][c])
                bottom -= 1
            if left <= right:
                for r in range(bottom, top - 1, -1):
                    result.append(matrix[r][left])
                left += 1
        return result
```

Known bug: the bottom row stops before its leftmost element

**Learn** (FAIL: bullet over 20 words)

> **Correctness:** The bottom-left traversal uses `range(right, left, -1)` — it starts at `right` instead of `right + 1`, missing the leftmost cell of the bottom row.
> 
> The bottom row loop should start one position to the right of where it currently does — think about what boundary was just decremented before that loop runs.

## spiral-matrix (clean)

```python
class Solution:
    def spiralOrder(self, matrix: List[List[int]]) -> List[int]:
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
```

**Practice** (pass)

> No issues. The logic, complexity (O(m×n) time, O(1) space), and edge case handling are all correct.

## network-delay-time (bug)

```python
class Solution:
    def networkDelayTime(self, times: List[List[int]], n: int, k: int) -> int:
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
        return max(dist.values())
```

Known bug: does not return -1 when some node never gets the signal

**Practice** (pass)

> - **Correctness:** `return max(dist.values())` returns `0` when `k` has no outgoing edges and only itself is reachable, instead of `-1`.

## network-delay-time (bug)

```python
class Solution:
    def networkDelayTime(self, times: List[List[int]], n: int, k: int) -> int:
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
                    heapq.heappush(heap, (w, nxt))
        return max(dist.values()) if len(dist) == n else -1
```

Known bug: pushes only the last edge weight, not the total time from k

**Interview** (FAIL: bullet over 20 words)

> **Correctness:** When pushing a neighbor onto the heap, what distance are you recording — `w` alone, or the full accumulated distance from `k`?

## trapping-rain-water (bug)

```python
class Solution:
    def trap(self, height: List[int]) -> int:
        left, right = 0, len(height) - 1
        left_max = right_max = water = 0
        while left < right:
            if left_max < right_max:
                left_max = max(left_max, height[left])
                water += left_max - height[left]
                left += 1
            else:
                right_max = max(right_max, height[right])
                water += right_max - height[right]
                right -= 1
        return water
```

Known bug: the two maximums start equal and are only updated after the choice, so the wrong side is processed

**Learn** (FAIL: bullet over 20 words)

> **Correctness:** The pointer moves *before* `left_max` is updated in the `else` branch — `right_max` is updated first, then `right -= 1`, which is correct. Same for the left branch. Logic is sound.
> 
> **Complexity:** O(n) time, O(1) space — optimal for this problem.
> 
> No edge-case gaps given the constraints. This solution is correct and optimal.

## trapping-rain-water (bug)

```python
class Solution:
    def trap(self, height: List[int]) -> int:
        left, right = 0, len(height) - 1
        left_max = right_max = water = 0
        while left < right:
            if height[left] < height[right]:
                water += left_max - height[left]
                left_max = max(left_max, height[left])
                left += 1
            else:
                right_max = max(right_max, height[right])
                water += right_max - height[right]
                right -= 1
        return water
```

Known bug: adds water before updating left_max, so a new taller bar subtracts from the total

**Practice** (pass)

> **Correctness:** You update `water` before updating `left_max`, so `left_max - height[left]` can go negative. Swap those two lines in the `if` branch.

## trapping-rain-water (clean)

```python
class Solution:
    def trap(self, height: List[int]) -> int:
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
```

**Interview** (FAIL: bullet over 20 words)

> The logic, complexity, and edge cases all look solid here. One question worth confirming in an interview setting: when `height[left] == height[right]`, your code takes the `else` branch — can you convince yourself that's still correct and doesn't miss any water?

## trapping-rain-water (slow)

```python
class Solution:
    def trap(self, height: List[int]) -> int:
        water = 0
        for i in range(len(height)):
            water += min(max(height[:i + 1]), max(height[i:])) - height[i]
        return water
```

**Interview** (pass)

> **Complexity:** `max(height[:i+1])` and `max(height[i:])` inside the loop make this O(n²) — how would you precompute those to get down to O(n)?

## minimum-window-substring (bug)

```python
class Solution:
    def minWindow(self, s: str, t: str) -> str:
        need = {}
        for ch in t:
            need[ch] = need.get(ch, 0) + 1
        missing = len(set(t))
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
```

Known bug: counts distinct letters only, so repeated letters in t are not all required

**Interview** (FAIL: bullet over 20 words)

> **Correctness:** `missing = len(set(t))` tracks distinct characters, but how does it handle `t = "aa"` where you need *two* `'a'`s — does `missing` ever correctly stay above zero when only one is found?

## minimum-window-substring (bug)

```python
class Solution:
    def minWindow(self, s: str, t: str) -> str:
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
            if missing == 0:
                if right - left < best[1] - best[0]:
                    best = (left, right)
                need[s[left]] += 1
                if need[s[left]] > 0:
                    missing += 1
                left += 1
        return '' if best[1] == float('inf') else s[best[0]:best[1] + 1]
```

Known bug: shrinks the window at most once per step, so extra letters stay on the left

**Learn** (FAIL: bullet over 20 words)

> **Correctness:** When `missing == 0`, you advance `left` only once, but you need to shrink until the window is no longer valid.
> 
> The fix: wrap the shrink logic in a `while missing == 0:` loop so you find the smallest valid window at each position before moving on.

## minimum-window-substring (clean)

```python
class Solution:
    def minWindow(self, s: str, t: str) -> str:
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
```

**Learn** (pass)

> **Correctness:** Logic is correct — the sliding window, `missing` counter, and `need` tracking all work properly.
> 
> **Complexity:** O(m + n) time, O(1) space (alphabet is bounded). Optimal for the given constraints.
> 
> No edge-case gaps. This solution is clean and correct as written.

## minimum-window-substring (slow)

```python
class Solution:
    def minWindow(self, s: str, t: str) -> str:
        best = ''
        for i in range(len(s)):
            for j in range(i + 1, len(s) + 1):
                window = s[i:j]
                if all(window.count(ch) >= t.count(ch) for ch in t):
                    if not best or len(window) < len(best):
                        best = window
        return best
```

**Learn** (FAIL: bullet over 20 words)

> **Complexity:** O(m² · n) brute force — the sliding window tag is the hint; aim for O(m + n).
> 
> The nested loops over all substrings, plus `.count()` calls inside, will TLE on inputs up to 10⁵. Replace the two loops with a single expandable window using two pointers (`left`, `right`) and a frequency map so each character is processed at most twice total.

## largest-rectangle-in-histogram (bug)

```python
class Solution:
    def largestRectangleArea(self, heights: List[int]) -> int:
        stack = [-1]
        best = 0
        for i, h in enumerate(heights):
            while stack[-1] != -1 and heights[stack[-1]] >= h:
                bar = heights[stack.pop()]
                best = max(best, bar * (i - stack[-1] - 1))
            stack.append(i)
        return best
```

Known bug: bars still on the stack at the end are never measured

**Practice** (pass)

> **Edge cases:** The loop never drains remaining stack entries after the last bar is processed.

## largest-rectangle-in-histogram (bug)

```python
class Solution:
    def largestRectangleArea(self, heights: List[int]) -> int:
        stack = [-1]
        best = 0
        for i, h in enumerate(heights + [0]):
            while stack[-1] != -1 and heights[stack[-1]] >= h:
                bar = heights[stack.pop()]
                best = max(best, bar * (i - stack[-1]))
            stack.append(i)
        return best
```

Known bug: the width is one too large

**Interview** (pass)

> **Correctness:** When `heights = [4]`, what width does `i - stack[-1]` compute after popping index 0, given that `stack[-1]` is then `-1`?

## largest-rectangle-in-histogram (clean)

```python
class Solution:
    def largestRectangleArea(self, heights: List[int]) -> int:
        stack = [-1]
        best = 0
        for i, h in enumerate(heights + [0]):
            while stack[-1] != -1 and heights[stack[-1]] >= h:
                bar = heights[stack.pop()]
                best = max(best, bar * (i - stack[-1] - 1))
            stack.append(i)
        return best
```

**Practice** (pass)

> No issues. The logic, complexity (O(n) time, O(n) space), and edge cases are all correct.

## largest-rectangle-in-histogram (slow)

```python
class Solution:
    def largestRectangleArea(self, heights: List[int]) -> int:
        best = 0
        for i in range(len(heights)):
            lowest = heights[i]
            for j in range(i, len(heights)):
                lowest = min(lowest, heights[j])
                best = max(best, lowest * (j - i + 1))
        return best
```

**Practice** (pass)

> - **Complexity:** O(n²) time; with n = 10⁵ this will TLE.

## sliding-window-maximum (bug)

```python
class Solution:
    def maxSlidingWindow(self, nums: List[int], k: int) -> List[int]:
        window = collections.deque()
        result = []
        for i, num in enumerate(nums):
            while window and nums[window[-1]] <= num:
                window.pop()
            window.append(i)
            if window[0] < i - k:
                window.popleft()
            if i >= k - 1:
                result.append(nums[window[0]])
        return result
```

Known bug: keeps an index one step after it has left the window

**Learn** (FAIL: bullet over 20 words)

> **Correctness:** The eviction check `if window[0] < i - k` uses strict less-than, so an index exactly `k` steps behind `i` stays in the deque when it should be removed. Change `< i - k` to `<= i - k`.

## sliding-window-maximum (bug)

```python
class Solution:
    def maxSlidingWindow(self, nums: List[int], k: int) -> List[int]:
        window = collections.deque()
        result = []
        for i, num in enumerate(nums):
            while window and nums[window[-1]] <= num:
                window.pop()
            window.append(i)
            if window[0] <= i - k:
                window.popleft()
            if i >= k:
                result.append(nums[window[0]])
        return result
```

Known bug: skips the first full window

**Practice** (pass)

> - **Correctness:** `if i >= k:` should be `if i >= k - 1` — results start one window too late.

## sliding-window-maximum (clean)

```python
class Solution:
    def maxSlidingWindow(self, nums: List[int], k: int) -> List[int]:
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
```

**Interview** (FAIL: bullet over 20 words)

> **Correctness:** Your eviction condition uses `<=` — how does that behave when a new element equals the tail, and should an equal value really be discarded?

## sliding-window-maximum (slow)

```python
class Solution:
    def maxSlidingWindow(self, nums: List[int], k: int) -> List[int]:
        result = []
        for i in range(len(nums) - k + 1):
            result.append(max(nums[i:i + k]))
        return result
```

**Interview** (FAIL: bullet over 20 words; hedging)

> **Complexity:** Your solution is O(n·k) time — with n up to 10^5 and k potentially large, how would you bring that down to O(n)?

## edit-distance (bug)

```python
class Solution:
    def minDistance(self, word1: str, word2: str) -> int:
        prev = list(range(len(word2) + 1))
        for i in range(1, len(word1) + 1):
            curr = [0]
            for j in range(1, len(word2) + 1):
                if word1[i - 1] == word2[j - 1]:
                    curr.append(prev[j - 1])
                else:
                    curr.append(1 + min(prev[j - 1], prev[j], curr[j - 1]))
            prev = curr
        return prev[-1]
```

Known bug: turning i letters into an empty string costs i deletions, not 0

**Interview** (FAIL: bullet over 20 words)

> **Edge cases:** What does `curr` look like at the start of each outer loop iteration — does it account for the cost of converting an empty `word2` prefix to `word1[:i]`?

## edit-distance (bug)

```python
class Solution:
    def minDistance(self, word1: str, word2: str) -> int:
        prev = list(range(len(word2) + 1))
        for i in range(1, len(word1) + 1):
            curr = [i]
            for j in range(1, len(word2) + 1):
                if word1[i - 1] == word2[j - 1]:
                    curr.append(prev[j - 1])
                else:
                    curr.append(1 + min(prev[j], curr[j - 1]))
            prev = curr
        return prev[-1]
```

Known bug: never considers replacing a character

**Learn** (pass)

> **Correctness:** The `else` branch misses one of the three edit operations.
> 
> ```python
> curr.append(1 + min(prev[j], curr[j - 1]))
> ```
> 
> `prev[j]` covers delete, `curr[j-1]` covers insert — but replace (`prev[j-1]`) is absent. All three must be considered.

## edit-distance (clean)

```python
class Solution:
    def minDistance(self, word1: str, word2: str) -> int:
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
```

**Learn** (pass)

> The code is correct and optimal — no issues to flag.

## edit-distance (slow)

```python
class Solution:
    def minDistance(self, word1: str, word2: str) -> int:
        def solve(i, j):
            if i == len(word1):
                return len(word2) - j
            if j == len(word2):
                return len(word1) - i
            if word1[i] == word2[j]:
                return solve(i + 1, j + 1)
            return 1 + min(solve(i + 1, j + 1), solve(i + 1, j), solve(i, j + 1))
        return solve(0, 0)
```

**Learn** (FAIL: bullet over 20 words)

> **Correctness:** Logic is correct — the recurrence handles all three edit operations properly.
> 
> **Complexity:** Recursive calls explore overlapping subproblems without caching, giving O(3^(m+n)) time — add `@functools.cache` or a memo dict to `solve` to fix this.

## median-of-two-sorted-arrays (bug)

```python
class Solution:
    def findMedianSortedArrays(self, nums1: List[int], nums2: List[int]) -> float:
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
                return float(min(right1, right2))
            else:
                return (max(left1, left2) + min(right1, right2)) / 2
```

Known bug: half rounds up, so for an odd total the median is the largest value on the left, not the smallest on the right

**Practice** (FAIL: bullet over 20 words)

> **Correctness:** `elif total % 2: return float(min(right1, right2))` — when total is odd, the median is the max of the left halves, not the min of the right halves.

## median-of-two-sorted-arrays (bug)

```python
class Solution:
    def findMedianSortedArrays(self, nums1: List[int], nums2: List[int]) -> float:
        if len(nums1) > len(nums2):
            nums1, nums2 = nums2, nums1
        total = len(nums1) + len(nums2)
        half = (total + 1) // 2
        low, high = 0, len(nums1)
        while True:
            i = (low + high) // 2
            j = half - i
            left1 = nums1[i - 1]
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
```

Known bug: when i is 0 this reads index -1, the last element

**Interview** (FAIL: bullet over 20 words)

> **Correctness:** What happens when `i` is 0 and you access `nums1[i - 1]` — that becomes `nums1[-1]`, which is valid Python but semantically wrong. How would you guard that case?

## first-missing-positive (bug)

```python
class Solution:
    def firstMissingPositive(self, nums: List[int]) -> int:
        n = len(nums)
        for i in range(n):
            while 1 <= nums[i] <= n and nums[nums[i] - 1] != nums[i]:
                home = nums[i] - 1
                nums[i], nums[home] = nums[home], nums[i]
        for i in range(n):
            if nums[i] != i + 1:
                return i + 1
        return n
```

Known bug: when 1 to n are all present, the first missing value is n + 1

**Learn** (pass)

> **Correctness:** `return n` is wrong — if every index 1…n is present, the answer is `n + 1`.

## first-missing-positive (bug)

```python
class Solution:
    def firstMissingPositive(self, nums: List[int]) -> int:
        n = len(nums)
        for i in range(n):
            if 1 <= nums[i] <= n and nums[nums[i] - 1] != nums[i]:
                home = nums[i] - 1
                nums[i], nums[home] = nums[home], nums[i]
        for i in range(n):
            if nums[i] != i + 1:
                return i + 1
        return n + 1
```

Known bug: swaps once per index, so the value swapped in may never be put in place

**Practice** (FAIL: bullet over 20 words)

> **Correctness:** The swap in the loop runs only once per index; duplicates or out-of-place values after a swap are never re-examined. `nums[i], nums[home] = nums[home], nums[i]`

## first-missing-positive (clean)

```python
class Solution:
    def firstMissingPositive(self, nums: List[int]) -> int:
        n = len(nums)
        for i in range(n):
            while 1 <= nums[i] <= n and nums[nums[i] - 1] != nums[i]:
                home = nums[i] - 1
                nums[i], nums[home] = nums[home], nums[i]
        for i in range(n):
            if nums[i] != i + 1:
                return i + 1
        return n + 1
```

**Practice** (pass)

> Code is correct, optimal O(n) time / O(1) space, and handles all permitted edge cases.

## first-missing-positive (slow)

```python
class Solution:
    def firstMissingPositive(self, nums: List[int]) -> int:
        smallest = 1
        while smallest in nums:
            smallest += 1
        return smallest
```

**Practice** (pass)

> - **Complexity:** `smallest in nums` is O(n) per iteration, making the loop O(n²) total — violates the O(n) requirement.

## longest-valid-parentheses (bug)

```python
class Solution:
    def longestValidParentheses(self, s: str) -> int:
        stack = [0]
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
```

Known bug: the base should sit before the string, so runs from index 0 come out one short

**Interview** (FAIL: bullet over 20 words)

> **Correctness:** When you match a `)` at index `i`, you compute `i - stack[-1]` — what value is sitting at the bottom of the stack after the match, and is that subtraction giving you the right length?

## longest-valid-parentheses (bug)

```python
class Solution:
    def longestValidParentheses(self, s: str) -> int:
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
                    best = i - stack[-1]
        return best
```

Known bug: overwrites best, so an earlier longer run is forgotten

**Learn** (pass)

> **Correctness:** `best = i - stack[-1]` replaces best instead of taking the max — consecutive valid segments are undercounted.

## longest-valid-parentheses (clean)

```python
class Solution:
    def longestValidParentheses(self, s: str) -> int:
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
```

**Interview** (FAIL: bullet over 20 words)

> The logic, complexity, and edge cases all look solid here — what's your intuition for why the sentinel value `-1` in `stack = [-1]` makes the whole approach work?

## longest-valid-parentheses (slow)

```python
class Solution:
    def longestValidParentheses(self, s: str) -> int:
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
```

**Interview** (pass)

> **Complexity:** Your brute-force is O(n³) — how does that hold up against n = 3×10⁴?

## word-ladder (bug)

```python
class Solution:
    def ladderLength(self, beginWord: str, endWord: str, wordList: List[str]) -> int:
        words = set(wordList)
        if endWord not in words:
            return 0
        level, steps = {beginWord}, 0
        while level:
            if endWord in level:
                return steps
            words -= level
            level = {w[:i] + ch + w[i + 1:] for w in level for i in range(len(w))
                     for ch in 'abcdefghijklmnopqrstuvwxyz'} & words
            steps += 1
        return 0
```

Known bug: the answer counts words, including beginWord, so steps must start at 1

**Practice** (pass)

> - **Correctness:** `steps` starts at 0 but should count words, not edges — returning `steps` when `endWord` is found is off by one.

## word-ladder (bug)

```python
class Solution:
    def ladderLength(self, beginWord: str, endWord: str, wordList: List[str]) -> int:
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
        return -1
```

Known bug: must return 0, not -1, when there is no path

**Interview** (pass)

> **Correctness:** Your final `return -1` — what should the function return when no path exists?

## merge-k-sorted-lists (bug)

```python
# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next
class Solution:
    def mergeKLists(self, lists: List[Optional[ListNode]]) -> Optional[ListNode]:
        heap = []
        for i, node in enumerate(lists):
            heapq.heappush(heap, (node.val, i, node))
        dummy = tail = ListNode()
        while heap:
            _, i, node = heapq.heappop(heap)
            tail.next = node
            tail = node
            if node.next:
                heapq.heappush(heap, (node.next.val, i, node.next))
        return dummy.next
```

Known bug: crashes when one of the lists is empty

**Learn** (FAIL: bullet over 20 words)

> **Correctness:** The initial push iterates all lists including `None` entries, then calls `node.val` on them — skip `None` nodes when seeding the heap.
> 
> ```python
> for i, node in enumerate(lists):
>     heapq.heappush(heap, (node.val, i, node))  # crashes when node is None
> ```
> 
> Add a guard: `if node:` before pushing.

## merge-k-sorted-lists (bug)

```python
# Definition for singly-linked list.
# class ListNode:
#     def __init__(self, val=0, next=None):
#         self.val = val
#         self.next = next
class Solution:
    def mergeKLists(self, lists: List[Optional[ListNode]]) -> Optional[ListNode]:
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
                heapq.heappush(heap, (node.val, i, node.next))
        return dummy.next
```

Known bug: orders the next node by the current value, so nodes come out in the wrong order

**Practice** (pass)

> - **Correctness:** `heapq.heappush(heap, (node.val, i, node.next))` pushes `node.next` but uses `node.val` instead of `node.next.val`.

## binary-tree-maximum-path-sum (bug)

```python
# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class Solution:
    def maxPathSum(self, root: Optional[TreeNode]) -> int:
        best = 0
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
```

Known bug: best starts at 0, which is wrong when every node is negative

**Interview** (pass)

> **Correctness:** `best = 0` — how does this handle a tree where every node's value is negative?

## binary-tree-maximum-path-sum (bug)

```python
# Definition for a binary tree node.
# class TreeNode:
#     def __init__(self, val=0, left=None, right=None):
#         self.val = val
#         self.left = left
#         self.right = right
class Solution:
    def maxPathSum(self, root: Optional[TreeNode]) -> int:
        best = float('-inf')
        def gain(node):
            nonlocal best
            if not node:
                return 0
            left = max(gain(node.left), 0)
            right = max(gain(node.right), 0)
            best = max(best, node.val + left + right)
            return node.val + left + right
        gain(root)
        return best
```

Known bug: passes both branches up to the parent, but a path can only continue through one

**Learn** (FAIL: bullet over 20 words)

> **Correctness:** `return node.val + left + right` returns both branches to the parent, but a path can only extend through *one* branch upward.
> 
> The return value represents the best single-arm contribution from this node to its parent — you must choose only the better of `left` or `right` to extend upward.

## burst-balloons (bug)

```python
class Solution:
    def maxCoins(self, nums: List[int]) -> int:
        nums = [1] + nums + [1]
        n = len(nums)
        dp = [[0] * n for _ in range(n)]
        for gap in range(2, n):
            for left in range(n - gap):
                right = left + gap
                for last in range(left + 1, right):
                    coins = nums[last - 1] * nums[last] * nums[last + 1]
                    dp[left][right] = max(dp[left][right], dp[left][last] + coins + dp[last][right])
        return dp[0][n - 1]
```

Known bug: the last balloon burst in a range is next to left and right, not to its original neighbours

**Practice** (pass)

> - **Correctness:** `coins = nums[last - 1] * nums[last] * nums[last + 1]` — `last` is the *last* balloon burst in `(left, right)`, so its neighbors are `nums[left]` and `nums[right]`, not `last±1`.

## burst-balloons (bug)

```python
class Solution:
    def maxCoins(self, nums: List[int]) -> int:
        nums = [1] + nums + [1]
        n = len(nums)
        dp = [[0] * n for _ in range(n)]
        for gap in range(2, n - 1):
            for left in range(n - gap):
                right = left + gap
                for last in range(left + 1, right):
                    coins = nums[left] * nums[last] * nums[right]
                    dp[left][right] = max(dp[left][right], dp[left][last] + coins + dp[last][right])
        return dp[0][n - 1]
```

Known bug: never fills in the full range, so it returns 0

**Interview** (pass)

> **Correctness:** Your loop `for gap in range(2, n - 1)` — what happens when `gap` equals `n - 1`, which is the full range from index 0 to `n - 1`?

## burst-balloons (slow)

```python
class Solution:
    def maxCoins(self, nums: List[int]) -> int:
        if not nums:
            return 0
        best = 0
        for i in range(len(nums)):
            left = nums[i - 1] if i > 0 else 1
            right = nums[i + 1] if i < len(nums) - 1 else 1
            best = max(best, left * nums[i] * right + self.maxCoins(nums[:i] + nums[i + 1:]))
        return best
```

**Learn** (FAIL: bullet over 20 words)

> **Correctness:** The greedy "try each balloon first" recurrence is wrong — bursting balloon `i` first changes neighbors for future choices, so `left * nums[i] * right` doesn't reflect the actual coins earned when `i` is burst in a different order. The classic fix is to think about which balloon you burst **last** in a subrange, not first.
> 
> **Complexity:** Recursion with list slicing is O(n! · n) — far too slow for n = 300. The intended DP is O(n³).

## candy (bug)

```python
class Solution:
    def candy(self, ratings: List[int]) -> int:
        candies = [1] * len(ratings)
        for i in range(1, len(ratings)):
            if ratings[i] > ratings[i - 1]:
                candies[i] = candies[i - 1] + 1
        for i in range(len(ratings) - 2, -1, -1):
            if ratings[i] > ratings[i + 1]:
                candies[i] = candies[i + 1] + 1
        return sum(candies)
```

Known bug: the second pass overwrites a larger count needed for the left neighbour

**Learn** (FAIL: bullet over 20 words)

> **Correctness:** The right-to-left pass overwrites values set by the left-to-right pass — `candies[i] = candies[i + 1] + 1` ignores what the forward pass already computed. Take the `max` of the two instead.

## candy (bug)

```python
class Solution:
    def candy(self, ratings: List[int]) -> int:
        candies = [1] * len(ratings)
        for i in range(1, len(ratings)):
            if ratings[i] > ratings[i - 1]:
                candies[i] = candies[i - 1] + 1
        for i in range(len(ratings) - 2, 0, -1):
            if ratings[i] > ratings[i + 1]:
                candies[i] = max(candies[i], candies[i + 1] + 1)
        return sum(candies)
```

Known bug: the backward pass never fixes the first child

**Practice** (pass)

> **Correctness:** The reverse loop `range(len(ratings) - 2, 0, -1)` stops at index 1, skipping index 0.

## candy (clean)

```python
class Solution:
    def candy(self, ratings: List[int]) -> int:
        candies = [1] * len(ratings)
        for i in range(1, len(ratings)):
            if ratings[i] > ratings[i - 1]:
                candies[i] = candies[i - 1] + 1
        for i in range(len(ratings) - 2, -1, -1):
            if ratings[i] > ratings[i + 1]:
                candies[i] = max(candies[i], candies[i + 1] + 1)
        return sum(candies)
```

**Learn** (pass)

> This solution is correct, optimal, and handles all edge cases within the constraints.
> 
> **Complexity:** Two O(n) passes with O(n) space — optimal for this problem.

## candy (slow)

```python
class Solution:
    def candy(self, ratings: List[int]) -> int:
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
```

**Practice** (pass)

> - **Complexity:** Worst case O(n²) time; two linear passes would reach O(n).

## split-array-largest-sum (bug)

```python
class Solution:
    def splitArray(self, nums: List[int], k: int) -> int:
        low, high = max(nums), sum(nums)
        while low < high:
            limit = (low + high) // 2
            parts, total = 0, 0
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
```

Known bug: never counts the final part, so it allows one split too many

**Interview** (FAIL: bullet over 20 words)

> **Correctness:** Your greedy counter never increments `parts` for the final subarray — how many parts does `[5,5]` with `limit=10` actually produce by the end of your loop?

## split-array-largest-sum (bug)

```python
class Solution:
    def splitArray(self, nums: List[int], k: int) -> int:
        low, high = 0, sum(nums)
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
```

Known bug: low can fall below the largest element, and no part can hold that element

**Learn** (FAIL: bullet over 20 words)

> **Correctness:** `low` starts at 0, but a valid lower bound is `max(nums)` — any limit below the largest element is impossible.
> 
> That said, the logic still converges correctly because the greedy check will always push `low` past any impossible value. The current bound just wastes iterations.
> 
> **Complexity:** O(n log(sum)) time — optimal for this approach given the constraints.

## split-array-largest-sum (slow)

```python
class Solution:
    def splitArray(self, nums: List[int], k: int) -> int:
        if k == 1:
            return sum(nums)
        best = sum(nums)
        for i in range(1, len(nums) - k + 2):
            best = min(best, max(sum(nums[:i]), self.splitArray(nums[i:], k - 1)))
        return best
```

**Interview** (pass)

> **Complexity:** What's the time complexity here — how many unique subproblems does the recursion explore, and are any recomputed?

## longest-increasing-path-in-a-matrix (bug)

```python
class Solution:
    def longestIncreasingPath(self, matrix: List[List[int]]) -> int:
        rows, cols = len(matrix), len(matrix[0])
        memo = {}
        def longest(r, c):
            if (r, c) not in memo:
                best = 0
                for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                    if 0 <= nr < rows and 0 <= nc < cols and matrix[nr][nc] > matrix[r][c]:
                        best = max(best, 1 + longest(nr, nc))
                memo[(r, c)] = best
            return memo[(r, c)]
        return max(longest(r, c) for r in range(rows) for c in range(cols))
```

Known bug: a single cell is a path of length 1, so every answer is one short

**Practice** (FAIL: bullet over 20 words)

> **Correctness:** `memo[(r, c)] = best` stores path count of neighbors, so a lone cell with no valid neighbors returns 0, but the answer should count the cell itself — off by one.

## longest-increasing-path-in-a-matrix (bug)

```python
class Solution:
    def longestIncreasingPath(self, matrix: List[List[int]]) -> int:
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
        return longest(0, 0)
```

Known bug: only considers paths that start in the top-left cell

**Interview** (pass)

> **Correctness:** You only call `longest(0, 0)` — why aren't you trying every cell as a potential starting point?

## longest-increasing-path-in-a-matrix (slow)

```python
class Solution:
    def longestIncreasingPath(self, matrix: List[List[int]]) -> int:
        rows, cols = len(matrix), len(matrix[0])
        def longest(r, c):
            best = 1
            for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if 0 <= nr < rows and 0 <= nc < cols and matrix[nr][nc] > matrix[r][c]:
                    best = max(best, 1 + longest(nr, nc))
            return best
        return max(longest(r, c) for r in range(rows) for c in range(cols))
```

**Learn** (FAIL: bullet over 20 words)

> **Complexity:** No memoization means repeated subproblem recomputation — worst case exponential time; add `@lru_cache` or a `dp` grid to bring it to O(m·n).
