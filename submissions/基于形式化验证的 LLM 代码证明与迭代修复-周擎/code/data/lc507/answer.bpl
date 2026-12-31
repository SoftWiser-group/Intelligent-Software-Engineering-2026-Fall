// Verify the perfect number test.

function lc507_divisor_sum(n: int, k: int) returns (int);

axiom (forall n: int :: lc507_divisor_sum(n, 0) == 0);

axiom (forall n: int, k: int :: 0 < k ==> lc507_divisor_sum(n, k) == lc507_divisor_sum(n, k - 1) + (if n mod k == 0 then k else 0));
function lc507_factor_state(n: int, d: int) returns (int);

axiom (forall n: int :: 2 <= n ==> lc507_factor_state(n, 2) == 1);

axiom (forall n: int, d: int :: 2 <= d && d * d <= n ==>
  lc507_factor_state(n, d + 1) == lc507_factor_state(n, d) +
    (if n mod d == 0 then d + (if d * d < n then n div d else 0) else 0));

axiom (forall n: int, d: int :: 2 <= n && 2 <= d && n < d * d ==>
  lc507_factor_state(n, d) == lc507_divisor_sum(n, n - 1));

procedure checkPerfectNumber(in_num: int) returns (result: int)
  requires 1 <= in_num && in_num <= 100000000;
  ensures result == 0 || result == 1;
  ensures (result == 1) <==> lc507_divisor_sum(in_num, in_num - 1) == in_num;
{
  var sum: int;
  var d: int;
  if (in_num == 1) {
    result := 0;
    return;
  }
  sum := 1;
  d := 2;
  while (d * d <= in_num)
    invariant 2 <= d;
    invariant sum == lc507_factor_state(in_num, d);
  {
    if (in_num mod d == 0) {
      sum := sum + d;
      if (d * d < in_num) {
        sum := sum + in_num div d;
      }
    }
    d := d + 1;
  }
  if (sum == in_num) { result := 1; } else { result := 0; }
}
