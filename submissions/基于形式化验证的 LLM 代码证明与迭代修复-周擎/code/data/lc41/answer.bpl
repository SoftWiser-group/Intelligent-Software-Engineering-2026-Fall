// Verify the smallest missing positive integer.

function Abs(x: int) returns (int) { if x < 0 then -x else x }
function SameSmallPositives(left: [int]int, right: [int]int, n: int)
  returns (bool) {
  (forall p: int :: 1 <= p && p <= n ==>
    ((exists k: int :: 0 <= k && k < n && left[k] == p) <==>
     (exists k: int :: 0 <= k && k < n && right[k] == p)))
}
function MarkingSound(values: [int]int, marks: [int]int, n: int) returns (bool) {
  (forall k: int :: 0 <= k && k < n ==>
    ((marks[k] < 0) <==>
      (exists t: int :: 0 <= t && t < n && values[t] == k + 1)))
}
function MissingPrefix(values: [int]int, n: int, missing: int) returns (bool);

axiom (forall values: [int]int, n: int, missing: int ::
  { MissingPrefix(values, n, missing) }
  MissingPrefix(values, n, missing) <==>
    (forall k: int :: 0 <= k && k < n ==> values[k] != missing) &&
    (forall p: int :: 1 <= p && p < missing ==>
      (exists k: int :: 0 <= k && k < n && values[k] == p)));

axiom (forall values: [int]int, n: int, missing: int ::
  { MissingPrefix(values, n, missing) }
  MissingPrefix(values, n, missing) ==>
  (forall k: int :: 0 <= k && k < n ==> values[k] != missing));

axiom (forall values: [int]int, n: int, missing: int ::
  { MissingPrefix(values, n, missing) }
  MissingPrefix(values, n, missing) ==>
  (forall p: int :: 1 <= p && p < missing ==>
    (exists k: int :: 0 <= k && k < n && values[k] == p)));

axiom (forall left: [int]int, right: [int]int, marks: [int]int, n: int ::
  SameSmallPositives(left, right, n) && MarkingSound(left, marks, n) ==>
  MarkingSound(right, marks, n));

axiom (forall values: [int]int, marks: [int]int, n: int, missing: int ::
  1 <= n && MarkingSound(values, marks, n) &&
  1 <= missing && missing <= n && marks[missing - 1] > 0 &&
  (forall k: int :: 0 <= k && k < missing - 1 ==> marks[k] < 0) ==>
  MissingPrefix(values, n, missing));

axiom (forall values: [int]int, marks: [int]int, n: int ::
  1 <= n && MarkingSound(values, marks, n) &&
  (forall k: int :: 0 <= k && k < n ==> marks[k] < 0) ==>
  MissingPrefix(values, n, n + 1));

procedure firstMissingPositive(nums: [int]int, numsSize: int)
  returns (result: int)
  requires 1 <= numsSize && numsSize <= 100000;
  requires (forall k: int :: 0 <= k && k < numsSize ==>
    -2147483648 <= nums[k] && nums[k] <= 2147483647);
  ensures result >= 1;
  ensures (forall k: int :: 0 <= k && k < numsSize ==> nums[k] != result);
  ensures (forall p: int :: 1 <= p && p < result ==>
    (exists k: int :: 0 <= k && k < numsSize && nums[k] == p));
{
  var work: [int]int;
  var sanitized: [int]int;
  var i: int;
  var num: int;

  work := nums;
  i := 0;
  while (i < numsSize)
    invariant 0 <= i && i <= numsSize;
    invariant (forall k: int :: 0 <= k && k < i ==>
      work[k] == (if nums[k] <= 0 then numsSize + 1 else nums[k]));
    invariant (forall k: int :: i <= k && k < numsSize ==> work[k] == nums[k]);
    invariant SameSmallPositives(work, nums, numsSize);
  {
    if (work[i] <= 0) {
      work[i] := numsSize + 1;
    }
    i := i + 1;
  }

  sanitized := work;
  i := 0;
  while (i < numsSize)
    invariant 0 <= i && i <= numsSize;
    invariant SameSmallPositives(sanitized, nums, numsSize);
    invariant (forall k: int :: 0 <= k && k < numsSize ==>
      1 <= sanitized[k] && sanitized[k] <= 2147483647);
    invariant (forall k: int :: 0 <= k && k < numsSize ==>
      Abs(work[k]) == sanitized[k] && work[k] != 0);
    invariant (forall k: int :: 0 <= k && k < numsSize ==>
      ((work[k] < 0) <==>
       (exists t: int :: 0 <= t && t < i && sanitized[t] == k + 1)));
  {
    num := Abs(work[i]);
    if (num <= numsSize) {
      work[num - 1] := -Abs(work[num - 1]);
    }
    i := i + 1;
  }
  assert MarkingSound(sanitized, work, numsSize);
  assert MarkingSound(nums, work, numsSize);

  i := 0;
  while (i < numsSize)
    invariant 0 <= i && i <= numsSize;
    invariant MarkingSound(nums, work, numsSize);
    invariant (forall k: int :: 0 <= k && k < i ==> work[k] < 0);
  {
    if (work[i] > 0) {
      result := i + 1;
      assert MissingPrefix(nums, numsSize, result);
      assert (forall k: int :: 0 <= k && k < numsSize ==> nums[k] != result);
      assert (forall p: int :: 1 <= p && p < result ==>
        (exists k: int :: 0 <= k && k < numsSize && nums[k] == p));
      return;
    }
    i := i + 1;
  }
  result := numsSize + 1;
  assert MissingPrefix(nums, numsSize, result);
  assert (forall k: int :: 0 <= k && k < numsSize ==> nums[k] != result);
  assert (forall p: int :: 1 <= p && p < result ==>
    (exists k: int :: 0 <= k && k < numsSize && nums[k] == p));
}
