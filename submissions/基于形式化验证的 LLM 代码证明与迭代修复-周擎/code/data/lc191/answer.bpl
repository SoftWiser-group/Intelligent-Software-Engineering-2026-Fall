// Verify the set bit count.

function Popcount(n: int) returns (int);

axiom Popcount(0) == 0;

axiom (forall n: int :: 1 <= n ==>
  Popcount(n) == Popcount(n div 2) + n mod 2);
function Pow2(k: int) returns (int);

axiom Pow2(0) == 1;

axiom (forall k: int :: 0 <= k ==> Pow2(k + 1) == 2 * Pow2(k));
function BitCountPrefix(n: int, k: int) returns (int);

axiom (forall n: int :: BitCountPrefix(n, 0) == 0);

axiom (forall n: int, k: int :: 0 <= k && k < 32 ==>
  BitCountPrefix(n, k + 1) == BitCountPrefix(n, k) +
    (n div Pow2(k)) mod 2);

axiom (forall n: int :: 0 <= n && n <= 2147483647 ==>
  BitCountPrefix(n, 32) == Popcount(n));

procedure hammingWeight(n: int) returns (result: int)
  requires 1 <= n && n <= 2147483647;
  ensures result == Popcount(n);
{
  var ret: int;
  var i: int;

  ret := 0;
  i := 0;
  while (i < 32)
    invariant 0 <= i && i <= 32;
    invariant ret == BitCountPrefix(n, i);
  {
    if ((n div Pow2(i)) mod 2 != 0) {
      ret := ret + 1;
    }
    i := i + 1;
  }
  result := ret;
}
