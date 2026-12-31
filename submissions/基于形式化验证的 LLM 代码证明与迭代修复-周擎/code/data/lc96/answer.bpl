// Verify the number of binary search tree shapes.

function Catalan(n: int) returns (int);
function CatalanSum(n: int, k: int) returns (int);

axiom Catalan(0) == 1;

axiom (forall n: int :: 1 <= n ==> Catalan(n) == CatalanSum(n, n));

axiom (forall n: int :: 1 <= n ==> CatalanSum(n, 0) == 0);

axiom (forall n: int, k: int :: 1 <= n && 0 <= k && k < n ==>
  CatalanSum(n, k + 1) ==
    CatalanSum(n, k) + Catalan(k) * Catalan(n - 1 - k));

procedure numTrees(n: int) returns (result: int)
  requires 1 <= n && n <= 19;
  ensures result == Catalan(n);
{
  var G: [int]int;
  var i: int;
  var j: int;

  G := (lambda k: int :: 0);
  G[0] := 1;
  G[1] := 1;
  assert CatalanSum(1, 0) == 0;
  assert CatalanSum(1, 1) == CatalanSum(1, 0) + Catalan(0) * Catalan(0);
  assert Catalan(1) == CatalanSum(1, 1);
  assert Catalan(1) == 1;

  i := 2;
  while (i <= n)
    invariant 2 <= i && i <= n + 1;
    invariant (forall k: int :: 0 <= k && k < i ==> G[k] == Catalan(k));
    invariant (forall k: int :: i <= k && k <= n ==> G[k] == 0);
  {
    j := 1;
    while (j <= i)
      invariant 1 <= j && j <= i + 1;
      invariant G[i] == CatalanSum(i, j - 1);
      invariant (forall k: int :: 0 <= k && k < i ==> G[k] == Catalan(k));
      invariant (forall k: int :: i < k && k <= n ==> G[k] == 0);
    {
      G[i] := G[i] + G[j - 1] * G[i - j];
      j := j + 1;
    }
    i := i + 1;
  }
  result := G[n];
}
