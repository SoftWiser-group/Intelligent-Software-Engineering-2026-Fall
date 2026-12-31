// Verify the lexicographic order of integers.

function lc386_pow10(k: int) returns (int);

axiom lc386_pow10(0) == 1;

axiom (forall k: int :: 0 < k ==> lc386_pow10(k) == 10 * lc386_pow10(k - 1));
function lc386_digits(x: int) returns (int);

axiom (forall x: int :: 0 < x ==> 1 <= lc386_digits(x) && lc386_pow10(lc386_digits(x) - 1) <= x && x < lc386_pow10(lc386_digits(x)));
function lc386_digit(x: int, p: int) returns (int);

axiom (forall x: int, p: int :: 0 < x && 0 <= p && p < lc386_digits(x) ==> lc386_digit(x, p) == (x div lc386_pow10(lc386_digits(x) - p - 1)) mod 10);
function lc386_lex_less(x: int, y: int) returns (bool);

axiom (forall x: int, y: int :: 0 < x && 0 < y ==> (lc386_lex_less(x, y) <==> ((exists p: int :: 0 <= p && p < lc386_digits(x) && p < lc386_digits(y) && (forall q: int :: 0 <= q && q < p ==> lc386_digit(x, q) == lc386_digit(y, q)) && lc386_digit(x, p) < lc386_digit(y, p)) || (lc386_digits(x) < lc386_digits(y) && (forall q: int :: 0 <= q && q < lc386_digits(x) ==> lc386_digit(x, q) == lc386_digit(y, q))))));

function lc386_next(n: int, x: int) returns (int);
function lc386_at(n: int, i: int) returns (int);

axiom (forall n: int :: { lc386_at(n, 0) } 1 <= n ==> lc386_at(n, 0) == 1);

axiom (forall n: int, i: int :: 1 <= n && 0 <= i && i < n ==> lc386_at(n, i + 1) == lc386_next(n, lc386_at(n, i)));

axiom (forall n: int, x: int :: { lc386_next(n, x) } 1 <= x && x <= n && x * 10 <= n ==> lc386_next(n, x) == x * 10);

function lc386_trim_state(n: int, start: int, current: int) returns (bool);

axiom (forall n: int, x: int :: { lc386_trim_state(n, x, x) } 1 <= x && x <= n ==> lc386_trim_state(n, x, x));

axiom (forall n: int, start: int, current: int ::
  lc386_trim_state(n, start, current) && 0 < current && (current mod 10 == 9 || current + 1 > n) ==>
  lc386_trim_state(n, start, current div 10));

axiom (forall n: int, start: int, current: int ::
  1 <= start && start <= n && start * 10 > n && lc386_trim_state(n, start, current) &&
  !(current mod 10 == 9 || current + 1 > n) ==> lc386_next(n, start) == current + 1);

axiom (forall n: int, start: int, current: int ::
  { lc386_trim_state(n, start, current) }
  1 <= start && start <= n && lc386_trim_state(n, start, current) ==> 0 <= current && current <= n);

axiom (forall n: int, i: int :: { lc386_at(n, i) } 1 <= n && 0 <= i && i < n ==>
  1 <= lc386_at(n, i) && lc386_at(n, i) <= n);

axiom (forall n: int, i: int, j: int :: { lc386_lex_less(lc386_at(n, i), lc386_at(n, j)) }
  1 <= n && 0 <= i && i < j && j < n ==>
  lc386_at(n, i) != lc386_at(n, j) && lc386_lex_less(lc386_at(n, i), lc386_at(n, j)));

procedure lexicalOrder(in_n: int) returns (result: [int]int, returnSize: [int]int)
  requires 1 <= in_n && in_n <= 50000;
  ensures returnSize[0] == in_n;
  ensures (forall i: int :: 0 <= i && i < in_n ==> 1 <= result[i] && result[i] <= in_n);
  ensures (forall i: int, j: int :: 0 <= i && i < j && j < in_n ==> result[i] != result[j] && lc386_lex_less(result[i], result[j]));
{
  var number: int;
  var start: int;
  var i: int;
  number := 1;
  i := 0;
  while (i < in_n)
    invariant 0 <= i && i <= in_n;
    invariant number == lc386_at(in_n, i);
    invariant (forall p: int :: 0 <= p && p < i ==> result[p] == lc386_at(in_n, p));
  {
    result[i] := number;
    start := number;
    assert 1 <= start && start <= in_n;
    if (number * 10 <= in_n) {
      number := number * 10;
      assert number == lc386_next(in_n, start);
    } else {
      assert lc386_trim_state(in_n, start, number);
      while (number mod 10 == 9 || number + 1 > in_n)
        invariant 0 <= number && number <= in_n;
        invariant lc386_trim_state(in_n, start, number);
      {
        number := number div 10;
      }
      number := number + 1;
      assert number == lc386_next(in_n, start);
    }
    assert number == lc386_next(in_n, start);
    i := i + 1;
  }
  returnSize[0] := in_n;
}
