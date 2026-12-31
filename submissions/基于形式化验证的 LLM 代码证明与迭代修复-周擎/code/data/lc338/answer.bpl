// Verify set bit counts from zero to n.

function Popcount(x: int) returns (int);

axiom Popcount(0) == 0;

axiom (forall x: int :: 0 < x ==>
  Popcount(x) == Popcount(x div 2) + x mod 2);
function BitAnd(x: int, y: int) returns (int);

axiom (forall x: int, y: int ::
  0 <= x && 0 <= y && (x == 0 || y == 0) ==> BitAnd(x, y) == 0);

axiom (forall x: int, y: int :: 1 <= x && 1 <= y ==>
  BitAnd(x, y) ==
    2 * BitAnd(x div 2, y div 2) + (x mod 2) * (y mod 2));

axiom (forall x: int :: 0 < x ==>
  0 <= BitAnd(x, x - 1) &&
  Popcount(BitAnd(x, x - 1)) + 1 == Popcount(x));

procedure countOnes(input: int) returns (ones: int)
  requires 0 <= input;
  ensures ones == Popcount(input);
{
  var x: int;

  x := input;
  ones := 0;
  while (x > 0)
    invariant 0 <= x;
    invariant ones + Popcount(x) == Popcount(input);
  {
    x := BitAnd(x, x - 1);
    ones := ones + 1;
  }
}

procedure countBits(n: int, inReturnSize: [int]int)
  returns (result: [int]int, returnSize: [int]int)
  requires 0 <= n && n <= 100000;
  ensures returnSize[0] == n + 1;
  ensures (forall i: int :: 0 <= i && i <= n ==> result[i] == Popcount(i));
{
  var i: int;
  var count: int;

  returnSize := inReturnSize;
  returnSize[0] := n + 1;
  i := 0;
  while (i <= n)
    invariant 0 <= i && i <= n + 1;
    invariant (forall j: int :: 0 <= j && j < i ==>
      result[j] == Popcount(j));
  {
    call count := countOnes(i);
    result[i] := count;
    i := i + 1;
  }
}
