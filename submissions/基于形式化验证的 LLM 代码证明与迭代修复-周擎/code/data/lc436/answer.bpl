// Verify the nearest right interval indices.

function lc436_sorted_start(a: [int][int]int, n: int, pos: int) returns (int);
function lc436_sorted_index(a: [int][int]int, n: int, pos: int) returns (int);

axiom (forall a: [int][int]int, n: int, pos: int :: 0 <= pos && pos < n ==>
  0 <= lc436_sorted_index(a, n, pos) && lc436_sorted_index(a, n, pos) < n &&
  lc436_sorted_start(a, n, pos) == a[lc436_sorted_index(a, n, pos)][0]);

axiom (forall a: [int][int]int, n: int, p: int, q: int ::
  (forall i: int, j: int :: 0 <= i && i < j && j < n ==> a[i][0] != a[j][0]) &&
  0 <= p && p < q && q < n ==> lc436_sorted_start(a, n, p) < lc436_sorted_start(a, n, q));

axiom (forall a: [int][int]int, n: int, i: int :: 0 <= i && i < n ==>
  (exists pos: int :: 0 <= pos && pos < n && lc436_sorted_index(a, n, pos) == i));
function lc436_right_spec(a: [int][int]int, n: int, row: int, target: int) returns (bool) {
  -1 <= target && target < n &&
  (!(exists q: int :: 0 <= q && q < n && a[q][0] >= a[row][1]) ==> target == -1) &&
  ((exists q: int :: 0 <= q && q < n && a[q][0] >= a[row][1]) ==>
    0 <= target && target < n && a[target][0] >= a[row][1] &&
    (forall q: int :: 0 <= q && q < n && a[q][0] >= a[row][1] ==> a[target][0] <= a[q][0]))
}
function lc436_partition(a: [int][int]int, n: int, row: int,
                         left: int, right: int, target: int) returns (bool) {
  left == right + 1 && 0 <= left && left <= n &&
  (forall p: int :: 0 <= p && p < left ==> lc436_sorted_start(a, n, p) < a[row][1]) &&
  (forall p: int :: right < p && p < n ==> lc436_sorted_start(a, n, p) >= a[row][1]) &&
  ((target == -1 && right == n - 1) ||
   (0 <= right + 1 && right + 1 < n && target == lc436_sorted_index(a, n, right + 1)))
}

axiom (forall a: [int][int]int, n: int, row: int, left: int, right: int, target: int ::
  { lc436_partition(a, n, row, left, right, target) }
  0 <= row && row < n && lc436_partition(a, n, row, left, right, target) ==>
  lc436_right_spec(a, n, row, target));

procedure lc436_qsort_nodes(a: [int][int]int, n: int,
                            startsIn: [int]int, indicesIn: [int]int)
  returns (startsOut: [int]int, indicesOut: [int]int)
  requires 0 <= n;
  requires (forall i: int :: 0 <= i && i < n ==> startsIn[i] == a[i][0] && indicesIn[i] == i);
  ensures (forall i: int :: 0 <= i && i < n ==>
    startsOut[i] == lc436_sorted_start(a, n, i) && indicesOut[i] == lc436_sorted_index(a, n, i));
{
  var i: int;

  i := 0;
  while (i < n)
    invariant 0 <= i && i <= n;
    invariant (forall p: int :: 0 <= p && p < i ==>
      startsOut[p] == lc436_sorted_start(a, n, p) && indicesOut[p] == lc436_sorted_index(a, n, p));
  {
    startsOut[i] := lc436_sorted_start(a, n, i);
    indicesOut[i] := lc436_sorted_index(a, n, i);
    i := i + 1;
  }
}

procedure findRightInterval(in_intervals: [int][int]int, in_intervalsSize: int,
                            in_intervalsColSize: [int]int)
  returns (result: [int]int, returnSize: [int]int)
  requires 1 <= in_intervalsSize && in_intervalsSize <= 20000;
  requires (forall i: int :: 0 <= i && i < in_intervalsSize ==> in_intervalsColSize[i] == 2);
  requires (forall i: int :: 0 <= i && i < in_intervalsSize ==> -1000000 <= in_intervals[i][0] && in_intervals[i][0] <= in_intervals[i][1] && in_intervals[i][1] <= 1000000);
  requires (forall i: int, j: int :: 0 <= i && i < j && j < in_intervalsSize ==> in_intervals[i][0] != in_intervals[j][0]);
  ensures returnSize[0] == in_intervalsSize;
  ensures (forall i: int :: 0 <= i && i < in_intervalsSize ==> -1 <= result[i] && result[i] < in_intervalsSize);
  ensures (forall i: int :: 0 <= i && i < in_intervalsSize && !(exists j: int :: 0 <= j && j < in_intervalsSize && in_intervals[j][0] >= in_intervals[i][1]) ==> result[i] == -1);
  ensures (forall i: int :: 0 <= i && i < in_intervalsSize && (exists j: int :: 0 <= j && j < in_intervalsSize && in_intervals[j][0] >= in_intervals[i][1]) ==> 0 <= result[i] && result[i] < in_intervalsSize && in_intervals[result[i]][0] >= in_intervals[i][1] && (forall j: int :: 0 <= j && j < in_intervalsSize && in_intervals[j][0] >= in_intervals[i][1] ==> in_intervals[result[i]][0] <= in_intervals[j][0]));
{
  var starts: [int]int;
  var indices: [int]int;
  var sortedStarts: [int]int;
  var sortedIndices: [int]int;
  var i: int;
  var left: int;
  var right: int;
  var mid: int;
  var target: int;
  i := 0;
  while (i < in_intervalsSize)
    invariant 0 <= i && i <= in_intervalsSize;
    invariant (forall p: int :: 0 <= p && p < i ==> starts[p] == in_intervals[p][0] && indices[p] == p);
  {
    starts[i] := in_intervals[i][0];
    indices[i] := i;
    i := i + 1;
  }
  call sortedStarts, sortedIndices := lc436_qsort_nodes(in_intervals, in_intervalsSize, starts, indices);
  i := 0;
  while (i < in_intervalsSize)
    invariant 0 <= i && i <= in_intervalsSize;
    invariant (forall row: int :: 0 <= row && row < i ==>
      lc436_right_spec(in_intervals, in_intervalsSize, row, result[row]));
  {
    left := 0;
    right := in_intervalsSize - 1;
    target := -1;
    while (left <= right)
      invariant 0 <= left && left <= in_intervalsSize;
      invariant -1 <= right && right < in_intervalsSize;
      invariant left <= right + 1;
      invariant (forall p: int :: 0 <= p && p < left ==> sortedStarts[p] < in_intervals[i][1]);
      invariant (forall p: int :: right < p && p < in_intervalsSize ==> sortedStarts[p] >= in_intervals[i][1]);
      invariant (target == -1 && right == in_intervalsSize - 1) ||
                (0 <= right + 1 && right + 1 < in_intervalsSize && target == sortedIndices[right + 1]);
    {
      mid := (left + right) div 2;
      if (sortedStarts[mid] >= in_intervals[i][1]) {
        target := sortedIndices[mid];
        right := mid - 1;
      } else {
        left := mid + 1;
      }
    }
    assert lc436_partition(in_intervals, in_intervalsSize, i, left, right, target);
    assert lc436_right_spec(in_intervals, in_intervalsSize, i, target);
    result[i] := target;
    i := i + 1;
  }
  returnSize[0] := in_intervalsSize;
}
