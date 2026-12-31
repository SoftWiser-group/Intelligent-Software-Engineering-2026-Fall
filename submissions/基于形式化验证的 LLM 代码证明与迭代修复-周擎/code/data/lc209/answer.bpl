// Verify the minimum subarray length for a target sum threshold.

function RangeSum(a: [int]int, lo: int, hi: int) returns (int);

axiom (forall a: [int]int, lo: int :: RangeSum(a, lo, lo) == 0);

axiom (forall a: [int]int, lo: int, hi: int :: lo <= hi ==>
  RangeSum(a, lo, hi + 1) == RangeSum(a, lo, hi) + a[hi]);
function QualifyingRange(a: [int]int, n: int, target: int,
                         lo: int, hi: int) returns (bool) {
  0 <= lo && lo < hi && hi <= n && RangeSum(a, lo, hi) >= target
}
function FirstQualifyingEnd(a: [int]int, n: int, target: int,
                            lo: int, hi: int) returns (bool) {
  QualifyingRange(a, n, target, lo, hi) &&
  (forall e: int :: lo < e && e < hi ==>
    !QualifyingRange(a, n, target, lo, e))
}
function NoQualifyingStart(a: [int]int, n: int, target: int, lo: int)
  returns (bool) {
  (forall hi: int :: lo < hi && hi <= n ==>
    !QualifyingRange(a, n, target, lo, hi))
}
function BestForStarts(a: [int]int, n: int, target: int,
                       upto: int, best: int) returns (bool) {
  0 <= upto && upto <= n &&
  ((best == 2147483647 &&
    !(exists lo: int, hi: int ::
      0 <= lo && lo < upto && QualifyingRange(a, n, target, lo, hi))) ||
   (1 <= best && best <= n &&
    (exists lo: int, hi: int ::
      0 <= lo && lo < upto &&
      QualifyingRange(a, n, target, lo, hi) && best == hi - lo) &&
    (forall lo: int, hi: int ::
      0 <= lo && lo < upto && QualifyingRange(a, n, target, lo, hi) ==>
      best <= hi - lo)))
}

axiom (forall a: [int]int, n: int, target: int, i: int, best: int ::
  BestForStarts(a, n, target, i, best) &&
  0 <= i && i < n && NoQualifyingStart(a, n, target, i) ==>
  BestForStarts(a, n, target, i + 1, best));

axiom (forall a: [int]int, n: int, target: int, i: int, hi: int,
              best: int, nextBest: int ::
  BestForStarts(a, n, target, i, best) &&
  0 <= i && i < n && FirstQualifyingEnd(a, n, target, i, hi) &&
  nextBest == (if best <= hi - i then best else hi - i) ==>
  BestForStarts(a, n, target, i + 1, nextBest));

procedure minSubArrayLen(target: int, nums: [int]int, numsSize: int)
  returns (result: int)
  requires 1 <= target && target <= 1000000000;
  requires 1 <= numsSize && numsSize <= 100000;
  requires (forall i: int :: 0 <= i && i < numsSize ==>
    1 <= nums[i] && nums[i] <= 10000);
  ensures (result == 0 &&
    !(exists lo: int, hi: int ::
      QualifyingRange(nums, numsSize, target, lo, hi))) ||
    (1 <= result && result <= numsSize &&
     (exists lo: int, hi: int ::
       QualifyingRange(nums, numsSize, target, lo, hi) &&
       result == hi - lo) &&
     (forall lo: int, hi: int ::
       QualifyingRange(nums, numsSize, target, lo, hi) ==>
       result <= hi - lo));
{
  var ans: int;
  var i: int;
  var j: int;
  var sum: int;
  var found: int;
  var oldAns: int;

  if (numsSize == 0) {
    result := 0;
    return;
  }
  ans := 2147483647;
  i := 0;
  assert BestForStarts(nums, numsSize, target, 0, ans);
  while (i < numsSize)
    invariant 0 <= i && i <= numsSize;
    invariant BestForStarts(nums, numsSize, target, i, ans);
  {
    oldAns := ans;
    sum := 0;
    j := i;
    found := 0;
    while (j < numsSize && found == 0)
      invariant i <= j && j <= numsSize;
      invariant found == 0 || found == 1;
      invariant found == 0 ==>
        ans == oldAns && sum == RangeSum(nums, i, j) &&
        (forall hi: int :: i < hi && hi <= j ==>
          !QualifyingRange(nums, numsSize, target, i, hi));
      invariant found == 1 ==>
        i <= j && j < numsSize &&
        sum == RangeSum(nums, i, j + 1) &&
        FirstQualifyingEnd(nums, numsSize, target, i, j + 1) &&
        ans == (if oldAns <= j - i + 1 then oldAns else j - i + 1);
    {
      sum := sum + nums[j];
      assert sum == RangeSum(nums, i, j + 1);
      if (sum >= target) {
        if (ans <= j - i + 1) {
          ans := ans;
        } else {
          ans := j - i + 1;
        }
        found := 1;
      } else {
        j := j + 1;
      }
    }
    if (found == 0) {
      assert j == numsSize;
      assert NoQualifyingStart(nums, numsSize, target, i);
      assert BestForStarts(nums, numsSize, target, i + 1, ans);
    } else {
      assert FirstQualifyingEnd(nums, numsSize, target, i, j + 1);
      assert BestForStarts(nums, numsSize, target, i + 1, ans);
    }
    i := i + 1;
  }

  if (ans == 2147483647) {
    result := 0;
  } else {
    result := ans;
  }
}
