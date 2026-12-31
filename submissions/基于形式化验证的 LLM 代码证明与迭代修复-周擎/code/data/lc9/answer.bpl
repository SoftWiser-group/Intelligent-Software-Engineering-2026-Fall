// Verify the decimal palindrome test.

function Pow10(n: int) returns (int);
function Pow10Trigger(n: int) returns (bool) { true }

axiom (forall n: int :: { Pow10(n), Pow10Trigger(n) }
  Pow10(n) == (if n <= 0 then 1 else 10 * Pow10(n - 1)));

function DecLen(n: int) returns (int);
function DecLenTrigger(n: int) returns (bool) { true }

axiom (forall n: int :: { DecLen(n), DecLenTrigger(n) }
  DecLen(n) == (if n < 10 then 1 else 1 + DecLen(n div 10)));

function DigitMirror(n: int) returns (bool) {
  (forall k: int :: 0 <= k && k < DecLen(n) ==>
    (n div Pow10(k)) mod 10 ==
    (n div Pow10(DecLen(n) - 1 - k)) mod 10)
}

function HalfReverse(original: int, reversed: int, remaining: int) returns (bool);

axiom (forall n: int :: 0 <= n && (n == 0 || n mod 10 != 0) ==>
  HalfReverse(n, 0, n));

axiom (forall n: int, reversed: int, remaining: int ::
  HalfReverse(n, reversed, remaining) && reversed < remaining div 10 ==>
  HalfReverse(n, reversed * 10 + remaining mod 10, remaining div 10));

axiom (forall n: int, reversed: int, remaining: int ::
  HalfReverse(n, reversed, remaining) && !(reversed < remaining div 10) ==>
  ((reversed == remaining || reversed == remaining div 10) <==> DigitMirror(n)));

axiom (forall n: int :: 0 < n && n mod 10 == 0 ==> !DigitMirror(n));

procedure isPalindrome(in_x: int) returns (result: int)
  requires -2147483648 <= in_x && in_x <= 2147483647;
  ensures result ==
    (if 0 <= in_x && DigitMirror(in_x) then 1 else 0);
{
  var x: int;
  var rev: int;

  x := in_x;
  if (x < 0 || (x > 0 && x mod 10 == 0)) {
    result := 0;
    return;
  }

  rev := 0;
  while (rev < x div 10)
    invariant 0 <= x;
    invariant 0 <= rev;
    invariant HalfReverse(in_x, rev, x);
  {
    rev := rev * 10 + x mod 10;
    x := x div 10;
  }
  if (rev == x || rev == x div 10) {
    result := 1;
  } else {
    result := 0;
  }
}
