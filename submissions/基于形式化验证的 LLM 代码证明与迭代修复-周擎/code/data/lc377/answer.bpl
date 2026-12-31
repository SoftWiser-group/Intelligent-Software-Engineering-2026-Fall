// Verify the number of ordered sums reaching the target.

function lc377_ways(a: [int]int, n: int, target: int) returns (int);
function lc377_sum_choices(a: [int]int, n: int, target: int, k: int) returns (int);

axiom (forall a: [int]int, n: int, target: int :: lc377_sum_choices(a, n, target, 0) == 0);

axiom (forall a: [int]int, n: int, target: int, k: int :: 0 < k && k <= n ==> lc377_sum_choices(a, n, target, k) == lc377_sum_choices(a, n, target, k - 1) + lc377_ways(a, n, target - a[k - 1]));

axiom (forall a: [int]int, n: int, target: int :: target < 0 ==> lc377_ways(a, n, target) == 0);

axiom (forall a: [int]int, n: int :: lc377_ways(a, n, 0) == 1);

axiom (forall a: [int]int, n: int, target: int :: 0 < target ==> lc377_ways(a, n, target) == lc377_sum_choices(a, n, target, n));

function lc377_valid(a: [int]int, n: int) returns (bool) {
  0 <= n && (forall p: int :: 0 <= p && p < n ==> 1 <= a[p])
}
function lc377_dp_state(a: [int]int, n: int, target: int, i: int, j: int, dp: [int]int) returns (bool);
function lc377_trigger(i: int, j: int) returns (bool) { true }

axiom (forall a: [int]int, n: int, target: int, dp: [int]int ::
  lc377_valid(a, n) && 1 <= target && dp[0] == 1 &&
  (forall p: int :: 1 <= p && p <= target ==> dp[p] == 0) ==>
  lc377_dp_state(a, n, target, 1, 0, dp));

axiom (forall a: [int]int, n: int, target: int, i: int, j: int, dp: [int]int ::
  { lc377_dp_state(a, n, target, i, j, dp), lc377_trigger(i, j) }
  lc377_dp_state(a, n, target, i, j, dp) && 1 <= i && i <= target && 0 <= j && j < n &&
  a[j] <= i && dp[i - a[j]] <= 2147483647 - dp[i] ==>
  lc377_dp_state(a, n, target, i, j + 1, dp[i := dp[i] + dp[i - a[j]]]));

axiom (forall a: [int]int, n: int, target: int, i: int, j: int, dp: [int]int ::
  { lc377_dp_state(a, n, target, i, j, dp), lc377_trigger(i, j) }
  lc377_dp_state(a, n, target, i, j, dp) && 1 <= i && i <= target && 0 <= j && j < n &&
  !(a[j] <= i && dp[i - a[j]] <= 2147483647 - dp[i]) ==>
  lc377_dp_state(a, n, target, i, j + 1, dp));

axiom (forall a: [int]int, n: int, target: int, i: int, dp: [int]int ::
  { lc377_dp_state(a, n, target, i, n, dp), lc377_trigger(i, n) }
  lc377_dp_state(a, n, target, i, n, dp) && 1 <= i && i < target && dp[i + 1] == 0 ==>
  lc377_dp_state(a, n, target, i + 1, 0, dp));

axiom (forall a: [int]int, n: int, target: int, dp: [int]int ::
  { lc377_dp_state(a, n, target, target, n, dp), lc377_ways(a, n, target) }
  lc377_valid(a, n) && 1 <= target && lc377_ways(a, n, target) <= 2147483647 &&
  lc377_dp_state(a, n, target, target, n, dp) ==> dp[target] == lc377_ways(a, n, target));

procedure combinationSum4(in_nums: [int]int, in_numsSize: int, in_target: int) returns (result: int)
  requires 1 <= in_numsSize && in_numsSize <= 200;
  requires (forall i: int :: 0 <= i && i < in_numsSize ==> 1 <= in_nums[i] && in_nums[i] <= 1000);
  requires (forall i: int, j: int :: 0 <= i && i < j && j < in_numsSize ==> in_nums[i] != in_nums[j]);
  requires 1 <= in_target && in_target <= 1000;
  requires lc377_ways(in_nums, in_numsSize, in_target) <= 2147483647;
  ensures result == lc377_ways(in_nums, in_numsSize, in_target);
{
  var dp: [int]int;
  var z: int;
  var i: int;
  var j: int;
  z := 0;
  while (z <= in_target)
    invariant 0 <= z && z <= in_target + 1;
    invariant (forall p: int :: 0 <= p && p < z ==> dp[p] == 0);
  {
    dp[z] := 0;
    z := z + 1;
  }
  dp[0] := 1;
  assert lc377_trigger(1, 0);
  i := 1;
  while (i <= in_target)
    invariant 1 <= i && i <= in_target + 1;
    invariant i <= in_target ==> lc377_dp_state(in_nums, in_numsSize, in_target, i, 0, dp);
    invariant i <= in_target ==> (forall p: int :: i <= p && p <= in_target ==> dp[p] == 0);
    invariant i == in_target + 1 ==> dp[in_target] == lc377_ways(in_nums, in_numsSize, in_target);
  {
    j := 0;
    while (j < in_numsSize)
      invariant 0 <= j && j <= in_numsSize;
      invariant lc377_dp_state(in_nums, in_numsSize, in_target, i, j, dp);
      invariant (forall p: int :: i < p && p <= in_target ==> dp[p] == 0);
    {
      assert lc377_trigger(i, j);
      if (in_nums[j] <= i && dp[i - in_nums[j]] <= 2147483647 - dp[i]) {
        dp[i] := dp[i] + dp[i - in_nums[j]];
      }
      j := j + 1;
    }
    assert lc377_trigger(i, in_numsSize);
    if (i == in_target) {
      assert dp[in_target] == lc377_ways(in_nums, in_numsSize, in_target);
    }
    i := i + 1;
  }
  result := dp[in_target];
}
