// Verify the count of numbers with distinct digits.

function lc357_falling(n: int, k: int) returns (int);

axiom (forall n: int :: lc357_falling(n, 0) == 1);

axiom (forall n: int, k: int :: 0 < k ==> lc357_falling(n, k) == lc357_falling(n, k - 1) * (n - k + 1));
function lc357_count(k: int) returns (int);

axiom lc357_count(0) == 1;

axiom lc357_count(1) == 10;

axiom (forall k: int :: 2 <= k && k <= 10 ==> lc357_count(k) == lc357_count(k - 1) + 9 * lc357_falling(9, k - 1));

procedure countNumbersWithUniqueDigits(in_n: int) returns (result: int)
  requires 0 <= in_n && in_n <= 8;
  ensures result == lc357_count(in_n);
{
  var ans: int;
  var cur: int;
  var i: int;
  if (in_n == 0) {
    result := 1;
    return;
  }
  if (in_n == 1) {
    result := 10;
    return;
  }
  ans := 10;
  cur := 9;
  i := 0;
  while (i < in_n - 1)
    invariant 0 <= i && i <= in_n - 1;
    invariant ans == lc357_count(i + 1);
    invariant cur == 9 * lc357_falling(9, i);
  {
    cur := cur * (9 - i);
    ans := ans + cur;
    i := i + 1;
  }
  result := ans;
}
