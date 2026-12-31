// Verify a row of Pascal's triangle.

function Choose(n: int, k: int) returns (int);

axiom (forall n: int :: 0 <= n ==> Choose(n, 0) == 1);

axiom (forall n: int :: 0 <= n ==> Choose(n, n) == 1);

axiom (forall n: int, k: int :: 1 <= n && 1 <= k && k < n ==>
  Choose(n, k) == Choose(n - 1, k - 1) + Choose(n - 1, k));

procedure getRow(rowIndex: int, inReturnSize: [int]int)
  returns (result: [int]int, returnSize: [int]int)
  requires 0 <= rowIndex && rowIndex <= 33;
  ensures returnSize[0] == rowIndex + 1;
  ensures (forall c: int :: 0 <= c && c <= rowIndex ==>
    result[c] == Choose(rowIndex, c));
{
  var C: [int][int]int;
  var i: int;
  var j: int;

  returnSize := inReturnSize;
  returnSize[0] := rowIndex + 1;
  i := 0;
  while (i <= rowIndex)
    invariant 0 <= i && i <= rowIndex + 1;
    invariant (forall r: int, c: int ::
      0 <= r && r < i && 0 <= c && c <= r ==>
      C[r][c] == Choose(r, c));
  {
    C[i][0] := 1;
    C[i][i] := 1;
    j := 1;
    while (j < i)
      invariant 1 <= j && j <= (if i == 0 then 1 else i);
      invariant C[i][0] == Choose(i, 0);
      invariant C[i][i] == Choose(i, i);
      invariant (forall c: int :: 1 <= c && c < j ==>
        C[i][c] == Choose(i, c));
      invariant (forall r: int, c: int ::
        0 <= r && r < i && 0 <= c && c <= r ==>
        C[r][c] == Choose(r, c));
    {
      C[i][j] := C[i - 1][j - 1] + C[i - 1][j];
      j := j + 1;
    }
    i := i + 1;
  }
  result := C[rowIndex];
}
