// Verify the number of sign assignments reaching the target.

function lc494_sum(a: [int]int, k: int) returns (int);

axiom (forall a: [int]int :: lc494_sum(a, 0) == 0);

axiom (forall a: [int]int, k: int :: 0 < k ==> lc494_sum(a, k) == lc494_sum(a, k - 1) + a[k - 1]);
function lc494_ways(a: [int]int, n: int, i: int, target: int) returns (int);

axiom (forall a: [int]int, n: int, target: int :: lc494_ways(a, n, n, target) == (if target == 0 then 1 else 0));

axiom (forall a: [int]int, n: int, i: int, target: int :: 0 <= i && i < n ==> lc494_ways(a, n, i, target) == lc494_ways(a, n, i + 1, target - a[i]) + lc494_ways(a, n, i + 1, target + a[i]));

procedure backtrack(nums: [int]int, numSize: int, target: int, index: int, sum: int,
                    countIn: int) returns (countOut: int)
  requires 0 <= index && index <= numSize;
  ensures countOut == countIn + lc494_ways(nums, numSize, index, target - sum);
{
  var afterPlus: int;
  if (index == numSize) {
    countOut := countIn;
    if (sum == target) {
      countOut := countOut + 1;
    }
  } else {
    call afterPlus := backtrack(nums, numSize, target, index + 1, sum + nums[index], countIn);
    call countOut := backtrack(nums, numSize, target, index + 1, sum - nums[index], afterPlus);
  }
}

procedure findTargetSumWays(in_nums: [int]int, in_numsSize: int, in_target: int) returns (result: int)
  requires 1 <= in_numsSize && in_numsSize <= 20;
  requires (forall i: int :: 0 <= i && i < in_numsSize ==> 0 <= in_nums[i] && in_nums[i] <= 1000);
  requires 0 <= lc494_sum(in_nums, in_numsSize) && lc494_sum(in_nums, in_numsSize) <= 1000;
  requires -1000 <= in_target && in_target <= 1000;
  ensures result == lc494_ways(in_nums, in_numsSize, 0, in_target);
{
  var count: int;
  count := 0;
  call count := backtrack(in_nums, in_numsSize, in_target, 0, 0, count);
  result := count;
}
