// Verify the sorted insertion index.

procedure searchInsert(nums: [int]int, numsSize: int, target: int)
  returns (result: int)
  requires 1 <= numsSize && numsSize <= 10000;
  requires (forall i: int :: 0 <= i && i < numsSize ==>
    -10000 <= nums[i] && nums[i] <= 10000);
  requires (forall i: int, j: int :: 0 <= i && i < j && j < numsSize ==>
    nums[i] < nums[j]);
  requires -10000 <= target && target <= 10000;
  ensures 0 <= result && result <= numsSize;
  ensures (forall k: int :: 0 <= k && k < result ==> nums[k] < target);
  ensures (forall k: int :: result <= k && k < numsSize ==> target <= nums[k]);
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
    invariant (forall k: int :: 0 <= k && k < left ==> nums[k] < target);
    invariant (forall k: int :: ans <= k && k < numsSize ==> target <= nums[k]);
  {
    mid := (right - left) div 2 + left;
    if (target <= nums[mid]) {
      ans := mid;
      right := mid - 1;
    } else {
      left := mid + 1;
    }
  }
  result := ans;
}
