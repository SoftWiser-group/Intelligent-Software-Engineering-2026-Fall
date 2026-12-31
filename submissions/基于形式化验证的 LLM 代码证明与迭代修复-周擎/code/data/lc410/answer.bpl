// Verify the minimum possible largest partition sum.

const lc410_INF: int;

axiom lc410_INF == 4557430888798830399;

function lc410_prefix(a: [int]int, k: int) returns (int);

axiom (forall a: [int]int :: lc410_prefix(a, 0) == 0);

axiom (forall a: [int]int, k: int :: 0 < k ==> lc410_prefix(a, k) == lc410_prefix(a, k - 1) + a[k - 1]);

function lc410_min(x: int, y: int) returns (int) { if x < y then x else y }
function lc410_max(x: int, y: int) returns (int) { if x > y then x else y }
function lc410_fold(a: [int]int, i: int, parts: int, upto: int) returns (int);
function lc410_dp(a: [int]int, i: int, parts: int) returns (int);

axiom (forall a: [int]int :: lc410_dp(a, 0, 0) == 0);

axiom (forall a: [int]int, i: int :: 0 < i ==> lc410_dp(a, i, 0) == lc410_INF);

axiom (forall a: [int]int, i: int, parts: int :: 0 <= i && i < parts ==> lc410_dp(a, i, parts) == lc410_INF);

axiom (forall a: [int]int, i: int, parts: int :: lc410_fold(a, i, parts, 0) == lc410_INF);

axiom (forall a: [int]int, i: int, parts: int, p: int ::
  0 <= p && p < i && 1 <= parts ==>
  lc410_fold(a, i, parts, p + 1) == lc410_min(lc410_fold(a, i, parts, p),
    lc410_max(lc410_dp(a, p, parts - 1), lc410_prefix(a, i) - lc410_prefix(a, p))));

axiom (forall a: [int]int, i: int, parts: int :: 1 <= parts && parts <= i ==>
  lc410_dp(a, i, parts) == lc410_fold(a, i, parts, i));

axiom (forall a: [int]int, n: int, parts: int ::
  1 <= parts && parts <= n && (forall p: int :: 0 <= p && p < n ==> 0 <= a[p]) ==>
  0 <= lc410_dp(a, n, parts) &&
  (exists cuts: [int]int :: cuts[0] == 0 && cuts[parts] == n &&
    (forall s: int :: 0 <= s && s < parts ==> cuts[s] < cuts[s + 1]) &&
    (forall s: int :: 0 <= s && s < parts ==>
      lc410_prefix(a, cuts[s + 1]) - lc410_prefix(a, cuts[s]) <= lc410_dp(a, n, parts))));

axiom (forall a: [int]int, n: int, parts: int ::
  { lc410_dp(a, n, parts) }
  1 <= parts && parts <= n && (forall p: int :: 0 <= p && p < n ==> 0 <= a[p]) ==>
  (forall bound: int :: 0 <= bound && bound < lc410_dp(a, n, parts) ==>
    !(exists cuts: [int]int :: cuts[0] == 0 && cuts[parts] == n &&
      (forall s: int :: 0 <= s && s < parts ==> cuts[s] < cuts[s + 1]) &&
      (forall s: int :: 0 <= s && s < parts ==>
        lc410_prefix(a, cuts[s + 1]) - lc410_prefix(a, cuts[s]) <= bound))));

function lc410_prefix_complete(a: [int]int, n: int, sub: [int]int) returns (bool) {
  (forall q: int :: 0 <= q && q <= n ==> sub[q] == lc410_prefix(a, q))
}
function lc410_initialized(f: [int][int]int) returns (bool) {
  f[0][0] == 0 && (forall r: int, c: int :: r != 0 || c != 0 ==> f[r][c] == lc410_INF)
}
function lc410_state(a: [int]int, n: int, parts: int, sub: [int]int, f: [int][int]int,
                     i: int, j: int, p: int) returns (bool);
function lc410_row_done(a: [int]int, n: int, parts: int, sub: [int]int, f: [int][int]int, i: int) returns (bool);
function lc410_no_smaller(a: [int]int, n: int, parts: int, value: int) returns (bool) {
  (forall bound: int :: 0 <= bound && bound < value ==>
    !(exists cuts: [int]int :: cuts[0] == 0 && cuts[parts] == n &&
      (forall s: int :: 0 <= s && s < parts ==> cuts[s] < cuts[s + 1]) &&
      (forall s: int :: 0 <= s && s < parts ==>
        lc410_prefix(a, cuts[s + 1]) - lc410_prefix(a, cuts[s]) <= bound)))
}
function lc410_key(i: int, j: int, p: int) returns (int);

axiom (forall i: int, j: int, p: int :: { lc410_key(i, j, p) } lc410_key(i, j, p) == 0);

axiom (forall a: [int]int, n: int, parts: int, sub: [int]int, f: [int][int]int ::
  1 <= parts && parts <= n && lc410_prefix_complete(a, n, sub) && lc410_initialized(f) ==>
  lc410_state(a, n, parts, sub, f, 1, 1, 0));

axiom (forall a: [int]int, n: int, parts: int, sub: [int]int, f: [int][int]int,
              i: int, j: int, p: int ::
  { lc410_state(a, n, parts, sub, f, i, j, p), lc410_key(i, j, p) }
  lc410_state(a, n, parts, sub, f, i, j, p) && 1 <= i && i <= n &&
  1 <= j && j <= i && j <= parts && 0 <= p && p < i ==>
  lc410_state(a, n, parts, sub,
    f[i := f[i][j := lc410_min(f[i][j], lc410_max(f[p][j - 1], sub[i] - sub[p]))]],
    i, j, p + 1));

axiom (forall a: [int]int, n: int, parts: int, sub: [int]int, f: [int][int]int,
              i: int, j: int ::
  { lc410_state(a, n, parts, sub, f, i, j, i), lc410_key(i, j, i) }
  lc410_state(a, n, parts, sub, f, i, j, i) && j < i && j < parts ==>
  lc410_state(a, n, parts, sub, f, i, j + 1, 0));

axiom (forall a: [int]int, n: int, parts: int, sub: [int]int, f: [int][int]int,
              i: int, j: int ::
  { lc410_state(a, n, parts, sub, f, i, j, i), lc410_key(i, j, i) }
  lc410_state(a, n, parts, sub, f, i, j, i) && 1 <= i && i <= n &&
  j <= i && j <= parts && (j == i || j == parts) ==>
  lc410_row_done(a, n, parts, sub, f, i));

axiom (forall a: [int]int, n: int, parts: int, sub: [int]int, f: [int][int]int, i: int ::
  { lc410_row_done(a, n, parts, sub, f, i), lc410_key(i, 0, 0) }
  lc410_row_done(a, n, parts, sub, f, i) && 1 <= i && i < n ==>
  lc410_state(a, n, parts, sub, f, i + 1, 1, 0));

axiom (forall a: [int]int, n: int, parts: int, sub: [int]int, f: [int][int]int ::
  { lc410_row_done(a, n, parts, sub, f, n) }
  1 <= parts && parts <= n && lc410_prefix_complete(a, n, sub) &&
  lc410_row_done(a, n, parts, sub, f, n) ==>
  f[n][parts] == lc410_dp(a, n, parts) &&
  lc410_no_smaller(a, n, parts, f[n][parts]));

procedure splitArray(in_nums: [int]int, in_numsSize: int, in_k: int) returns (result: int)
  requires 1 <= in_numsSize && in_numsSize <= 1000;
  requires (forall i: int :: 0 <= i && i < in_numsSize ==> 0 <= in_nums[i] && in_nums[i] <= 1000000);
  requires 1 <= in_k && in_k <= 50 && in_k <= in_numsSize;
  ensures 0 <= result;
  ensures (exists cuts: [int]int :: cuts[0] == 0 && cuts[in_k] == in_numsSize && (forall s: int :: 0 <= s && s < in_k ==> cuts[s] < cuts[s + 1]) && (forall s: int :: 0 <= s && s < in_k ==> lc410_prefix(in_nums, cuts[s + 1]) - lc410_prefix(in_nums, cuts[s]) <= result));
  ensures (forall bound: int :: 0 <= bound && bound < result ==> !(exists cuts: [int]int :: cuts[0] == 0 && cuts[in_k] == in_numsSize && (forall s: int :: 0 <= s && s < in_k ==> cuts[s] < cuts[s + 1]) && (forall s: int :: 0 <= s && s < in_k ==> lc410_prefix(in_nums, cuts[s + 1]) - lc410_prefix(in_nums, cuts[s]) <= bound)));
{
  var f: [int][int]int;
  var sub: [int]int;
  var i: int;
  var j: int;
  var p: int;

  f := (lambda r: int :: (lambda c: int :: lc410_INF));
  sub := (lambda q: int :: 0);
  i := 0;
  while (i < in_numsSize)
    invariant 0 <= i && i <= in_numsSize;
    invariant (forall q: int :: 0 <= q && q <= i ==> sub[q] == lc410_prefix(in_nums, q));
  {
    sub[i + 1] := sub[i] + in_nums[i];
    i := i + 1;
  }
  f[0][0] := 0;
  assert lc410_prefix_complete(in_nums, in_numsSize, sub);
  assert lc410_initialized(f);
  i := 1;
  while (i <= in_numsSize)
    invariant 1 <= i && i <= in_numsSize + 1;
    invariant i <= in_numsSize ==> lc410_state(in_nums, in_numsSize, in_k, sub, f, i, 1, 0);
    invariant i == in_numsSize + 1 ==> lc410_row_done(in_nums, in_numsSize, in_k, sub, f, in_numsSize);
  {
    j := 1;
    while (j <= i && j <= in_k)
      invariant 1 <= j && j <= i + 1 && j <= in_k + 1;
      invariant j <= i && j <= in_k ==> lc410_state(in_nums, in_numsSize, in_k, sub, f, i, j, 0);
      invariant (j == i + 1 || j == in_k + 1) ==> lc410_row_done(in_nums, in_numsSize, in_k, sub, f, i);
    {
      p := 0;
      while (p < i)
        invariant 0 <= p && p <= i;
        invariant lc410_state(in_nums, in_numsSize, in_k, sub, f, i, j, p);
      {
        assert lc410_key(i, j, p) == 0;
        f[i][j] := lc410_min(f[i][j], lc410_max(f[p][j - 1], sub[i] - sub[p]));
        p := p + 1;
      }
      assert lc410_key(i, j, i) == 0;
      j := j + 1;
    }
    assert lc410_key(i, 0, 0) == 0;
    i := i + 1;
  }
  assert lc410_prefix_complete(in_nums, in_numsSize, sub);
  assert lc410_row_done(in_nums, in_numsSize, in_k, sub, f, in_numsSize);
  assert lc410_no_smaller(in_nums, in_numsSize, in_k, f[in_numsSize][in_k]);
  result := f[in_numsSize][in_k];
  assert result == lc410_dp(in_nums, in_numsSize, in_k);
}
