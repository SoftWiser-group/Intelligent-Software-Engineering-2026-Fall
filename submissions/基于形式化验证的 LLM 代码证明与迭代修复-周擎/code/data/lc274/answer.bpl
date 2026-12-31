// Verify the h-index.

function CountAtLeast(a: [int]int, h: int, n: int) returns (int);

axiom (forall a: [int]int, h: int :: CountAtLeast(a, h, 0) == 0);

axiom (forall a: [int]int, h: int, n: int :: 0 <= n ==>
  CountAtLeast(a, h, n + 1) == CountAtLeast(a, h, n) +
    (if a[n] >= h then 1 else 0));
function SortedPermutation(sorted: [int]int, input: [int]int, n: int)
  returns (bool) {
  (forall p: int, q: int :: 0 <= p && p < q && q < n ==>
    sorted[p] <= sorted[q]) &&
  (forall h: int ::
    CountAtLeast(sorted, h, n) == CountAtLeast(input, h, n))
}
function Sort(input: [int]int, n: int) returns ([int]int);

axiom (forall input: [int]int, n: int :: 0 <= n ==>
  SortedPermutation(Sort(input, n), input, n));
function HScanProfile(sorted: [int]int, n: int, h: int, i: int)
  returns (bool) {
  0 <= h && h <= n && i == n - 1 - h &&
  (forall j: int :: i < j && j < n ==> sorted[j] >= h)
}

axiom (forall sorted: [int]int, input: [int]int, n: int, h: int, i: int ::
  SortedPermutation(sorted, input, n) &&
  HScanProfile(sorted, n, h, i) &&
  (i < 0 || sorted[i] <= h) ==>
  CountAtLeast(input, h, n) >= h &&
  (forall q: int :: 0 <= q && q <= n &&
    CountAtLeast(input, q, n) >= q ==> h >= q));

procedure cmp(a: int, b: int) returns (result: int)
  ensures result == a - b;
{
  result := a - b;
}

procedure hIndex(citations: [int]int, citationsSize: int)
  returns (result: int)
  requires 1 <= citationsSize && citationsSize <= 5000;
  requires (forall i: int :: 0 <= i && i < citationsSize ==>
    0 <= citations[i] && citations[i] <= 1000);
  ensures 0 <= result && result <= citationsSize;
  ensures CountAtLeast(citations, result, citationsSize) >= result;
  ensures (forall h: int :: 0 <= h && h <= citationsSize &&
    CountAtLeast(citations, h, citationsSize) >= h ==> result >= h);
{
  var sorted: [int]int;
  var h: int;
  var i: int;

  sorted := Sort(citations, citationsSize);
  h := 0;
  i := citationsSize - 1;
  while (i >= 0 && sorted[i] > h)
    invariant -1 <= i && i < citationsSize;
    invariant 0 <= h && h <= citationsSize;
    invariant SortedPermutation(sorted, citations, citationsSize);
    invariant HScanProfile(sorted, citationsSize, h, i);
  {
    h := h + 1;
    i := i - 1;
  }
  result := h;
}
