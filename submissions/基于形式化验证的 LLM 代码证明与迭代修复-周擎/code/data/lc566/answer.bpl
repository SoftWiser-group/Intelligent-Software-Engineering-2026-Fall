// Verify row-major matrix reshaping.

procedure makeColumnSizes(count: int, width: int)
  returns (sizes: [int][int]int)
  requires 0 <= count;
  ensures (forall i: int :: 0 <= i && i < count ==> sizes[0][i] == width);
{
  var i: int;
  i := 0;
  while (i < count)
    invariant 0 <= i && i <= count;
    invariant (forall j: int :: 0 <= j && j < i ==> sizes[0][j] == width);
  {
    sizes[0][i] := width;
    i := i + 1;
  }
}

procedure matrixReshape(mat: [int][int]int, rows: int, matColSize: [int]int,
  r: int, c: int)
  returns (out: [int][int]int, returnSize: [int]int,
    returnColumnSizes: [int][int]int)
  requires 1 <= rows && rows <= 100;
  requires 1 <= matColSize[0] && matColSize[0] <= 100;
  requires 1 <= r && r <= 300;
  requires 1 <= c && c <= 300;
  requires (forall i: int :: 0 <= i && i < rows ==> matColSize[i] == matColSize[0]);
  requires (forall i: int, j: int :: 0 <= i && i < rows && 0 <= j && j < matColSize[0] ==> -1000 <= mat[i][j] && mat[i][j] <= 1000);
  ensures r * c == rows * matColSize[0] ==>
    returnSize[0] == r &&
    (forall i: int :: 0 <= i && i < r ==> returnColumnSizes[0][i] == c) &&
    (forall k: int :: 0 <= k && k < r * c ==>
      out[k div c][k mod c] ==
        mat[k div matColSize[0]][k mod matColSize[0]]);
  ensures r * c != rows * matColSize[0] ==>
    out == mat && returnSize[0] == rows &&
    (forall i: int :: 0 <= i && i < rows ==>
      returnColumnSizes[0][i] == matColSize[i]);
{
  var k: int;
  if (r * c != rows * matColSize[0]) {
    out := mat;
    returnSize[0] := rows;
    call returnColumnSizes := makeColumnSizes(rows,matColSize[0]);
  } else {
    returnSize[0] := r;
    call returnColumnSizes := makeColumnSizes(r,c);
    k := 0;
    while (k < rows * matColSize[0])
      invariant 0 <= k && k <= rows * matColSize[0];
      invariant (forall p: int :: 0 <= p && p < k ==>
        out[p div c][p mod c] ==
          mat[p div matColSize[0]][p mod matColSize[0]]);
    {
      out[k div c][k mod c] :=
        mat[k div matColSize[0]][k mod matColSize[0]];
      k := k + 1;
    }
  }
}
