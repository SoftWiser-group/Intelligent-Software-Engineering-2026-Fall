// Verify target membership in a sorted matrix.

function RowSorted(row: [int]int, n: int) returns (bool) {
  (forall i: int, j: int :: 0 <= i && i <= j && j < n ==>
    row[i] <= row[j])
}
function FirstColumnSorted(matrix: [int][int]int,
                                           rows: int) returns (bool) {
  (forall i: int, j: int :: 0 <= i && i <= j && j < rows ==>
    matrix[i][0] <= matrix[j][0])
}
function MatrixLayout(matrix: [int][int]int,
                                     rows: int, cols: int) returns (bool) {
  1 <= rows && 1 <= cols &&
  (forall r: int, c: int :: 0 <= r && r < rows && 0 <= c && c < cols - 1 ==>
    matrix[r][c] <= matrix[r][c + 1]) &&
  (forall r: int :: 1 <= r && r < rows ==>
    matrix[r - 1][cols - 1] < matrix[r][0])
}
function MatrixOrdered(matrix: [int][int]int,
                                      rows: int, cols: int) returns (bool) {
  (forall r1: int, c1: int, r2: int, c2: int ::
    0 <= r1 && r1 < rows && 0 <= c1 && c1 < cols &&
    0 <= r2 && r2 < rows && 0 <= c2 && c2 < cols &&
    (r1 < r2 || (r1 == r2 && c1 <= c2)) ==>
    matrix[r1][c1] <= matrix[r2][c2])
}
function Contains(matrix: [int][int]int, rows: int,
                                 cols: int, target: int) returns (bool) {
  (exists r: int, c: int :: 0 <= r && r < rows && 0 <= c && c < cols &&
    matrix[r][c] == target)
}
function RowContains(row: [int]int, n: int,
                                    target: int) returns (bool) {
  (exists i: int :: 0 <= i && i < n && row[i] == target)
}

axiom (forall matrix: [int][int]int, rows: int, cols: int ::
  { MatrixLayout(matrix, rows, cols) }
  MatrixLayout(matrix, rows, cols) ==>
    MatrixOrdered(matrix, rows, cols) &&
    FirstColumnSorted(matrix, rows) &&
    (forall r: int :: 0 <= r && r < rows ==> RowSorted(matrix[r], cols)));

axiom (forall matrix: [int][int]int, rows: int, cols: int,
              target: int, pivot: int ::
  { MatrixOrdered(matrix, rows, cols),
    RowContains(matrix[pivot], cols, target) }
  MatrixOrdered(matrix, rows, cols) && 1 <= rows && 1 <= cols &&
  -1 <= pivot && pivot < rows &&
  (forall r: int :: 0 <= r && r <= pivot ==> matrix[r][0] <= target) &&
  (forall r: int :: pivot < r && r < rows ==> target < matrix[r][0]) ==>
  (Contains(matrix, rows, cols, target) <==>
    (0 <= pivot && RowContains(matrix[pivot], cols, target))));

procedure binarySearchFirstColumn(matrix: [int][int]int,
                                  matrixSize: int, target: int)
  returns (result: int)
  requires 1 <= matrixSize;
  requires FirstColumnSorted(matrix, matrixSize);
  ensures -1 <= result && result < matrixSize;
  ensures (forall i: int :: 0 <= i && i <= result ==>
    matrix[i][0] <= target);
  ensures (forall i: int :: result < i && i < matrixSize ==>
    target < matrix[i][0]);
{
  var low: int;
  var high: int;
  var mid: int;

  low := -1;
  high := matrixSize - 1;
  while (low < high)
    invariant -1 <= low && low <= high && high < matrixSize;
    invariant (forall i: int :: 0 <= i && i <= low ==>
      matrix[i][0] <= target);
    invariant (forall i: int :: high < i && i < matrixSize ==>
      target < matrix[i][0]);
  {
    mid := (high - low + 1) div 2 + low;
    assert low < mid && mid <= high;
    if (matrix[mid][0] <= target) {
      low := mid;
    } else {
      high := mid - 1;
    }
  }
  result := low;
}

procedure binarySearchRow(row: [int]int, rowSize: int, target: int)
  returns (result: int)
  requires 1 <= rowSize;
  requires RowSorted(row, rowSize);
  ensures result == 0 || result == 1;
  ensures RowContains(row, rowSize, target) ==> result == 1;
  ensures !RowContains(row, rowSize, target) ==> result == 0;
{
  var low: int;
  var high: int;
  var mid: int;

  low := 0;
  high := rowSize - 1;
  while (low <= high)
    invariant 0 <= low && low <= rowSize;
    invariant -1 <= high && high < rowSize;
    invariant low <= high + 1;
    invariant (forall i: int :: 0 <= i && i < low ==> row[i] < target);
    invariant (forall i: int :: high < i && i < rowSize ==> target < row[i]);
  {
    mid := (high - low) div 2 + low;
    assert low <= mid && mid <= high;
    if (row[mid] == target) {
      result := 1;
      return;
    } else if (row[mid] > target) {
      high := mid - 1;
    } else {
      low := mid + 1;
    }
  }
  result := 0;
}

procedure searchMatrix(matrix: [int][int]int, matrixSize: int,
                       matrixColSize: [int]int, target: int)
  returns (result: int)
  requires 1 <= matrixSize && matrixSize <= 100;
  requires 1 <= matrixColSize[0] && matrixColSize[0] <= 100;
  requires (forall i: int :: 0 <= i && i < matrixSize ==>
    matrixColSize[i] == matrixColSize[0]);
  requires (forall i: int, j: int ::
    0 <= i && i < matrixSize && 0 <= j && j < matrixColSize[0] - 1 ==>
    matrix[i][j] <= matrix[i][j + 1]);
  requires (forall i: int :: 1 <= i && i < matrixSize ==>
    matrix[i][0] > matrix[i - 1][matrixColSize[0] - 1]);
  requires (forall i: int, j: int ::
    0 <= i && i < matrixSize && 0 <= j && j < matrixColSize[0] ==>
    -10000 <= matrix[i][j] && matrix[i][j] <= 10000);
  requires -10000 <= target && target <= 10000;
  ensures Contains(matrix, matrixSize, matrixColSize[0], target) ==> result == 1;
  ensures !Contains(matrix, matrixSize, matrixColSize[0], target) ==> result == 0;
{
  var rowIndex: int;

  assert MatrixLayout(matrix, matrixSize, matrixColSize[0]);
  assert MatrixOrdered(matrix, matrixSize, matrixColSize[0]);
  assert FirstColumnSorted(matrix, matrixSize);
  call rowIndex := binarySearchFirstColumn(matrix, matrixSize, target);
  assert Contains(matrix, matrixSize, matrixColSize[0], target) <==>
    (0 <= rowIndex &&
     RowContains(matrix[rowIndex], matrixColSize[0], target));
  if (rowIndex < 0) {
    result := 0;
    return;
  }
  assert matrixColSize[rowIndex] == matrixColSize[0];
  assert RowSorted(matrix[rowIndex], matrixColSize[rowIndex]);
  call result := binarySearchRow(matrix[rowIndex],
                                 matrixColSize[rowIndex], target);
}
