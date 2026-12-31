// Verify inclusive range sums.

function RangeSum(a: [int]int, lo: int, hi: int) returns (int);

axiom (forall a: [int]int, lo: int :: RangeSum(a, lo, lo) == 0);

axiom (forall a: [int]int, lo: int, hi: int :: lo <= hi ==>
  RangeSum(a, lo, hi + 1) == RangeSum(a, lo, hi) + a[hi]);

axiom (forall a: [int]int, lo: int, hi: int :: 0 <= lo && lo <= hi ==>
  RangeSum(a, 0, hi) - RangeSum(a, 0, lo) == RangeSum(a, lo, hi));

procedure numArrayCreate(nums: [int]int, numsSize: int)
  returns (sums: [int]int)
  requires 0 <= numsSize;
  ensures (forall k: int :: 0 <= k && k <= numsSize ==>
    sums[k] == RangeSum(nums, 0, k));
{
  var i: int;

  sums[0] := 0;
  i := 0;
  while (i < numsSize)
    invariant 0 <= i && i <= numsSize;
    invariant (forall k: int :: 0 <= k && k <= i ==>
      sums[k] == RangeSum(nums, 0, k));
  {
    sums[i + 1] := sums[i] + nums[i];
    i := i + 1;
  }
}

procedure numArraySumRange(nums: [int]int, sums: [int]int,
                           numsSize: int, i: int, j: int)
  returns (result: int)
  requires 0 <= i && i <= j && j < numsSize;
  requires (forall k: int :: 0 <= k && k <= numsSize ==>
    sums[k] == RangeSum(nums, 0, k));
  ensures result == RangeSum(nums, i, j + 1);
{
  result := sums[j + 1] - sums[i];
}

procedure numArrayFree(sums: [int]int) returns (freed: [int]int)
{
  freed := (lambda i: int :: 0);
}
