// Verify the missing values from one to n.

function lc448_present(a: [int]int, n: int, x: int) returns (bool) {
  (exists j: int :: 0 <= j && j < n && a[j] == x)
}

axiom (forall a: [int]int, n: int, x: int ::
  { lc448_present(a, n, x) }
  (lc448_present(a, n, x) <==> (exists j: int :: 0 <= j && j < n && a[j] == x)));
function lc448_present_prefix(a: [int]int, upto: int, x: int) returns (bool) {
  (exists j: int :: 0 <= j && j < upto && a[j] == x)
}
function lc448_mark_state(original: [int]int, n: int, i: int, marked: [int]int) returns (bool);
function lc448_mark_trigger(i: int) returns (bool) { true }

axiom (forall a: [int]int, n: int :: 1 <= n ==> lc448_mark_state(a, n, 0, a));

axiom (forall a: [int]int, n: int, i: int, marked: [int]int ::
  { lc448_mark_state(a, n, i, marked), lc448_mark_trigger(i) }
  lc448_mark_state(a, n, i, marked) && 0 <= i && i < n &&
  (forall p: int :: 0 <= p && p < n ==> 1 <= a[p] && a[p] <= n) ==>
  (marked[i] - 1) mod n == a[i] - 1);

axiom (forall a: [int]int, n: int, i: int, marked: [int]int ::
  { lc448_mark_state(a, n, i, marked), lc448_mark_trigger(i) }
  lc448_mark_state(a, n, i, marked) && 0 <= i && i < n && marked[(marked[i] - 1) mod n] <= n ==>
  lc448_mark_state(a, n, i + 1, marked[(marked[i] - 1) mod n := marked[(marked[i] - 1) mod n] + n]));

axiom (forall a: [int]int, n: int, i: int, marked: [int]int ::
  { lc448_mark_state(a, n, i, marked), lc448_mark_trigger(i) }
  lc448_mark_state(a, n, i, marked) && 0 <= i && i < n && marked[(marked[i] - 1) mod n] > n ==>
  lc448_mark_state(a, n, i + 1, marked));

axiom (forall a: [int]int, n: int, marked: [int]int, p: int ::
  { lc448_mark_state(a, n, n, marked), lc448_present(a, n, p + 1) }
  1 <= n && lc448_mark_state(a, n, n, marked) && 0 <= p && p < n ==>
  (marked[p] > n <==> lc448_present(a, n, p + 1)));

function lc448_emit_state(original: [int]int, n: int, marked: [int]int, i: int, out: [int]int, size: int) returns (bool);
function lc448_emit_trigger(i: int) returns (bool) { true }

axiom (forall a: [int]int, n: int, marked: [int]int :: lc448_emit_state(a, n, marked, 0, marked, 0));

axiom (forall a: [int]int, n: int, marked: [int]int, i: int, out: [int]int, size: int ::
  { lc448_emit_state(a, n, marked, i, out, size), lc448_emit_trigger(i) }
  lc448_emit_state(a, n, marked, i, out, size) && 0 <= i && i < n && marked[i] <= n ==>
  lc448_emit_state(a, n, marked, i + 1, out[size := i + 1], size + 1));

axiom (forall a: [int]int, n: int, marked: [int]int, i: int, out: [int]int, size: int ::
  { lc448_emit_state(a, n, marked, i, out, size), lc448_emit_trigger(i) }
  lc448_emit_state(a, n, marked, i, out, size) && 0 <= i && i < n && marked[i] > n ==>
  lc448_emit_state(a, n, marked, i + 1, out, size));

axiom (forall a: [int]int, n: int, marked: [int]int, out: [int]int, size: int ::
  lc448_mark_state(a, n, n, marked) && lc448_emit_state(a, n, marked, n, out, size) ==>
  0 <= size && size <= n);

axiom (forall a: [int]int, n: int, marked: [int]int, out: [int]int, size: int, p: int ::
  { lc448_emit_state(a, n, marked, n, out, size), out[p] }
  lc448_mark_state(a, n, n, marked) && lc448_emit_state(a, n, marked, n, out, size) && 0 <= p && p < size ==>
  1 <= out[p] && out[p] <= n && !lc448_present(a, n, out[p]));

axiom (forall a: [int]int, n: int, marked: [int]int, out: [int]int, size: int, p: int, q: int ::
  { lc448_emit_state(a, n, marked, n, out, size), out[p], out[q] }
  lc448_mark_state(a, n, n, marked) && lc448_emit_state(a, n, marked, n, out, size) && 0 <= p && p < q && q < size ==>
  out[p] != out[q]);

axiom (forall a: [int]int, n: int, marked: [int]int, out: [int]int, size: int ::
  { lc448_emit_state(a, n, marked, n, out, size) }
  lc448_mark_state(a, n, n, marked) && lc448_emit_state(a, n, marked, n, out, size) ==>
  (forall x: int :: 1 <= x && x <= n ==>
    ((exists p: int :: 0 <= p && p < size && out[p] == x) <==>
      !(exists q: int :: 0 <= q && q < n && a[q] == x))));

procedure findDisappearedNumbers(in_nums: [int]int, in_numsSize: int)
  returns (result: [int]int, returnSize: [int]int)
  requires 1 <= in_numsSize && in_numsSize <= 100000;
  requires (forall i: int :: 0 <= i && i < in_numsSize ==> 1 <= in_nums[i] && in_nums[i] <= in_numsSize);
  ensures 0 <= returnSize[0] && returnSize[0] <= in_numsSize;
  ensures (forall i: int :: 0 <= i && i < returnSize[0] ==> 1 <= result[i] && result[i] <= in_numsSize && !(exists j: int :: 0 <= j && j < in_numsSize && in_nums[j] == result[i]));
  ensures (forall i: int, j: int :: 0 <= i && i < j && j < returnSize[0] ==> result[i] != result[j]);
  ensures (forall x: int :: 1 <= x && x <= in_numsSize ==> ((exists i: int :: 0 <= i && i < returnSize[0] && result[i] == x) <==> !(exists j: int :: 0 <= j && j < in_numsSize && in_nums[j] == x)));
{
  var nums: [int]int;
  var oldNums: [int]int;
  var i: int;
  var x: int;
  var size: int;
  oldNums := in_nums;
  nums := in_nums;
  i := 0;
  assert lc448_mark_trigger(0);
  while (i < in_numsSize)
    invariant 0 <= i && i <= in_numsSize;
    invariant lc448_mark_state(oldNums, in_numsSize, i, nums);
  {
    assert lc448_mark_trigger(i);
    x := (nums[i] - 1) mod in_numsSize;
    assert x == oldNums[i] - 1;
    if (nums[x] <= in_numsSize) {
      nums[x] := nums[x] + in_numsSize;
    }
    i := i + 1;
  }
  returnSize[0] := 0;
  size := returnSize[0];
  i := 0;
  result := nums;
  assert lc448_emit_trigger(0);
  while (i < in_numsSize)
    invariant 0 <= i && i <= in_numsSize;
    invariant lc448_emit_state(oldNums, in_numsSize, nums, i, result, size);
  {
    assert lc448_emit_trigger(i);
    if (nums[i] <= in_numsSize) {
      result[size] := i + 1;
      size := size + 1;
    }
    i := i + 1;
  }
  returnSize[0] := size;
  assert oldNums == in_nums;
  assert returnSize[0] == size;
}
