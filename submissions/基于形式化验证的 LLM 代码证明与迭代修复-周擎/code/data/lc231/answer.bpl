// Verify the power-of-two test.

function Pow2(k: int) returns (int);

axiom Pow2(0) == 1;

axiom (forall k: int :: 0 <= k ==> Pow2(k + 1) == 2 * Pow2(k));

axiom (forall k: int :: 0 <= k ==> 1 <= Pow2(k));
function BitAnd(x: int, y: int) returns (int);

axiom (forall x: int, y: int ::
  0 <= x && 0 <= y && (x == 0 || y == 0) ==> BitAnd(x, y) == 0);

axiom (forall x: int, y: int :: 1 <= x && 1 <= y ==>
  BitAnd(x, y) ==
    2 * BitAnd(x div 2, y div 2) + (x mod 2) * (y mod 2));

axiom (forall n: int :: 1 <= n && n <= 2147483647 ==>
  (BitAnd(n, n - 1) == 0 <==>
   (exists k: int :: 0 <= k && k <= 30 && n == Pow2(k))));

procedure isPowerOfTwo(n: int) returns (result: int)
  requires -2147483648 <= n && n <= 2147483647;
  ensures result == (if (exists k: int ::
    0 <= k && k <= 30 && n == Pow2(k)) then 1 else 0);
{
  if (n > 0 && BitAnd(n, n - 1) == 0) {
    assert (exists k: int :: 0 <= k && k <= 30 && n == Pow2(k));
    result := 1;
  } else {
    if (n > 0) {
      assert !(exists k: int :: 0 <= k && k <= 30 && n == Pow2(k));
    } else {
      assert (forall k: int :: 0 <= k && k <= 30 ==> n != Pow2(k));
    }
    result := 0;
  }
}
