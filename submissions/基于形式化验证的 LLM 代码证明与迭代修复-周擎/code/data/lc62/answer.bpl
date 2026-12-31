// Verify the grid path count.

function UniquePathCount(m: int, n: int) returns (int);

axiom (forall m: int :: 1 <= m ==> UniquePathCount(m, 1) == 1);

axiom (forall n: int :: 1 <= n ==> UniquePathCount(1, n) == 1);

axiom (forall m: int, n: int :: 2 <= m && 2 <= n ==>
  UniquePathCount(m, n) ==
    UniquePathCount(m - 1, n) + UniquePathCount(m, n - 1));

procedure uniquePaths(m: int, n: int) returns (result: int)
  requires 1 <= m && m <= 100 && 1 <= n && n <= 100;
  requires UniquePathCount(m, n) <= 2000000000;
  ensures result == UniquePathCount(m, n);
{
  var f: [int][int]int;
  var i: int;
  var j: int;

  i := 0;
  while (i < m)
    invariant 0 <= i && i <= m;
    invariant (forall r: int :: 0 <= r && r < i ==> f[r][0] == 1);
  {
    f[i][0] := 1;
    i := i + 1;
  }

  j := 0;
  while (j < n)
    invariant 0 <= j && j <= n;
    invariant (forall r: int :: 0 <= r && r < m ==> f[r][0] == 1);
    invariant (forall c: int :: 0 <= c && c < j ==> f[0][c] == 1);
  {
    f[0][j] := 1;
    j := j + 1;
  }

  i := 1;
  while (i < m)
    invariant 1 <= i && i <= m;
    invariant (forall r: int :: 0 <= r && r < m ==> f[r][0] == 1);
    invariant (forall r: int, c: int ::
      0 <= r && r < i && 0 <= c && c < n ==>
      f[r][c] == UniquePathCount(r + 1, c + 1));
  {
    j := 1;
    while (j < n)
      invariant 1 <= j && j <= n;
      invariant (forall r: int :: 0 <= r && r < m ==> f[r][0] == 1);
      invariant (forall r: int, c: int ::
        0 <= r && r < i && 0 <= c && c < n ==>
        f[r][c] == UniquePathCount(r + 1, c + 1));
      invariant (forall c: int :: 0 <= c && c < j ==>
        f[i][c] == UniquePathCount(i + 1, c + 1));
    {
      f[i][j] := f[i - 1][j] + f[i][j - 1];
      j := j + 1;
    }
    i := i + 1;
  }

  result := f[m - 1][n - 1];
}
