// Verify the island perimeter.

function lc463_path(grid: [int][int]int, rows: int, cols: int, value: int,
                    sr: int, sc: int, tr: int, tc: int) returns (bool) {
  0 <= sr && sr < rows && 0 <= sc && sc < cols &&
  0 <= tr && tr < rows && 0 <= tc && tc < cols &&
  grid[sr][sc] == value && grid[tr][tc] == value &&
  (exists len: int, path_r: [int]int, path_c: [int]int ::
    1 <= len && len <= rows * cols && path_r[0] == sr && path_c[0] == sc &&
    path_r[len - 1] == tr && path_c[len - 1] == tc &&
    (forall p: int :: 0 <= p && p < len ==>
      0 <= path_r[p] && path_r[p] < rows && 0 <= path_c[p] && path_c[p] < cols &&
      grid[path_r[p]][path_c[p]] == value) &&
    (forall p: int :: 0 <= p && p + 1 < len ==>
      (path_r[p + 1] == path_r[p] + 1 && path_c[p + 1] == path_c[p]) ||
      (path_r[p + 1] == path_r[p] - 1 && path_c[p + 1] == path_c[p]) ||
      (path_r[p + 1] == path_r[p] && path_c[p + 1] == path_c[p] + 1) ||
      (path_r[p + 1] == path_r[p] && path_c[p + 1] == path_c[p] - 1)))
}
function lc463_cell_perimeter(grid: [int][int]int, rows: int, cols: int, r: int, c: int) returns (int);

axiom (forall grid: [int][int]int, rows: int, cols: int, r: int, c: int :: 0 <= r && r < rows && 0 <= c && c < cols ==> lc463_cell_perimeter(grid, rows, cols, r, c) == (if grid[r][c] == 0 then 0 else (if r == 0 || grid[r - 1][c] == 0 then 1 else 0) + (if r + 1 == rows || grid[r + 1][c] == 0 then 1 else 0) + (if c == 0 || grid[r][c - 1] == 0 then 1 else 0) + (if c + 1 == cols || grid[r][c + 1] == 0 then 1 else 0)));
function lc463_perimeter_prefix(grid: [int][int]int, rows: int, cols: int, k: int) returns (int);
function lc463_key(k: int) returns (int);

axiom (forall k: int :: { lc463_key(k) } lc463_key(k) == 0);

axiom (forall grid: [int][int]int, rows: int, cols: int :: lc463_perimeter_prefix(grid, rows, cols, 0) == 0);

axiom (forall grid: [int][int]int, rows: int, cols: int, k: int ::
  { lc463_perimeter_prefix(grid, rows, cols, k), lc463_key(k) }
  0 < k && k <= rows * cols ==> lc463_perimeter_prefix(grid, rows, cols, k) == lc463_perimeter_prefix(grid, rows, cols, k - 1) + lc463_cell_perimeter(grid, rows, cols, (k - 1) div cols, (k - 1) mod cols));
function lc463_dx(k: int) returns (int) { if k == 0 then 0 else if k == 1 then 1 else if k == 2 then 0 else -1 }
function lc463_dy(k: int) returns (int) { if k == 0 then 1 else if k == 1 then 0 else if k == 2 then -1 else 0 }
function lc463_neighbors(grid: [int][int]int, rows: int, cols: int, r: int, c: int, k: int) returns (int);

axiom (forall g: [int][int]int, rows: int, cols: int, r: int, c: int :: lc463_neighbors(g, rows, cols, r, c, 0) == 0);

axiom (forall g: [int][int]int, rows: int, cols: int, r: int, c: int, k: int ::
  { lc463_neighbors(g, rows, cols, r, c, k), lc463_key(k) }
  0 <= k && k < 4 ==>
  lc463_neighbors(g, rows, cols, r, c, k + 1) == lc463_neighbors(g, rows, cols, r, c, k) +
    (if r + lc463_dx(k) < 0 || r + lc463_dx(k) >= rows || c + lc463_dy(k) < 0 || c + lc463_dy(k) >= cols || g[r + lc463_dx(k)][c + lc463_dy(k)] == 0 then 1 else 0));

axiom (forall g: [int][int]int, rows: int, cols: int, r: int, c: int ::
  0 <= r && r < rows && 0 <= c && c < cols && g[r][c] == 1 ==>
  lc463_neighbors(g, rows, cols, r, c, 4) == lc463_cell_perimeter(g, rows, cols, r, c));

procedure islandPerimeter(in_grid: [int][int]int, in_gridSize: int, in_gridColSize: [int]int) returns (result: int)
  requires 1 <= in_gridSize && in_gridSize <= 100;
  requires 1 <= in_gridColSize[0] && in_gridColSize[0] <= 100;
  requires (forall r: int :: 0 <= r && r < in_gridSize ==> in_gridColSize[r] == in_gridColSize[0]);
  requires (forall r: int, c: int :: 0 <= r && r < in_gridSize && 0 <= c && c < in_gridColSize[0] ==> in_grid[r][c] == 0 || in_grid[r][c] == 1);
  requires (exists r: int, c: int :: 0 <= r && r < in_gridSize && 0 <= c && c < in_gridColSize[0] && in_grid[r][c] == 1);
  requires (forall r1: int, c1: int, r2: int, c2: int :: 0 <= r1 && r1 < in_gridSize && 0 <= c1 && c1 < in_gridColSize[0] && in_grid[r1][c1] == 1 && 0 <= r2 && r2 < in_gridSize && 0 <= c2 && c2 < in_gridColSize[0] && in_grid[r2][c2] == 1 ==> lc463_path(in_grid, in_gridSize, in_gridColSize[0], 1, r1, c1, r2, c2));
  requires (forall r: int, c: int :: 0 <= r && r < in_gridSize && 0 <= c && c < in_gridColSize[0] && in_grid[r][c] == 0 ==> (exists br: int, bc: int :: 0 <= br && br < in_gridSize && 0 <= bc && bc < in_gridColSize[0] && (br == 0 || br + 1 == in_gridSize || bc == 0 || bc + 1 == in_gridColSize[0]) && in_grid[br][bc] == 0 && lc463_path(in_grid, in_gridSize, in_gridColSize[0], 0, r, c, br, bc)));
  ensures result == lc463_perimeter_prefix(in_grid, in_gridSize, in_gridColSize[0], in_gridSize * in_gridColSize[0]);
{
  var n: int; var m: int; var ans: int; var i: int; var j: int;
  var k: int; var cnt: int; var tx: int; var ty: int;
  n := in_gridSize; m := in_gridColSize[0]; ans := 0; i := 0;
  while (i < n)
    invariant 0 <= i && i <= n;
    invariant ans == lc463_perimeter_prefix(in_grid, n, m, i * m);
  {
    j := 0;
    while (j < m)
      invariant 0 <= j && j <= m;
      invariant ans == lc463_perimeter_prefix(in_grid, n, m, i * m + j);
    {
      if (in_grid[i][j] != 0) {
        cnt := 0; k := 0;
        while (k < 4)
          invariant 0 <= k && k <= 4;
          invariant cnt == lc463_neighbors(in_grid, n, m, i, j, k);
        {
          assert lc463_key(k) == 0;
          tx := i + lc463_dx(k); ty := j + lc463_dy(k);
          if (tx < 0 || tx >= n || ty < 0 || ty >= m || in_grid[tx][ty] == 0) { cnt := cnt + 1; }
          k := k + 1;
        }
        assert cnt == lc463_cell_perimeter(in_grid, n, m, i, j);
        ans := ans + cnt;
      } else {
        assert lc463_cell_perimeter(in_grid, n, m, i, j) == 0;
      }
      assert lc463_key(i * m + j + 1) == 0;
      assert ans == lc463_perimeter_prefix(in_grid, n, m, i * m + j + 1);
      j := j + 1;
    }
    i := i + 1;
  }
  result := ans;
}
