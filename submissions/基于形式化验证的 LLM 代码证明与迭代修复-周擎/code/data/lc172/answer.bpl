// Verify the trailing zero count of a factorial.

function TrailingZeroCount(n: int) returns (int);

axiom (forall n: int :: 0 <= n && n < 5 ==> TrailingZeroCount(n) == 0);

axiom (forall n: int :: 5 <= n ==>
  TrailingZeroCount(n) == n div 5 + TrailingZeroCount(n div 5));

function FiveExponent(x: int) returns (int);

axiom (forall x: int :: 0 < x && x mod 5 != 0 ==> FiveExponent(x) == 0);

axiom (forall x: int :: 0 < x && x mod 5 == 0 ==>
  FiveExponent(x) == 1 + FiveExponent(x div 5));

function FiveSumBefore(next: int) returns (int);

axiom FiveSumBefore(5) == 0;

axiom (forall next: int :: 5 <= next && next mod 5 == 0 ==>
  FiveSumBefore(next + 5) ==
    FiveSumBefore(next) + FiveExponent(next));

axiom (forall n: int, next: int ::
  0 <= n && 5 <= next && next mod 5 == 0 &&
  n < next && next <= n + 5 ==>
  FiveSumBefore(next) == TrailingZeroCount(n));

procedure trailingZeroes(n: int) returns (result: int)
  requires 0 <= n && n <= 10000;
  ensures result == TrailingZeroCount(n);
{
  var ans: int;
  var i: int;
  var x: int;
  var before: int;

  ans := 0;
  i := 5;
  while (i <= n)
    invariant 5 <= i && i <= n + 5;
    invariant i mod 5 == 0;
    invariant ans == FiveSumBefore(i);
    invariant 0 <= ans;
  {
    x := i;
    before := ans;
    while (x mod 5 == 0)
      invariant 0 < x && x <= i;
      invariant ans >= before;
      invariant ans + FiveExponent(x) ==
        before + FiveExponent(i);
    {
      ans := ans + 1;
      x := x div 5;
    }
    assert ans == before + FiveExponent(i);
    i := i + 5;
  }
  result := ans;
}
