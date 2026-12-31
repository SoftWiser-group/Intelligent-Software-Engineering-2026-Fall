// Verify the kth integer in lexicographic order.

function lc440_pow10(k: int) returns (int);

axiom lc440_pow10(0) == 1;

axiom (forall k: int :: 0 < k ==> lc440_pow10(k) == 10 * lc440_pow10(k - 1));
function lc440_digits(x: int) returns (int);

axiom (forall x: int :: 0 < x ==> 1 <= lc440_digits(x) && lc440_pow10(lc440_digits(x) - 1) <= x && x < lc440_pow10(lc440_digits(x)));
function lc440_digit(x: int, p: int) returns (int);

axiom (forall x: int, p: int :: 0 < x && 0 <= p && p < lc440_digits(x) ==> lc440_digit(x, p) == (x div lc440_pow10(lc440_digits(x) - p - 1)) mod 10);
function lc440_lex_less(x: int, y: int) returns (bool);

axiom (forall x: int, y: int :: 0 < x && 0 < y ==> (lc440_lex_less(x, y) <==> ((exists p: int :: 0 <= p && p < lc440_digits(x) && p < lc440_digits(y) && (forall q: int :: 0 <= q && q < p ==> lc440_digit(x, q) == lc440_digit(y, q)) && lc440_digit(x, p) < lc440_digit(y, p)) || (lc440_digits(x) < lc440_digits(y) && (forall q: int :: 0 <= q && q < lc440_digits(x) ==> lc440_digit(x, q) == lc440_digit(y, q))))));
function lc440_rank_before(n: int, x: int) returns (int);
function lc440_rank_definition_gate(n: int, x: int) returns (bool);

axiom (forall x: int :: lc440_rank_before(0, x) == 0);

axiom (forall n: int, x: int ::
  { lc440_rank_before(n, x), lc440_rank_definition_gate(n, x) }
  0 < n ==> lc440_rank_before(n, x) == lc440_rank_before(n - 1, x) + (if lc440_lex_less(n, x) then 1 else 0));

function lc440_min(x: int, y: int) returns (int) { if x < y then x else y }
function lc440_prefix_count(curr: int, n: int) returns (int);
function lc440_count_state(curr: int, n: int, first: int, last: int, steps: int) returns (bool);

axiom (forall curr: int, n: int :: 1 <= curr ==> lc440_count_state(curr, n, curr, curr, 0));

axiom (forall curr: int, n: int, first: int, last: int, steps: int ::
  lc440_count_state(curr, n, first, last, steps) && first <= n ==>
  lc440_count_state(curr, n, first * 10, last * 10 + 9,
    steps + lc440_min(last, n) - first + 1));

axiom (forall curr: int, n: int, first: int, last: int, steps: int ::
  lc440_count_state(curr, n, first, last, steps) && n < first ==>
  steps == lc440_prefix_count(curr, n));

function lc440_cursor(n: int, requested: int, curr: int, remaining: int) returns (bool);
function lc440_key(curr: int, remaining: int) returns (int);

axiom (forall curr: int, remaining: int :: { lc440_key(curr, remaining) } lc440_key(curr, remaining) == 0);

axiom (forall n: int, requested: int :: 1 <= requested && requested <= n ==>
  lc440_cursor(n, requested, 1, requested - 1));

axiom (forall n: int, requested: int, remaining: int ::
  { lc440_cursor(n, requested, 1, remaining) }
  1 <= requested && requested <= n && remaining == requested - 1 ==>
  lc440_cursor(n, requested, 1, remaining));

axiom (forall n: int, requested: int, curr: int, remaining: int ::
  { lc440_cursor(n, requested, curr, remaining), lc440_key(curr, remaining) }
  lc440_cursor(n, requested, curr, remaining) && 0 < remaining &&
  lc440_prefix_count(curr, n) <= remaining ==>
  lc440_cursor(n, requested, curr + 1, remaining - lc440_prefix_count(curr, n)));

axiom (forall n: int, requested: int, curr: int, remaining: int ::
  { lc440_cursor(n, requested, curr, remaining), lc440_key(curr, remaining) }
  lc440_cursor(n, requested, curr, remaining) && 0 < remaining &&
  remaining < lc440_prefix_count(curr, n) ==>
  lc440_cursor(n, requested, curr * 10, remaining - 1));

axiom (forall n: int, requested: int, curr: int ::
  1 <= requested && requested <= n && lc440_cursor(n, requested, curr, 0) ==>
  1 <= curr && curr <= n && lc440_rank_before(n, curr) == requested - 1);

procedure getSteps(curr: int, n: int) returns (steps: int)
  requires 1 <= curr;
  requires 1 <= n && n <= 1000000000;
  ensures steps == lc440_prefix_count(curr, n);
{
  var first: int;
  var last: int;
  steps := 0;
  first := curr;
  last := curr;
  while (first <= n)
    invariant lc440_count_state(curr, n, first, last, steps);
    invariant 1 <= first;
    invariant first <= last;
  {
    steps := steps + lc440_min(last, n) - first + 1;
    first := first * 10;
    last := last * 10 + 9;
  }
}

procedure findKthNumber(in_n: int, in_k: int) returns (result: int)
  requires 1 <= in_k && in_k <= in_n && in_n <= 1000000000;
  ensures 1 <= result && result <= in_n;
  ensures lc440_rank_before(in_n, result) == in_k - 1;
{
  var curr: int;
  var k: int;
  var steps: int;
  curr := 1;
  k := in_k;
  k := k - 1;
  assert lc440_cursor(in_n, in_k, curr, k);
  while (k > 0)
    invariant 0 <= k;
    invariant lc440_cursor(in_n, in_k, curr, k);
    invariant 1 <= curr;
  {
    assert lc440_key(curr, k) == 0;
    call steps := getSteps(curr, in_n);
    if (steps <= k) {
      k := k - steps;
      curr := curr + 1;
    } else {
      curr := curr * 10;
      k := k - 1;
    }
  }
  result := curr;
}
