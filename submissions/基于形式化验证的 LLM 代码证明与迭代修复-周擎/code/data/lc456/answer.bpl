// Verify 132 pattern detection.

function lc456_has132(a: [int]int, n: int) returns (bool) {
  (exists i: int, j: int, k: int :: 0 <= i && i < j && j < k && k < n &&
    a[i] < a[k] && a[k] < a[j])
}
function lc456_outer(a: [int]int, n: int, i: int, stack: [int]int, top: int, maxk: int) returns (bool);
function lc456_inner(a: [int]int, n: int, i: int, stack: [int]int, top: int, maxk: int) returns (bool);
function lc456_key(i: int, top: int) returns (int);

axiom (forall i: int, top: int :: { lc456_key(i, top) } lc456_key(i, top) == 0);

axiom (forall a: [int]int, n: int, i: int, stack: [int]int, top: int, maxk: int ::
  lc456_outer(a, n, i, stack, top, maxk) && 0 <= i ==> 0 <= top && top <= n - i - 1);

axiom (forall a: [int]int, n: int, i: int, stack: [int]int, top: int, maxk: int ::
  lc456_inner(a, n, i, stack, top, maxk) && 0 <= i ==> 0 <= top && top <= n - i - 1);

axiom (forall a: [int]int, n: int, stack: [int]int :: 1 <= n && stack[0] == a[n - 1] ==>
  lc456_outer(a, n, n - 2, stack, 1, -2147483648));

axiom (forall a: [int]int, n: int, stack: [int]int :: 1 <= n ==>
  lc456_outer(a, n, n - 2, stack[0 := a[n - 1]], 1, -2147483648));

axiom (forall a: [int]int, n: int, i: int, stack: [int]int, top: int, maxk: int ::
  lc456_outer(a, n, i, stack, top, maxk) && 0 <= i && a[i] < maxk ==> lc456_has132(a, n));

axiom (forall a: [int]int, n: int, i: int, stack: [int]int, top: int, maxk: int ::
  lc456_outer(a, n, i, stack, top, maxk) && 0 <= i && a[i] >= maxk ==>
  lc456_inner(a, n, i, stack, top, maxk));

axiom (forall a: [int]int, n: int, i: int, stack: [int]int, top: int, maxk: int ::
  { lc456_inner(a, n, i, stack, top, maxk), lc456_key(i, top) }
  lc456_inner(a, n, i, stack, top, maxk) && 0 < top && a[i] > stack[top - 1] ==>
  lc456_inner(a, n, i, stack, top - 1, stack[top - 1]));

axiom (forall a: [int]int, n: int, i: int, stack: [int]int, top: int, maxk: int ::
  { lc456_inner(a, n, i, stack, top, maxk), lc456_key(i, top) }
  lc456_inner(a, n, i, stack, top, maxk) && !(0 < top && a[i] > stack[top - 1]) && a[i] > maxk ==>
  lc456_outer(a, n, i - 1, stack[top := a[i]], top + 1, maxk));

axiom (forall a: [int]int, n: int, i: int, stack: [int]int, top: int, maxk: int ::
  { lc456_inner(a, n, i, stack, top, maxk), lc456_key(i, top) }
  lc456_inner(a, n, i, stack, top, maxk) && !(0 < top && a[i] > stack[top - 1]) && a[i] <= maxk ==>
  lc456_outer(a, n, i - 1, stack, top, maxk));

axiom (forall a: [int]int, n: int, stack: [int]int, top: int, maxk: int ::
  lc456_outer(a, n, -1, stack, top, maxk) ==> !lc456_has132(a, n));

procedure find132pattern(in_nums: [int]int, in_numsSize: int) returns (result: int)
  requires 1 <= in_numsSize && in_numsSize <= 20000;
  requires (forall i: int :: 0 <= i && i < in_numsSize ==> -1000000000 <= in_nums[i] && in_nums[i] <= 1000000000);
  ensures result == 0 || result == 1;
  ensures (result == 1) <==> (exists i: int, j: int, k: int :: 0 <= i && i < j && j < k && k < in_numsSize && in_nums[i] < in_nums[k] && in_nums[k] < in_nums[j]);
{
  var candidate_k: [int]int; var top: int; var max_k: int; var i: int;
  top := 0; candidate_k[top] := in_nums[in_numsSize - 1]; top := top + 1;
  max_k := -2147483648; i := in_numsSize - 2;
  assert lc456_outer(in_nums, in_numsSize, i, candidate_k, top, max_k);
  while (i >= 0)
    invariant -1 <= i && i <= in_numsSize - 2;
    invariant 0 <= top && top <= in_numsSize;
    invariant lc456_outer(in_nums, in_numsSize, i, candidate_k, top, max_k);
  {
    if (in_nums[i] < max_k) { result := 1; return; }
    assert lc456_inner(in_nums, in_numsSize, i, candidate_k, top, max_k);
    while (top != 0 && in_nums[i] > candidate_k[top - 1])
      invariant 0 <= top && top <= in_numsSize;
      invariant lc456_inner(in_nums, in_numsSize, i, candidate_k, top, max_k);
    {
      assert lc456_key(i, top) == 0;
      top := top - 1; max_k := candidate_k[top];
    }
    assert lc456_key(i, top) == 0;
    if (in_nums[i] > max_k) {
      candidate_k[top] := in_nums[i]; top := top + 1;
    }
    if (lc456_outer(in_nums, in_numsSize, i - 1, candidate_k, top, max_k)) {
      i := i - 1;
    } else {
      i := i - 1;
    }
  }
  result := 0;
}
