// Verify the sum-of-two-squares test.

function IntegralSqrt(x: int) returns (bool);

axiom (forall x: int :: 0 <= x ==> (IntegralSqrt(x) <==> (exists b: int :: 0 <= b && b*b == x)));

axiom (forall c: int, next: int :: 0 <= c && 0 <= next && next*next > c &&
  (forall a: int :: 0 <= a && a < next ==> !IntegralSqrt(c-a*a)) ==>
  !(exists a: int, b: int :: 0 <= a && 0 <= b && a*a+b*b==c));
procedure judgeSquareSum(c: int) returns (result: int)
  requires 0 <= c && c <= 2147483647;
  ensures result == (if (exists a: int, b: int :: 0 <= a && 0 <= b && a*a+b*b==c) then 1 else 0);
{
  var a: int;
  a := 0;
  while (a*a <= c)
    invariant 0 <= a;
    invariant (forall x: int :: 0 <= x && x < a ==> !IntegralSqrt(c-x*x));
  {
    if (IntegralSqrt(c-a*a)) { result := 1; return; }
    a := a + 1;
  }
  result := 0;
}
