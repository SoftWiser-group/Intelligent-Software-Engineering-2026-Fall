// Verify the spiral matrix layout.

function {:inline true} DirRow(d: int) returns (int) {
  if d == 1 then 1 else if d == 3 then -1 else 0
}
function {:inline true} DirCol(d: int) returns (int) {
  if d == 0 then 1 else if d == 2 then -1 else 0
}
function {:inline true} DirectionTable(dirs: [int][int]int) returns (bool) {
  dirs[0][0] == 0 && dirs[0][1] == 1 &&
  dirs[1][0] == 1 && dirs[1][1] == 0 &&
  dirs[2][0] == 0 && dirs[2][1] == -1 &&
  dirs[3][0] == -1 && dirs[3][1] == 0
}
function {:inline true} ZeroSquare(m: [int][int]int, n: int) returns (bool) {
  (forall r: int, c: int :: 0 <= r && r < n && 0 <= c && c < n ==>
    m[r][c] == 0)
}
function SpiralClosed(m: [int][int]int, n: int) returns (bool) {
  (forall r: int, c: int :: 0 <= r && r < n && 0 <= c && c < n ==>
    (exists l: int ::
      0 <= l && l <= r && l <= c && l <= n - 1 - r &&
      l <= n - 1 - c &&
      (l == r || l == c || l == n - 1 - r || l == n - 1 - c) &&
      m[r][c] == 4 * l * (n - l) + 1 +
        (if r == l then c - l
         else if c == n - 1 - l
           then (n - 2 * l - 1) + (r - l)
         else if r == n - 1 - l
           then 2 * (n - 2 * l - 1) + (n - 1 - l - c)
         else 3 * (n - 2 * l - 1) + (n - 1 - l - r))))
}

function SpiralState(m: [int][int]int, n: int, next: int,
                     r: int, c: int, d: int) returns (bool);

axiom (forall m: [int][int]int, n: int ::
  { SpiralState(m, n, 1, 0, 0, 0) }
  1 <= n && ZeroSquare(m, n) ==>
  SpiralState(m, n, 1, 0, 0, 0));

axiom (forall m: [int][int]int, n: int, next: int,
              r: int, c: int, d: int ::
  { SpiralState(m, n, next, r, c, d) }
  SpiralState(m, n, next, r, c, d) &&
  1 <= next && next <= n * n ==>
  0 <= r && r < n && 0 <= c && c < n && 0 <= d && d < 4);

axiom (forall m: [int][int]int, n: int, next: int,
              r: int, c: int, d: int ::
  { SpiralState(m, n, next, r, c, d) }
  SpiralState(m, n, next, r, c, d) &&
  1 <= next && next < n * n &&
  0 <= r + DirRow(d) && r + DirRow(d) < n &&
  0 <= c + DirCol(d) && c + DirCol(d) < n &&
  m[r := m[r][c := next]][r + DirRow(d)][c + DirCol(d)] == 0 ==>
  SpiralState(m[r := m[r][c := next]], n, next + 1,
              r + DirRow(d), c + DirCol(d), d));

axiom (forall m: [int][int]int, n: int, next: int,
              r: int, c: int, d: int ::
  { SpiralState(m, n, next, r, c, d) }
  SpiralState(m, n, next, r, c, d) &&
  1 <= next && next < n * n &&
  (r + DirRow(d) < 0 || n <= r + DirRow(d) ||
   c + DirCol(d) < 0 || n <= c + DirCol(d) ||
   m[r := m[r][c := next]][r + DirRow(d)][c + DirCol(d)] != 0) ==>
  SpiralState(m[r := m[r][c := next]], n, next + 1,
              r + DirRow((d + 1) mod 4),
              c + DirCol((d + 1) mod 4),
              (d + 1) mod 4));

axiom (forall m: [int][int]int, n: int, r: int, c: int, d: int ::
  { SpiralState(m, n, n * n, r, c, d) }
  1 <= n && SpiralState(m, n, n * n, r, c, d) ==>
  SpiralClosed(m[r := m[r][c := n * n]], n));

procedure generateMatrix(n: int, inReturnSize: [int]int,
                         inReturnColumnSizes: [int][int]int)
  returns (result: [int][int]int, returnSize: [int]int,
           returnColumnSizes: [int][int]int)
  requires 1 <= n && n <= 20;
  ensures returnSize[0] == n;
  ensures (forall r: int :: 0 <= r && r < n ==>
    returnColumnSizes[0][r] == n);
  ensures SpiralClosed(result, n);
{
  var maxNum: int;
  var curNum: int;
  var matrix: [int][int]int;
  var i: int;
  var row: int;
  var column: int;
  var directions: [int][int]int;
  var directionIndex: int;
  var nextRow: int;
  var nextColumn: int;

  maxNum := n * n;
  curNum := 1;
  returnSize := inReturnSize;
  returnSize[0] := n;
  returnColumnSizes := inReturnColumnSizes;

  i := 0;
  while (i < n)
    invariant 0 <= i && i <= n;
    invariant (forall r: int, c: int ::
      0 <= r && r < i && 0 <= c && c < n ==> matrix[r][c] == 0);
    invariant (forall r: int :: 0 <= r && r < i ==>
      returnColumnSizes[0][r] == n);
  {
    matrix[i] := (lambda c: int :: 0);
    returnColumnSizes[0][i] := n;
    i := i + 1;
  }
  assert ZeroSquare(matrix, n);

  row := 0;
  column := 0;
  directions[0][0] := 0;
  directions[0][1] := 1;
  directions[1][0] := 1;
  directions[1][1] := 0;
  directions[2][0] := 0;
  directions[2][1] := -1;
  directions[3][0] := -1;
  directions[3][1] := 0;
  assert DirectionTable(directions);
  directionIndex := 0;
  assert SpiralState(matrix, n, 1, 0, 0, 0);

  while (curNum <= maxNum)
    invariant maxNum == n * n;
    invariant 1 <= curNum && curNum <= maxNum + 1;
    invariant DirectionTable(directions);
    invariant curNum <= maxNum ==>
      SpiralState(matrix, n, curNum, row, column, directionIndex);
    invariant curNum == maxNum + 1 ==> SpiralClosed(matrix, n);
    invariant curNum <= maxNum ==>
      0 <= row && row < n && 0 <= column && column < n &&
      0 <= directionIndex && directionIndex < 4;
  {
    matrix[row][column] := curNum;
    curNum := curNum + 1;

    nextRow := row + directions[directionIndex][0];
    nextColumn := column + directions[directionIndex][1];
    assert nextRow == row + DirRow(directionIndex);
    assert nextColumn == column + DirCol(directionIndex);
    if (nextRow < 0 || nextRow >= n ||
        nextColumn < 0 || nextColumn >= n ||
        matrix[nextRow][nextColumn] != 0) {
      directionIndex := (directionIndex + 1) mod 4;
    }
    row := row + directions[directionIndex][0];
    column := column + directions[directionIndex][1];
  }

  result := matrix;
}
