// Verify clockwise spiral traversal.

function SpiralOuterLen(top: int, bottom: int, left: int, right: int)
  returns (int);

axiom (forall top: int, bottom: int, left: int, right: int ::
  SpiralOuterLen(top, bottom, left, right) ==
    (if top > bottom || left > right then 0
     else if top == bottom then right - left + 1
     else if left == right then bottom - top + 1
     else 2 * (right - left + 1) + 2 * (bottom - top + 1) - 4));

function SpiralValue(a: [int][int]int, top: int, bottom: int,
                     left: int, right: int, k: int) returns (int);

axiom (forall a: [int][int]int, top: int, bottom: int,
               left: int, right: int, k: int ::
  top <= bottom && left <= right &&
  0 <= k && k < (bottom - top + 1) * (right - left + 1) ==>
  SpiralValue(a, top, bottom, left, right, k) ==
    (if k < right - left + 1 then a[top][left + k]
     else if k < (right - left + 1) + (bottom - top)
       then a[top + 1 + k - (right - left + 1)][right]
     else if top < bottom &&
             k < (right - left + 1) + (bottom - top) + (right - left)
       then a[bottom][right - 1 -
            (k - ((right - left + 1) + (bottom - top)))]
     else if left < right && k < SpiralOuterLen(top, bottom, left, right)
       then a[bottom - 1 -
            (k - ((right - left + 1) + (bottom - top) + (right - left)))][left]
     else SpiralValue(a, top + 1, bottom - 1, left + 1, right - 1,
                      k - SpiralOuterLen(top, bottom, left, right))));

function DeltaRow(direction: int) returns (int) {
  if direction == 0 then 0 else if direction == 1 then 1
  else if direction == 2 then 0 else -1
}
function DeltaColumn(direction: int) returns (int) {
  if direction == 0 then 1 else if direction == 1 then 0
  else if direction == 2 then -1 else 0
}
function PathRow(rows: int, columns: int, k: int) returns (int);
function PathColumn(rows: int, columns: int, k: int) returns (int);
function PathDirection(rows: int, columns: int, k: int) returns (int);
function PathSeen(rows: int, columns: int, k: int, row: int, column: int)
  returns (bool);
function PathBlocked(rows: int, columns: int, k: int) returns (bool) {
  PathRow(rows, columns, k) + DeltaRow(PathDirection(rows, columns, k)) < 0 ||
  PathRow(rows, columns, k) + DeltaRow(PathDirection(rows, columns, k)) >= rows ||
  PathColumn(rows, columns, k) + DeltaColumn(PathDirection(rows, columns, k)) < 0 ||
  PathColumn(rows, columns, k) + DeltaColumn(PathDirection(rows, columns, k)) >= columns ||
  PathSeen(rows, columns, k + 1,
    PathRow(rows, columns, k) + DeltaRow(PathDirection(rows, columns, k)),
    PathColumn(rows, columns, k) + DeltaColumn(PathDirection(rows, columns, k)))
}

axiom (forall rows: int, columns: int :: rows > 0 && columns > 0 ==>
  PathRow(rows, columns, 0) == 0 &&
  PathColumn(rows, columns, 0) == 0 &&
  PathDirection(rows, columns, 0) == 0);

axiom (forall rows: int, columns: int, row: int, column: int ::
  !PathSeen(rows, columns, 0, row, column));

axiom (forall rows: int, columns: int, k: int ::
  rows > 0 && columns > 0 && 0 <= k && k < rows * columns ==>
  0 <= PathRow(rows, columns, k) && PathRow(rows, columns, k) < rows &&
  0 <= PathColumn(rows, columns, k) && PathColumn(rows, columns, k) < columns &&
  0 <= PathDirection(rows, columns, k) && PathDirection(rows, columns, k) < 4 &&
  !PathSeen(rows, columns, k, PathRow(rows, columns, k),
                                  PathColumn(rows, columns, k)));

axiom (forall rows: int, columns: int, k: int, row: int, column: int ::
  rows > 0 && columns > 0 && 0 <= k && k < rows * columns ==>
  (PathSeen(rows, columns, k + 1, row, column) <==>
    PathSeen(rows, columns, k, row, column) ||
    (row == PathRow(rows, columns, k) &&
     column == PathColumn(rows, columns, k))));

axiom (forall rows: int, columns: int, k: int ::
  rows > 0 && columns > 0 && 0 <= k && k < rows * columns ==>
  PathDirection(rows, columns, k + 1) ==
    (if PathBlocked(rows, columns, k)
     then (PathDirection(rows, columns, k) + 1) mod 4
     else PathDirection(rows, columns, k)));

axiom (forall rows: int, columns: int, k: int ::
  rows > 0 && columns > 0 && 0 <= k && k < rows * columns ==>
  PathRow(rows, columns, k + 1) == PathRow(rows, columns, k) +
    DeltaRow(PathDirection(rows, columns, k + 1)) &&
  PathColumn(rows, columns, k + 1) == PathColumn(rows, columns, k) +
    DeltaColumn(PathDirection(rows, columns, k + 1)));

axiom (forall a: [int][int]int, rows: int, columns: int, k: int ::
  rows > 0 && columns > 0 && 0 <= k && k < rows * columns ==>
  SpiralValue(a, 0, rows - 1, 0, columns - 1, k) ==
    a[PathRow(rows, columns, k)][PathColumn(rows, columns, k)]);

function ZeroMatrix(rows: int, columns: int) returns ([int][int]int);

axiom (forall rows: int, columns: int, r: int, c: int ::
  0 <= r && r < rows && 0 <= c && c < columns ==>
  ZeroMatrix(rows, columns)[r][c] == 0);

procedure spiralOrder(matrix: [int][int]int, matrixSize: int,
                      matrixColSize: [int]int)
  returns (result: [int]int, returnSize: [int]int)
  requires (forall i: int :: 0 <= i && i < matrixSize ==>
    matrixColSize[i] == matrixColSize[0]);
  requires 1 <= matrixSize && matrixSize <= 10;
  requires 1 <= matrixColSize[0] && matrixColSize[0] <= 10;
  requires (forall i: int, j: int ::
    0 <= i && i < matrixSize && 0 <= j && j < matrixColSize[0] ==>
    -100 <= matrix[i][j] && matrix[i][j] <= 100);
  ensures returnSize[0] == matrixSize * matrixColSize[0];
  ensures (forall k: int :: 0 <= k && k < returnSize[0] ==>
    result[k] == SpiralValue(matrix, 0, matrixSize - 1,
                             0, matrixColSize[0] - 1, k));
{
  var rows: int;
  var columns: int;
  var visited: [int][int]int;
  var total: int;
  var row: int;
  var column: int;
  var directionIndex: int;
  var nextRow: int;
  var nextColumn: int;
  var i: int;

  if (matrixSize == 0 || matrixColSize[0] == 0) {
    returnSize[0] := 0;
    return;
  }
  rows := matrixSize;
  columns := matrixColSize[0];
  visited := ZeroMatrix(rows, columns);
  total := rows * columns;
  returnSize[0] := total;
  row := 0;
  column := 0;
  directionIndex := 0;
  i := 0;
  while (i < total)
    invariant 0 <= i && i <= total;
    invariant total == rows * columns;
    invariant rows == matrixSize && columns == matrixColSize[0];
    invariant row == PathRow(rows, columns, i);
    invariant column == PathColumn(rows, columns, i);
    invariant directionIndex == PathDirection(rows, columns, i);
    invariant i < total ==> 0 <= row && row < rows && 0 <= column && column < columns;
    invariant 0 <= directionIndex && directionIndex < 4;
    invariant (forall k: int :: 0 <= k && k < i ==>
      result[k] == SpiralValue(matrix, 0, rows - 1, 0, columns - 1, k));
    invariant (forall r: int, c: int ::
      0 <= r && r < rows && 0 <= c && c < columns ==>
      visited[r][c] == (if PathSeen(rows, columns, i, r, c) then 1 else 0));
  {
    result[i] := matrix[row][column];
    visited[row][column] := 1;
    nextRow := row + DeltaRow(directionIndex);
    nextColumn := column + DeltaColumn(directionIndex);
    if (nextRow < 0 || nextRow >= rows ||
        nextColumn < 0 || nextColumn >= columns || visited[nextRow][nextColumn] != 0) {
      directionIndex := (directionIndex + 1) mod 4;
    }
    row := row + DeltaRow(directionIndex);
    column := column + DeltaColumn(directionIndex);
    i := i + 1;
  }
}
