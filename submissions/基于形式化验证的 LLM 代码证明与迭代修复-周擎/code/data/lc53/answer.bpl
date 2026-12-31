// Verify the maximum subarray sum.

function RangeSum(a: [int]int, l: int, r: int) returns (int);

axiom (forall a: [int]int, l: int :: RangeSum(a, l, l) == 0);

axiom (forall a: [int]int, l: int, r: int :: l < r ==>
  RangeSum(a, l, r) == RangeSum(a, l, r - 1) + a[r - 1]);

axiom (forall a: [int]int, l: int :: RangeSum(a, l, l + 1) == a[l]);

axiom (forall a: [int]int, l: int, r: int :: l <= r ==>
  RangeSum(a, l, r + 1) == RangeSum(a, l, r) + a[r]);

procedure maxSubArray(nums: [int]int, numsSize: int) returns (result: int)
  requires 1 <= numsSize && numsSize <= 100000;
  requires (forall i: int :: 0 <= i && i < numsSize ==>
    -10000 <= nums[i] && nums[i] <= 10000);
  ensures (exists l: int, r: int :: 0 <= l && l <= r && r < numsSize &&
    result == RangeSum(nums, l, r + 1));
  ensures (forall l: int, r: int :: 0 <= l && l <= r && r < numsSize ==>
    result >= RangeSum(nums, l, r + 1));
{
  var pre: int;
  var maxAns: int;
  var i: int;

  pre := 0;
  maxAns := nums[0];
  i := 0;
  while (i < numsSize)
    invariant 0 <= i && i <= numsSize;
    invariant -10000 <= pre && pre <= 10000 * i;
    invariant -10000 <= maxAns && maxAns <= 10000 * numsSize;
    invariant i == 0 ==> pre == 0;
    invariant i > 0 ==> (exists l: int :: 0 <= l && l < i &&
      pre == RangeSum(nums, l, i));
    invariant i > 0 ==> (forall l: int :: 0 <= l && l < i ==>
      pre >= RangeSum(nums, l, i));
    invariant i == 0 ==> maxAns == nums[0];
    invariant i > 0 ==> (exists l: int, r: int ::
      0 <= l && l <= r && r < i && maxAns == RangeSum(nums, l, r + 1));
    invariant (forall l: int, r: int :: 0 <= l && l <= r && r < i ==>
      maxAns >= RangeSum(nums, l, r + 1));
  {
    pre := if pre + nums[i] >= nums[i] then pre + nums[i] else nums[i];
    maxAns := if maxAns >= pre then maxAns else pre;
    i := i + 1;
  }
  result := maxAns;
}
