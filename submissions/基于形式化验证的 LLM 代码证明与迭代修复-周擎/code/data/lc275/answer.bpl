// Verify the h-index for sorted citations.

function CountAtLeast(a: [int]int, h: int, n: int) returns (int);

axiom (forall a: [int]int, h: int :: CountAtLeast(a, h, 0) == 0);

axiom (forall a: [int]int, h: int, n: int :: 0 <= n ==>
  CountAtLeast(a, h, n + 1) == CountAtLeast(a, h, n) +
    (if a[n] >= h then 1 else 0));
function Sorted(a: [int]int, n: int) returns (bool) {
  (forall i: int, j: int :: 0 <= i && i < j && j < n ==> a[i] <= a[j])
}
function HBoundary(a: [int]int, n: int, left: int, right: int)
  returns (bool) {
  0 <= left && left <= n && -1 <= right && right < n &&
  left <= right + 1 &&
  (forall i: int :: 0 <= i && i < left ==> a[i] < n - i) &&
  (forall i: int :: right < i && i < n ==> a[i] >= n - i)
}

axiom (forall a: [int]int, n: int, left: int, right: int ::
  Sorted(a, n) && HBoundary(a, n, left, right) &&
  left == right + 1 ==>
  CountAtLeast(a, n - left, n) >= n - left &&
  (forall h: int :: 0 <= h && h <= n && CountAtLeast(a, h, n) >= h ==>
    n - left >= h));

procedure hIndex(citations: [int]int, citationsSize: int)
  returns (result: int)
  requires 1 <= citationsSize && citationsSize <= 5000;
  requires (forall i: int :: 0 <= i && i < citationsSize ==>
    0 <= citations[i] && citations[i] <= 1000);
  requires Sorted(citations, citationsSize);
  ensures 0 <= result && result <= citationsSize;
  ensures CountAtLeast(citations, result, citationsSize) >= result;
  ensures (forall h: int :: 0 <= h && h <= citationsSize &&
    CountAtLeast(citations, h, citationsSize) >= h ==> result >= h);
{
  var left: int;
  var right: int;
  var mid: int;

  left := 0;
  right := citationsSize - 1;
  assert HBoundary(citations, citationsSize, left, right);
  while (left <= right)
    invariant HBoundary(citations, citationsSize, left, right);
  {
    mid := left + (right - left) div 2;
    assert left <= mid && mid <= right;
    if (citations[mid] >= citationsSize - mid) {
      right := mid - 1;
    } else {
      left := mid + 1;
    }
  }
  result := citationsSize - left;
}
