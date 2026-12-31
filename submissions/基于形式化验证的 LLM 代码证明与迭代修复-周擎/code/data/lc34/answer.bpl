// Verify the first and last target indices.

function Sorted(a: [int]int, n: int) returns (bool) {
  (forall i: int :: 0 <= i && i + 1 < n ==> a[i] <= a[i + 1])
}

axiom (forall a: [int]int, n: int, i: int, j: int ::
  Sorted(a, n) && 0 <= i && i < j && j < n ==> a[i] <= a[j]);

procedure binarySearch(nums: [int]int, numsSize: int, target: int, lower: int)
  returns (result: int)
  requires 0 <= numsSize && numsSize <= 100000;
  requires (forall i: int :: 0 <= i && i < numsSize ==>
    -1000000000 <= nums[i] && nums[i] <= 1000000000);
  requires Sorted(nums, numsSize);
  requires -1000000000 <= target && target <= 1000000000;
  requires lower == 0 || lower == 1;
  ensures 0 <= result && result <= numsSize;
  ensures lower == 1 ==> (forall k: int :: 0 <= k && k < result ==>
    nums[k] < target);
  ensures lower == 1 ==> (forall k: int :: result <= k && k < numsSize ==>
    target <= nums[k]);
  ensures lower == 0 ==> (forall k: int :: 0 <= k && k < result ==>
    nums[k] <= target);
  ensures lower == 0 ==> (forall k: int :: result <= k && k < numsSize ==>
    target < nums[k]);
{
  var left: int;
  var right: int;
  var ans: int;
  var mid: int;

  left := 0;
  right := numsSize - 1;
  ans := numsSize;
  while (left <= right)
    invariant 0 <= left && left <= ans && ans <= numsSize;
    invariant -1 <= right && right < numsSize;
    invariant ans == right + 1;
    invariant lower == 1 ==> (forall k: int :: 0 <= k && k < left ==>
      nums[k] < target);
    invariant lower == 1 ==> (forall k: int :: ans <= k && k < numsSize ==>
      target <= nums[k]);
    invariant lower == 0 ==> (forall k: int :: 0 <= k && k < left ==>
      nums[k] <= target);
    invariant lower == 0 ==> (forall k: int :: ans <= k && k < numsSize ==>
      target < nums[k]);
  {
    mid := (left + right) div 2;
    if (nums[mid] > target || (lower == 1 && nums[mid] >= target)) {
      right := mid - 1;
      ans := mid;
    } else {
      left := mid + 1;
    }
  }
  result := ans;
}

procedure searchRange(nums: [int]int, numsSize: int, target: int)
  returns (result: [int]int, returnSize: [int]int)
  requires 0 <= numsSize && numsSize <= 100000;
  requires (forall i: int :: 0 <= i && i < numsSize ==>
    -1000000000 <= nums[i] && nums[i] <= 1000000000);
  requires Sorted(nums, numsSize);
  requires -1000000000 <= target && target <= 1000000000;
  ensures returnSize[0] == 2;
  ensures (exists k: int :: 0 <= k && k < numsSize && nums[k] == target) ==>
    0 <= result[0] && result[0] <= result[1] && result[1] < numsSize &&
    nums[result[0]] == target && nums[result[1]] == target &&
    (forall k: int :: 0 <= k && k < result[0] ==> nums[k] != target) &&
    (forall k: int :: result[1] < k && k < numsSize ==> nums[k] != target);
  ensures !(exists k: int :: 0 <= k && k < numsSize && nums[k] == target) ==>
    result[0] == -1 && result[1] == -1;
{
  var leftIdx: int;
  var rightIdx: int;

  call leftIdx := binarySearch(nums, numsSize, target, 1);
  call rightIdx := binarySearch(nums, numsSize, target, 0);
  rightIdx := rightIdx - 1;
  returnSize[0] := 2;
  if (leftIdx <= rightIdx && rightIdx < numsSize &&
      nums[leftIdx] == target && nums[rightIdx] == target) {
    result[0] := leftIdx;
    result[1] := rightIdx;
    return;
  }
  result[0] := -1;
  result[1] := -1;
}
