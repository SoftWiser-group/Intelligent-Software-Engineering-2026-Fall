// Verify the maximum pairwise XOR.

function lc421_xor(x: int, y: int) returns (int);

axiom lc421_xor(0, 0) == 0;

axiom (forall x: int, y: int :: 0 <= x && 0 <= y && 0 < x + y ==> lc421_xor(x, y) == ((x mod 2 + y mod 2) mod 2) + 2 * lc421_xor(x div 2, y div 2));

function lc421_pow2(k: int) returns (int);

axiom lc421_pow2(0) == 1;

axiom (forall k: int :: 0 < k ==> lc421_pow2(k) == 2 * lc421_pow2(k - 1));
function lc421_top(x: int, k: int) returns (int) { x div lc421_pow2(k) }
function lc421_has_top(a: [int]int, n: int, k: int, value: int) returns (bool) {
  (exists q: int :: 0 <= q && q < n && lc421_top(a[q], k) == value)
}
function lc421_scan_found(a: [int]int, n: int, k: int, candidate: int, upto: int) returns (bool) {
  (exists p: int, q: int :: 0 <= p && p < upto && 0 <= q && q < n &&
    lc421_top(a[q], k) == lc421_xor(candidate, lc421_top(a[p], k)))
}
function lc421_possible(a: [int]int, n: int, k: int, candidate: int) returns (bool) {
  (exists p: int, q: int :: 0 <= p && p < n && 0 <= q && q < n &&
    lc421_xor(lc421_top(a[p], k), lc421_top(a[q], k)) == candidate)
}
function lc421_best_prefix(a: [int]int, n: int, k: int) returns (int);

axiom (forall c: int, p: int, q: int :: 0 <= c && 0 <= p && 0 <= q ==>
  (q == lc421_xor(c, p) <==> lc421_xor(p, q) == c));
function lc421_all_false(set: [int]bool) returns (bool) {
  (forall value: int :: !set[value])
}
function lc421_hash_state(a: [int]int, n: int, k: int, i: int, set: [int]bool) returns (bool);
function lc421_scan_state(a: [int]int, n: int, k: int, candidate: int,
                          set: [int]bool, i: int, found: bool) returns (bool);
function lc421_key(kind: int, i: int) returns (int);

axiom (forall kind: int, i: int :: { lc421_key(kind, i) } lc421_key(kind, i) == 0);

axiom (forall a: [int]int, n: int, k: int, set: [int]bool ::
  lc421_all_false(set) ==> lc421_hash_state(a, n, k, 0, set));

axiom (forall a: [int]int, n: int, k: int, i: int, set: [int]bool ::
  { lc421_hash_state(a, n, k, i, set), lc421_key(0, i) }
  lc421_hash_state(a, n, k, i, set) && 0 <= i && i < n ==>
  lc421_hash_state(a, n, k, i + 1,
    (if set[lc421_top(a[i], k)] then set else set[lc421_top(a[i], k) := true])));

axiom (forall a: [int]int, n: int, k: int, set: [int]bool, value: int ::
  lc421_hash_state(a, n, k, n, set) ==> (set[value] <==> lc421_has_top(a, n, k, value)));

axiom (forall a: [int]int, n: int, k: int, candidate: int, set: [int]bool ::
  lc421_hash_state(a, n, k, n, set) ==>
  lc421_scan_state(a, n, k, candidate, set, 0, false));

axiom (forall a: [int]int, n: int, k: int, candidate: int, set: [int]bool, i: int ::
  { lc421_scan_state(a, n, k, candidate, set, i, false), lc421_key(1, i) }
  lc421_scan_state(a, n, k, candidate, set, i, false) && 0 <= i && i < n ==>
  (if set[lc421_xor(candidate, lc421_top(a[i], k))]
   then lc421_scan_state(a, n, k, candidate, set, i, true)
   else lc421_scan_state(a, n, k, candidate, set, i + 1, false)));

axiom (forall a: [int]int, n: int, k: int, candidate: int, set: [int]bool, i: int, found: bool ::
  { lc421_scan_state(a, n, k, candidate, set, i, found) }
  lc421_hash_state(a, n, k, n, set) &&
  lc421_scan_state(a, n, k, candidate, set, i, found) && (found || i == n) ==>
  (found <==> lc421_possible(a, n, k, candidate)));

axiom (forall a: [int]int, n: int :: 1 <= n &&
  (forall p: int :: 0 <= p && p < n ==> 0 <= a[p] && a[p] <= 2147483647) ==>
  lc421_best_prefix(a, n, 31) == 0);

axiom (forall a: [int]int, n: int, k: int, prior: int :: 1 <= n && 0 <= k && k <= 30 &&
  prior == lc421_best_prefix(a, n, k + 1) ==>
  lc421_best_prefix(a, n, k) ==
    (if lc421_possible(a, n, k, prior * 2 + 1) then prior * 2 + 1 else prior * 2));

axiom (forall a: [int]int, n: int :: 1 <= n ==>
  (exists p: int, q: int :: 0 <= p && p <= q && q < n &&
    lc421_best_prefix(a, n, 0) == lc421_xor(a[p], a[q])) &&
  (forall p: int, q: int :: 0 <= p && p <= q && q < n ==>
    lc421_xor(a[p], a[q]) <= lc421_best_prefix(a, n, 0)));

procedure findMaximumXor(in_nums: [int]int, in_numsSize: int) returns (result: int)
  requires 1 <= in_numsSize && in_numsSize <= 200000;
  requires (forall i: int :: 0 <= i && i < in_numsSize ==> 0 <= in_nums[i] && in_nums[i] <= 2147483647);
  ensures (exists i: int, j: int :: 0 <= i && i <= j && j < in_numsSize && result == lc421_xor(in_nums[i], in_nums[j]));
  ensures (forall i: int, j: int :: 0 <= i && i <= j && j < in_numsSize ==> lc421_xor(in_nums[i], in_nums[j]) <= result);
{
  var x: int;
  var k: int;
  var i: int;
  var prefix: int;
  var wanted: int;
  var hashTable: [int]bool;
  var x_next: int;
  var found: bool;
  x := 0;
  k := 30;
  while (k >= 0)
    invariant -1 <= k && k <= 30;
    invariant x == lc421_best_prefix(in_nums, in_numsSize, k + 1);
    invariant 0 <= x;
  {

    hashTable := (lambda value: int :: false);
    i := 0;
    while (i < in_numsSize)
      invariant 0 <= i && i <= in_numsSize;
      invariant lc421_hash_state(in_nums, in_numsSize, k, i, hashTable);
    {
      assert lc421_key(0, i) == 0;
      prefix := lc421_top(in_nums[i], k);
      if (!hashTable[prefix]) {
        hashTable[prefix] := true;
      }
      i := i + 1;
    }
    x_next := x * 2 + 1;
    found := false;
    i := 0;
    while (i < in_numsSize && !found)
      invariant 0 <= i && i <= in_numsSize;
      invariant lc421_hash_state(in_nums, in_numsSize, k, in_numsSize, hashTable);
      invariant lc421_scan_state(in_nums, in_numsSize, k, x_next, hashTable, i, found);
    {
      assert lc421_key(1, i) == 0;
      wanted := lc421_xor(x_next, lc421_top(in_nums[i], k));
      if (hashTable[wanted]) {
        found := true;
      }
      if (!found) {
        i := i + 1;
      }
    }
    assert (found <==> lc421_possible(in_nums, in_numsSize, k, x_next));
    if (found) {
      x := x_next;
    } else {
      x := x_next - 1;
    }
    k := k - 1;
  }
  result := x;
}
