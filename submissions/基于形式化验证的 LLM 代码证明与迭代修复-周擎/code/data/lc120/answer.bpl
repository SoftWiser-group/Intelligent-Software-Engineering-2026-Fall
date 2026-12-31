// Verify the minimum triangle path sum.

function ValidTrianglePath(path: [int]int, n: int)
  returns (bool) {
  1 <= n && path[0] == 0 &&
  (forall r: int :: 0 <= r && r < n ==> 0 <= path[r] && path[r] <= r) &&
  (forall r: int :: 1 <= r && r < n ==>
    path[r] == path[r - 1] || path[r] == path[r - 1] + 1)
}
function TrianglePathSum(a: [int][int]int, path: [int]int, n: int)
  returns (int);

axiom (forall a: [int][int]int, path: [int]int ::
  TrianglePathSum(a, path, 0) == 0);

axiom (forall a: [int][int]int, path: [int]int, n: int :: 0 <= n ==>
  TrianglePathSum(a, path, n + 1) ==
    TrianglePathSum(a, path, n) + a[n][path[n]]);

function TriangleDP(a: [int][int]int, r: int, c: int) returns (int);

axiom (forall a: [int][int]int :: TriangleDP(a, 0, 0) == a[0][0]);

axiom (forall a: [int][int]int, r: int :: 1 <= r ==>
  TriangleDP(a, r, 0) == TriangleDP(a, r - 1, 0) + a[r][0]);

axiom (forall a: [int][int]int, r: int :: 1 <= r ==>
  TriangleDP(a, r, r) == TriangleDP(a, r - 1, r - 1) + a[r][r]);

axiom (forall a: [int][int]int, r: int, c: int ::
  1 <= c && c < r ==>
  TriangleDP(a, r, c) ==
    (if TriangleDP(a, r - 1, c - 1) <= TriangleDP(a, r - 1, c)
     then TriangleDP(a, r - 1, c - 1)
     else TriangleDP(a, r - 1, c)) + a[r][c]);

function RowMinimum(values: [int][int]int, r: int, c: int) returns (int);

axiom (forall values: [int][int]int, r: int ::
  RowMinimum(values, r, 0) == values[r][0]);

axiom (forall values: [int][int]int, r: int, c: int :: 1 <= c ==>
  RowMinimum(values, r, c) ==
    (if RowMinimum(values, r, c - 1) <= values[r][c]
     then RowMinimum(values, r, c - 1) else values[r][c]));

function FinalTriangleRow(values: [int][int]int,
                                         a: [int][int]int, n: int)
  returns (bool) {
  (forall c: int :: 0 <= c && c < n ==>
    values[n - 1][c] == TriangleDP(a, n - 1, c))
}

axiom (forall values: [int][int]int, a: [int][int]int, n: int ::
  { FinalTriangleRow(values, a, n) }
  1 <= n && FinalTriangleRow(values, a, n) ==>
  (exists path: [int]int :: ValidTrianglePath(path, n) &&
    RowMinimum(values, n - 1, n - 1) ==
      TrianglePathSum(a, path, n)));

axiom (forall values: [int][int]int, a: [int][int]int, n: int,
              path: [int]int ::
  { FinalTriangleRow(values, a, n), ValidTrianglePath(path, n) }
  1 <= n && FinalTriangleRow(values, a, n) &&
  ValidTrianglePath(path, n) ==>
  RowMinimum(values, n - 1, n - 1) <=
    TrianglePathSum(a, path, n));

procedure minimumTotal(triangle: [int][int]int, triangleSize: int,
                       triangleColSize: [int]int) returns (result: int)
  requires 1 <= triangleSize && triangleSize <= 200;
  requires (forall r: int :: 0 <= r && r < triangleSize ==>
    triangleColSize[r] == r + 1);
  requires (forall r: int, c: int ::
    0 <= r && r < triangleSize && 0 <= c && c < triangleColSize[r] ==>
    -10000 <= triangle[r][c] && triangle[r][c] <= 10000);
  ensures (exists path: [int]int ::
    ValidTrianglePath(path, triangleSize) &&
    result == TrianglePathSum(triangle, path, triangleSize));
  ensures (forall path: [int]int :: ValidTrianglePath(path, triangleSize) ==>
    result <= TrianglePathSum(triangle, path, triangleSize));
{
  var f: [int][int]int;
  var i: int;
  var j: int;
  var ret: int;

  f := (lambda r: int :: (lambda c: int :: 0));
  f[0][0] := triangle[0][0];
  i := 1;
  while (i < triangleSize)
    invariant 1 <= i && i <= triangleSize;
    invariant (forall r: int, c: int ::
      0 <= r && r < i && 0 <= c && c <= r ==>
      f[r][c] == TriangleDP(triangle, r, c));
  {
    f[i][0] := f[i - 1][0] + triangle[i][0];
    j := 1;
    while (j < i)
      invariant 1 <= j && j <= i;
      invariant (forall r: int, c: int ::
        0 <= r && r < i && 0 <= c && c <= r ==>
        f[r][c] == TriangleDP(triangle, r, c));
      invariant (forall c: int :: 0 <= c && c < j ==>
        f[i][c] == TriangleDP(triangle, i, c));
    {
      if (f[i - 1][j - 1] <= f[i - 1][j]) {
        f[i][j] := f[i - 1][j - 1] + triangle[i][j];
      } else {
        f[i][j] := f[i - 1][j] + triangle[i][j];
      }
      j := j + 1;
    }
    f[i][i] := f[i - 1][i - 1] + triangle[i][i];
    i := i + 1;
  }
  assert FinalTriangleRow(f, triangle, triangleSize);

  ret := f[triangleSize - 1][0];
  i := 1;
  while (i < triangleSize)
    invariant 1 <= i && i <= triangleSize;
    invariant ret == RowMinimum(f, triangleSize - 1, i - 1);
  {
    if (ret <= f[triangleSize - 1][i]) {
      ret := ret;
    } else {
      ret := f[triangleSize - 1][i];
    }
    i := i + 1;
  }
  result := ret;
}
