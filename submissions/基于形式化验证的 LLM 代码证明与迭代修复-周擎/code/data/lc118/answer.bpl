// Verify the rows of Pascal's triangle.

function Choose(n: int, k: int) returns (int);

axiom (forall n: int :: 0 <= n ==> Choose(n, 0) == 1);

axiom (forall n: int :: 0 <= n ==> Choose(n, n) == 1);

axiom (forall n: int, k: int :: 1 <= n && 1 <= k && k < n ==>
  Choose(n, k) == Choose(n - 1, k - 1) + Choose(n - 1, k));

procedure generate(numRows: int, inReturnSize: [int]int,
                   inReturnColumnSizes: [int][int]int)
  returns (result: [int][int]int, returnSize: [int]int,
           returnColumnSizes: [int][int]int)
  requires 1 <= numRows && numRows <= 30;
  ensures returnSize[0] == numRows;
  ensures (forall r: int :: 0 <= r && r < numRows ==>
    returnColumnSizes[0][r] == r + 1);
  ensures (forall r: int, c: int ::
    0 <= r && r < numRows && 0 <= c && c <= r ==>
    result[r][c] == Choose(r, c));
{
  var i: int;
  var j: int;

  returnSize := inReturnSize;
  returnSize[0] := numRows;
  returnColumnSizes := inReturnColumnSizes;

  i := 0;
  while (i < numRows)
    invariant 0 <= i && i <= numRows;
    invariant (forall r: int :: 0 <= r && r < i ==>
      returnColumnSizes[0][r] == r + 1);
    invariant (forall r: int, c: int ::
      0 <= r && r < i && 0 <= c && c <= r ==>
      result[r][c] == Choose(r, c));
  {
    returnColumnSizes[0][i] := i + 1;
    result[i][0] := 1;
    result[i][i] := 1;

    j := 1;
    while (j < i)
      invariant 1 <= j && j <= (if i == 0 then 1 else i);
      invariant result[i][0] == Choose(i, 0);
      invariant result[i][i] == Choose(i, i);
      invariant (forall c: int :: 1 <= c && c < j ==>
        result[i][c] == Choose(i, c));
      invariant (forall r: int, c: int ::
        0 <= r && r < i && 0 <= c && c <= r ==>
        result[r][c] == Choose(r, c));
    {
      result[i][j] := result[i - 1][j] + result[i - 1][j - 1];
      j := j + 1;
    }
    i := i + 1;
  }
}
