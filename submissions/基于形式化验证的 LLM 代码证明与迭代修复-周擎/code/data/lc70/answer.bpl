// Verify the stair climbing count.

function ways(n: int) returns (int);

axiom ways(1) == 1;

axiom ways(2) == 2;

axiom (forall k: int :: 3 <= k ==>
  ways(k) == ways(k - 1) + ways(k - 2));

procedure climbStairs(n: int) returns (result: int)
  requires 1 <= n && n <= 45;
  ensures result == ways(n);
{
  var p: int;
  var q: int;
  var r: int;
  var i: int;

  p := 0;
  q := 0;
  r := 1;
  i := 1;
  while (i <= n)
    invariant 1 <= i && i <= n + 1;
    invariant i == 1 ==> p == 0 && q == 0 && r == 1;
    invariant i == 2 ==> p == 0 && q == 1 && r == 1;
    invariant i == 3 ==> p == 1 && q == 1 && r == 2;
    invariant i >= 4 ==>
      p == ways(i - 3) && q == ways(i - 2) && r == ways(i - 1);
  {
    p := q;
    q := r;
    r := p + q;
    i := i + 1;
  }
  result := r;
}
