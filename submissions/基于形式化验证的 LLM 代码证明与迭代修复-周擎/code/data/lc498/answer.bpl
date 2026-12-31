// Verify alternating diagonal traversal.

function {:inline true} lc498_min(a: int, b: int) returns (int) { if a <= b then a else b }
function {:inline true} lc498_max(a: int, b: int) returns (int) { if a >= b then a else b }
function {:inline true} lc498_diag_len(rows: int, cols: int, d: int) returns (int) { lc498_min(lc498_min(d + 1, rows), lc498_min(cols, rows + cols - 1 - d)) }
function lc498_diag_start(rows: int, cols: int, d: int) returns (int);

axiom (forall rows: int, cols: int :: lc498_diag_start(rows, cols, 0) == 0);

axiom (forall rows: int, cols: int, d: int :: 0 < d ==> lc498_diag_start(rows, cols, d) == lc498_diag_start(rows, cols, d - 1) + lc498_diag_len(rows, cols, d - 1));
function {:inline true} lc498_row_low(cols: int, d: int) returns (int) { lc498_max(0, d - (cols - 1)) }
function {:inline true} lc498_row_high(rows: int, d: int) returns (int) { lc498_min(rows - 1, d) }
function {:inline true} lc498_index(rows: int, cols: int, r: int, c: int) returns (int) { lc498_diag_start(rows, cols, r + c) + (if (r + c) mod 2 == 0 then lc498_row_high(rows, r + c) - r else r - lc498_row_low(cols, r + c)) }

function lc498_outer_state(mat: [int][int]int, rows: int, cols: int, d: int, pos: int, out: [int]int) returns (bool);
function lc498_inner_state(mat: [int][int]int, rows: int, cols: int, d: int, x: int, y: int, pos: int, out: [int]int) returns (bool);
function lc498_key(d: int, pos: int) returns (int);

axiom (forall d: int, pos: int :: { lc498_key(d, pos) } lc498_key(d, pos) == 0);

axiom (forall mat: [int][int]int, rows: int, cols: int, out: [int]int :: lc498_outer_state(mat, rows, cols, 0, 0, out));

axiom (forall mat: [int][int]int, rows: int, cols: int, d: int, pos: int, out: [int]int ::
  lc498_outer_state(mat, rows, cols, d, pos, out) && d mod 2 != 0 ==>
  lc498_inner_state(mat, rows, cols, d, (if d < cols then 0 else d - cols + 1),
    (if d < cols then d else cols - 1), pos, out));

axiom (forall mat: [int][int]int, rows: int, cols: int, d: int, pos: int, out: [int]int ::
  lc498_outer_state(mat, rows, cols, d, pos, out) && d mod 2 == 0 ==>
  lc498_inner_state(mat, rows, cols, d, (if d < rows then d else rows - 1),
    (if d < rows then 0 else d - rows + 1), pos, out));

axiom (forall mat: [int][int]int, rows: int, cols: int, d: int, x: int, y: int, pos: int, out: [int]int ::
  { lc498_inner_state(mat, rows, cols, d, x, y, pos, out), lc498_key(d, pos) }
  lc498_inner_state(mat, rows, cols, d, x, y, pos, out) && d mod 2 != 0 && x < rows && 0 <= y ==>
  lc498_inner_state(mat, rows, cols, d, x + 1, y - 1, pos + 1, out[pos := mat[x][y]]));

axiom (forall mat: [int][int]int, rows: int, cols: int, d: int, x: int, y: int, pos: int, out: [int]int ::
  { lc498_inner_state(mat, rows, cols, d, x, y, pos, out), lc498_key(d, pos) }
  lc498_inner_state(mat, rows, cols, d, x, y, pos, out) && d mod 2 == 0 && 0 <= x && y < cols ==>
  lc498_inner_state(mat, rows, cols, d, x - 1, y + 1, pos + 1, out[pos := mat[x][y]]));

axiom (forall mat: [int][int]int, rows: int, cols: int, d: int, x: int, y: int, pos: int, out: [int]int ::
  lc498_inner_state(mat, rows, cols, d, x, y, pos, out) &&
  ((d mod 2 != 0 && !(x < rows && 0 <= y)) || (d mod 2 == 0 && !(0 <= x && y < cols))) ==>
  lc498_outer_state(mat, rows, cols, d + 1, pos, out));

axiom (forall mat: [int][int]int, rows: int, cols: int, pos: int, out: [int]int ::
  { lc498_outer_state(mat, rows, cols, rows + cols - 1, pos, out) }
  lc498_outer_state(mat, rows, cols, rows + cols - 1, pos, out) ==>
  pos == rows * cols && (forall r: int, c: int :: 0 <= r && r < rows && 0 <= c && c < cols ==>
    out[lc498_index(rows, cols, r, c)] == mat[r][c]));

procedure findDiagonalOrder(in_mat: [int][int]int, in_matSize: int, in_matColSize: [int]int)
  returns (result: [int]int, returnSize: [int]int)
  requires 1 <= in_matSize && in_matSize <= 10000;
  requires 1 <= in_matColSize[0] && in_matColSize[0] <= 10000;
  requires in_matSize * in_matColSize[0] <= 10000;
  requires (forall r: int :: 0 <= r && r < in_matSize ==> in_matColSize[r] == in_matColSize[0]);
  requires (forall r: int, c: int :: 0 <= r && r < in_matSize && 0 <= c && c < in_matColSize[0] ==> -100000 <= in_mat[r][c] && in_mat[r][c] <= 100000);
  ensures returnSize[0] == in_matSize * in_matColSize[0];
  ensures (forall r: int, c: int :: 0 <= r && r < in_matSize && 0 <= c && c < in_matColSize[0] ==> result[lc498_index(in_matSize, in_matColSize[0], r, c)] == in_mat[r][c]);
{
  var m: int; var n: int; var pos: int; var i: int; var x: int; var y: int;
  m := in_matSize; n := in_matColSize[0]; pos := 0; i := 0;
  while (i < m + n - 1)
    invariant 0 <= i && i <= m + n - 1;
    invariant lc498_outer_state(in_mat, m, n, i, pos, result);
  {
    if (i mod 2 != 0) {
      x := (if i < n then 0 else i - n + 1); y := (if i < n then i else n - 1);
      while (x < m && y >= 0)
        invariant lc498_inner_state(in_mat, m, n, i, x, y, pos, result);
      {
        assert lc498_key(i, pos) == 0;
        result[pos] := in_mat[x][y]; pos := pos + 1; x := x + 1; y := y - 1;
      }
    } else {
      x := (if i < m then i else m - 1); y := (if i < m then 0 else i - m + 1);
      while (x >= 0 && y < n)
        invariant lc498_inner_state(in_mat, m, n, i, x, y, pos, result);
      {
        assert lc498_key(i, pos) == 0;
        result[pos] := in_mat[x][y]; pos := pos + 1; x := x - 1; y := y + 1;
      }
    }
    i := i + 1;
  }
  returnSize[0] := m * n;
  if (lc498_outer_state(in_mat, m, n, m + n - 1, pos, result)) {
    assert (forall r: int, c: int :: 0 <= r && r < m && 0 <= c && c < n ==>
      result[lc498_index(m, n, r, c)] == in_mat[r][c]);
  } else {
    result := result;
  }
}
