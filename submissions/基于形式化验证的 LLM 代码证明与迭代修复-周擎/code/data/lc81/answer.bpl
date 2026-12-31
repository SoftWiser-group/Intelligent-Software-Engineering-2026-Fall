// Verify target membership in a rotated array.

function RotatedNondecreasing(a: [int]int, n: int) returns (bool) {
  1 <= n && (exists k: int :: 0 <= k && k < n &&
    (forall i: int, j: int :: 0 <= i && i < j && j < n ==>
      a[(k + i) mod n] <= a[(k + j) mod n]))
}
function HasTarget(a: [int]int, lo: int, hi: int, target: int)
  returns (bool) {
  (exists p: int :: lo <= p && p <= hi && a[p] == target)
}

function SearchWindow(a: [int]int, n: int, target: int,
                      lo: int, hi: int) returns (bool);

axiom (forall a: [int]int, n: int, target: int ::
  RotatedNondecreasing(a, n) && 1 <= n ==>
  SearchWindow(a, n, target, 0, n - 1));

axiom (forall a: [int]int, n: int, target: int, lo: int, hi: int ::
  SearchWindow(a, n, target, lo, hi) ==>
  0 <= lo && lo <= n && -1 <= hi && hi < n && lo <= hi + 1);

axiom (forall a: [int]int, n: int, target: int, lo: int, hi: int ::
  SearchWindow(a, n, target, lo, hi) ==>
  (HasTarget(a, 0, n - 1, target) <==>
   HasTarget(a, lo, hi, target)));

axiom (forall a: [int]int, n: int, target: int,
              lo: int, hi: int, mid: int ::
  SearchWindow(a, n, target, lo, hi) && lo <= hi &&
  mid == (lo + hi) div 2 && a[mid] != target &&
  a[lo] == a[mid] && a[mid] == a[hi] ==>
  SearchWindow(a, n, target, lo + 1, hi - 1));

axiom (forall a: [int]int, n: int, target: int,
              lo: int, hi: int, mid: int ::
  SearchWindow(a, n, target, lo, hi) && lo <= hi &&
  mid == (lo + hi) div 2 && a[mid] != target &&
  !(a[lo] == a[mid] && a[mid] == a[hi]) &&
  a[lo] <= a[mid] && a[lo] <= target && target < a[mid] ==>
  SearchWindow(a, n, target, lo, mid - 1));

axiom (forall a: [int]int, n: int, target: int,
              lo: int, hi: int, mid: int ::
  SearchWindow(a, n, target, lo, hi) && lo <= hi &&
  mid == (lo + hi) div 2 && a[mid] != target &&
  !(a[lo] == a[mid] && a[mid] == a[hi]) &&
  a[lo] <= a[mid] && !(a[lo] <= target && target < a[mid]) ==>
  SearchWindow(a, n, target, mid + 1, hi));

axiom (forall a: [int]int, n: int, target: int,
              lo: int, hi: int, mid: int ::
  SearchWindow(a, n, target, lo, hi) && lo <= hi &&
  mid == (lo + hi) div 2 && a[mid] != target &&
  !(a[lo] == a[mid] && a[mid] == a[hi]) &&
  a[lo] > a[mid] && a[mid] < target && target <= a[n - 1] ==>
  SearchWindow(a, n, target, mid + 1, hi));

axiom (forall a: [int]int, n: int, target: int,
              lo: int, hi: int, mid: int ::
  SearchWindow(a, n, target, lo, hi) && lo <= hi &&
  mid == (lo + hi) div 2 && a[mid] != target &&
  !(a[lo] == a[mid] && a[mid] == a[hi]) &&
  a[lo] > a[mid] && !(a[mid] < target && target <= a[n - 1]) ==>
  SearchWindow(a, n, target, lo, mid - 1));

procedure search(nums: [int]int, numsSize: int, target: int)
  returns (result: int)
  requires 1 <= numsSize && numsSize <= 5000;
  requires (forall i: int :: 0 <= i && i < numsSize ==>
    -10000 <= nums[i] && nums[i] <= 10000);
  requires RotatedNondecreasing(nums, numsSize);
  requires -10000 <= target && target <= 10000;
  ensures result == (if HasTarget(nums, 0, numsSize - 1, target)
                     then 1 else 0);
{
  var l: int;
  var r: int;
  var mid: int;

  if (numsSize == 0) {
    result := 0;
    return;
  }
  if (numsSize == 1) {
    if (nums[0] == target) {
      result := 1;
    } else {
      result := 0;
    }
    return;
  }

  l := 0;
  r := numsSize - 1;
  assert SearchWindow(nums, numsSize, target, l, r);
  while (l <= r)
    invariant SearchWindow(nums, numsSize, target, l, r);
    invariant 0 <= l && l <= numsSize;
    invariant -1 <= r && r < numsSize;
    invariant l <= r + 1;
  {
    mid := (l + r) div 2;
    assert l <= mid && mid <= r;
    if (nums[mid] == target) {
      result := 1;
      return;
    }
    if (nums[l] == nums[mid] && nums[mid] == nums[r]) {
      l := l + 1;
      r := r - 1;
    } else if (nums[l] <= nums[mid]) {
      if (nums[l] <= target && target < nums[mid]) {
        r := mid - 1;
      } else {
        l := mid + 1;
      }
    } else {
      if (nums[mid] < target && target <= nums[numsSize - 1]) {
        l := mid + 1;
      } else {
        r := mid - 1;
      }
    }
  }
  result := 0;
}
