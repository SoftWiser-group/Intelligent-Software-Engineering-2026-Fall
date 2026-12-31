// Verify the arithmetic subarray count.

function lc413_is_arithmetic(a: [int]int, i: int, j: int) returns (bool);

axiom (forall a: [int]int, i: int, j: int :: (lc413_is_arithmetic(a, i, j) <==> (0 <= i && i + 2 <= j && (forall k: int :: i + 2 <= k && k <= j ==> a[k] - a[k - 1] == a[i + 1] - a[i]))));
function lc413_end_count(a: [int]int, e: int, k: int) returns (int);

axiom (forall a: [int]int, e: int :: lc413_end_count(a, e, 0) == 0);

axiom (forall a: [int]int, e: int, k: int :: 0 < k && k <= e ==> lc413_end_count(a, e, k) == lc413_end_count(a, e, k - 1) + (if lc413_is_arithmetic(a, k - 1, e - 1) then 1 else 0));
function lc413_count(a: [int]int, n: int) returns (int);

axiom (forall a: [int]int :: lc413_count(a, 0) == 0);

axiom (forall a: [int]int, n: int :: 0 < n ==> lc413_count(a, n) == lc413_count(a, n - 1) + lc413_end_count(a, n, n));

axiom (forall a: [int]int, i: int :: 2 <= i ==>
  lc413_end_count(a, i + 1, i + 1) ==
    (if a[i - 1] - a[i] == a[i - 2] - a[i - 1]
     then lc413_end_count(a, i, i) + 1 else 0));

axiom (forall a: [int]int, n: int :: 0 <= n && n <= 2 ==> lc413_count(a, n) == 0 && lc413_end_count(a, n, n) == 0);

procedure numberOfArithmeticSlices(in_nums: [int]int, in_numsSize: int) returns (result: int)
  requires 1 <= in_numsSize && in_numsSize <= 5000;
  requires (forall i: int :: 0 <= i && i < in_numsSize ==> -1000 <= in_nums[i] && in_nums[i] <= 1000);
  ensures result == lc413_count(in_nums, in_numsSize);
{
  var d: int;
  var t: int;
  var ans: int;
  var i: int;
  if (in_numsSize == 1) {
    result := 0;
    return;
  }
  d := in_nums[0] - in_nums[1];
  t := 0;
  ans := 0;
  i := 2;
  while (i < in_numsSize)
    invariant 2 <= i && i <= in_numsSize;
    invariant d == in_nums[i - 2] - in_nums[i - 1];
    invariant t == lc413_end_count(in_nums, i, i);
    invariant ans == lc413_count(in_nums, i);
  {
    if (in_nums[i - 1] - in_nums[i] == d) {
      t := t + 1;
    } else {
      d := in_nums[i - 1] - in_nums[i];
      t := 0;
    }
    ans := ans + t;
    i := i + 1;
  }
  result := ans;
}
