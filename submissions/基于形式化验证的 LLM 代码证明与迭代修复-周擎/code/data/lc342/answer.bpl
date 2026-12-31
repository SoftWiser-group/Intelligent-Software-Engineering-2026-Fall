// Verify the power-of-four test.

function Pow4(k: int) returns (int);

axiom Pow4(0) == 1;

axiom (forall k: int :: 0 < k ==> Pow4(k) == 4 * Pow4(k - 1));
function BitAnd(x: int, y: int) returns (int);

axiom (forall x: int, y: int ::
  0 <= x && 0 <= y && (x == 0 || y == 0) ==> BitAnd(x, y) == 0);

axiom (forall x: int, y: int :: 1 <= x && 1 <= y ==>
  BitAnd(x, y) ==
    2 * BitAnd(x div 2, y div 2) + (x mod 2) * (y mod 2));

axiom (forall n: int :: 1 <= n && n <= 2147483647 ==>
  (BitAnd(n, n - 1) == 0 && BitAnd(n, 2863311530) == 0 <==>
   (exists k: int :: 0 <= k && k <= 15 && n == Pow4(k))));

axiom (forall k: int :: 0 <= k ==> 1 <= Pow4(k));

procedure isPowerOfFour(n: int) returns (result: int)
  requires -2147483648 <= n && n <= 2147483647;
  ensures result == 0 || result == 1;
  ensures (result == 1) <==>
    (exists k: int :: 0 <= k && k <= 15 && n == Pow4(k));
{
  if (n > 0 && BitAnd(n, n - 1) == 0 &&
      BitAnd(n, 2863311530) == 0) {
    result := 1;
  } else {
    result := 0;
  }
}
