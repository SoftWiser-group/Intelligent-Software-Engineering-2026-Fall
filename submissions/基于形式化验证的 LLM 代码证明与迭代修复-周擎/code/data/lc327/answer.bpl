// Verify the count of subarray sums in a range.

function Prefix(a: [int]int, k: int) returns (int);

axiom (forall a: [int]int :: Prefix(a, 0) == 0);

axiom (forall a: [int]int, k: int :: 0 < k ==>
  Prefix(a, k) == Prefix(a, k - 1) + a[k - 1]);
function EndCount(a: [int]int, e: int, k: int,
                  lower: int, upper: int) returns (int);

axiom (forall a: [int]int, e: int, lower: int, upper: int ::
  EndCount(a, e, 0, lower, upper) == 0);

axiom (forall a: [int]int, e: int, k: int, lower: int, upper: int ::
  0 < k && k <= e ==>
  EndCount(a, e, k, lower, upper) ==
    EndCount(a, e, k - 1, lower, upper) +
      (if lower <= Prefix(a, e) - Prefix(a, k - 1) &&
          Prefix(a, e) - Prefix(a, k - 1) <= upper then 1 else 0));
function RangeCount(a: [int]int, k: int, lower: int, upper: int)
  returns (int);

axiom (forall a: [int]int, lower: int, upper: int ::
  RangeCount(a, 0, lower, upper) == 0);

axiom (forall a: [int]int, k: int, lower: int, upper: int :: 0 < k ==>
  RangeCount(a, k, lower, upper) ==
    RangeCount(a, k - 1, lower, upper) +
      EndCount(a, k, k, lower, upper));

function PrefixArray(nums: [int]int, n: int, sum: [int]int) returns (bool) {
  (forall k: int :: 0 <= k && k <= n ==> sum[k] == Prefix(nums, k))
}
function SortedSegment(a: [int]int, left: int, right: int) returns (bool) {
  (forall p: int, q: int :: left <= p && p < q && q <= right ==>
    a[p] <= a[q])
}
function SegmentPermutation(out: [int]int, input: [int]int,
                            left: int, right: int) returns (bool);
function PairCount(sum: [int]int, left: int, right: int,
                   lower: int, upper: int) returns (int);
function CrossPairCount(sum: [int]int, left: int, mid: int, right: int,
                        lower: int, upper: int) returns (int);

axiom (forall a: [int]int, left: int, right: int ::
  left <= right ==> SegmentPermutation(a, a, left, right));

axiom (forall out: [int]int, input: [int]int, left: int, right: int, k: int ::
  SegmentPermutation(out, input, left, right) &&
  (k < left || right < k) ==> out[k] == input[k]);

axiom (forall sum: [int]int, p: int, lower: int, upper: int ::
  PairCount(sum, p, p, lower, upper) == 0);

axiom (forall sum: [int]int, left: int, mid: int, right: int,
              lower: int, upper: int ::
  left <= mid && mid < right ==>
  PairCount(sum, left, right, lower, upper) ==
    PairCount(sum, left, mid, lower, upper) +
    PairCount(sum, mid + 1, right, lower, upper) +
    CrossPairCount(sum, left, mid, right, lower, upper));

axiom (forall a: [int]int, b: [int]int, left: int, right: int,
              lower: int, upper: int ::
  (forall k: int :: left <= k && k <= right ==> a[k] == b[k]) ==>
  PairCount(a, left, right, lower, upper) ==
    PairCount(b, left, right, lower, upper));

axiom (forall original: [int]int, leftSorted: [int]int,
              bothSorted: [int]int, left: int, mid: int, right: int,
              lower: int, upper: int ::
  SegmentPermutation(leftSorted, original, left, mid) &&
  SegmentPermutation(bothSorted, leftSorted, mid + 1, right) ==>
  CrossPairCount(bothSorted, left, mid, right, lower, upper) ==
    CrossPairCount(original, left, mid, right, lower, upper));

axiom (forall nums: [int]int, n: int, sum: [int]int,
              lower: int, upper: int ::
  0 <= n && PrefixArray(nums, n, sum) ==>
  PairCount(sum, 0, n, lower, upper) ==
    RangeCount(nums, n, lower, upper));

function CrossScan(sum: [int]int, left: int, mid: int, right: int,
                   lower: int, upper: int, i: int, l: int, r: int,
                   count: int) returns (bool);

axiom (forall sum: [int]int, left: int, mid: int, right: int,
              lower: int, upper: int ::
  SortedSegment(sum, left, mid) && SortedSegment(sum, mid + 1, right) ==>
  CrossScan(sum, left, mid, right, lower, upper,
            left, mid + 1, mid + 1, 0));

axiom (forall sum: [int]int, left: int, mid: int, right: int,
              lower: int, upper: int, i: int, l: int, r: int, count: int ::
  CrossScan(sum, left, mid, right, lower, upper, i, l, r, count) &&
  i <= mid && l <= right && sum[l] - sum[i] < lower ==>
  CrossScan(sum, left, mid, right, lower, upper, i, l + 1, r, count));

axiom (forall sum: [int]int, left: int, mid: int, right: int,
              lower: int, upper: int, i: int, l: int, r: int, count: int ::
  CrossScan(sum, left, mid, right, lower, upper, i, l, r, count) &&
  i <= mid && r <= right && sum[r] - sum[i] <= upper ==>
  CrossScan(sum, left, mid, right, lower, upper, i, l, r + 1, count));

axiom (forall sum: [int]int, left: int, mid: int, right: int,
              lower: int, upper: int, i: int, l: int, r: int, count: int ::
  CrossScan(sum, left, mid, right, lower, upper, i, l, r, count) &&
  i <= mid && (l > right || sum[l] - sum[i] >= lower) &&
  (r > right || sum[r] - sum[i] > upper) ==>
  CrossScan(sum, left, mid, right, lower, upper,
            i + 1, l, r, count + r - l));

axiom (forall sum: [int]int, left: int, mid: int, right: int,
              lower: int, upper: int, l: int, r: int, count: int ::
  CrossScan(sum, left, mid, right, lower, upper,
            mid + 1, l, r, count) ==>
  count == CrossPairCount(sum, left, mid, right, lower, upper));

function MergeScan(source: [int]int, left: int, mid: int, right: int,
                   buffer: [int]int, p1: int, p2: int, p: int)
  returns (bool);
function MergeComplete(source: [int]int, left: int, mid: int, right: int,
                       buffer: [int]int) returns (bool);

axiom (forall source: [int]int, buffer: [int]int,
              left: int, mid: int, right: int ::
  SortedSegment(source, left, mid) &&
  SortedSegment(source, mid + 1, right) ==>
  MergeScan(source, left, mid, right, buffer, left, mid + 1, 0));

axiom (forall source: [int]int, buffer: [int]int,
              left: int, mid: int, right: int, p1: int, p2: int, p: int ::
  MergeScan(source, left, mid, right, buffer, p1, p2, p) &&
  p1 > mid && p2 <= right ==>
  MergeScan(source, left, mid, right, buffer[p := source[p2]],
            p1, p2 + 1, p + 1));

axiom (forall source: [int]int, buffer: [int]int,
              left: int, mid: int, right: int, p1: int, p2: int, p: int ::
  MergeScan(source, left, mid, right, buffer, p1, p2, p) &&
  p1 <= mid && p2 > right ==>
  MergeScan(source, left, mid, right, buffer[p := source[p1]],
            p1 + 1, p2, p + 1));

axiom (forall source: [int]int, buffer: [int]int,
              left: int, mid: int, right: int, p1: int, p2: int, p: int ::
  MergeScan(source, left, mid, right, buffer, p1, p2, p) &&
  p1 <= mid && p2 <= right && source[p1] < source[p2] ==>
  MergeScan(source, left, mid, right, buffer[p := source[p1]],
            p1 + 1, p2, p + 1));

axiom (forall source: [int]int, buffer: [int]int,
              left: int, mid: int, right: int, p1: int, p2: int, p: int ::
  MergeScan(source, left, mid, right, buffer, p1, p2, p) &&
  p1 <= mid && p2 <= right && source[p1] >= source[p2] ==>
  MergeScan(source, left, mid, right, buffer[p := source[p2]],
            p1, p2 + 1, p + 1));

axiom (forall source: [int]int, buffer: [int]int,
              left: int, mid: int, right: int, p1: int, p2: int, p: int ::
  MergeScan(source, left, mid, right, buffer, p1, p2, p) &&
  p1 > mid && p2 > right ==>
  MergeComplete(source, left, mid, right, buffer));

function CopiedMerge(out: [int]int, source: [int]int, buffer: [int]int,
                     left: int, right: int) returns (bool) {
  (forall k: int :: left <= k && k <= right ==>
    out[k] == buffer[k - left]) &&
  (forall k: int :: k < left || right < k ==> out[k] == source[k])
}

axiom (forall original: [int]int, leftSorted: [int]int,
              source: [int]int, out: [int]int, buffer: [int]int,
              left: int, mid: int, right: int ::
  SegmentPermutation(leftSorted, original, left, mid) &&
  SegmentPermutation(source, leftSorted, mid + 1, right) &&
  MergeComplete(source, left, mid, right, buffer) &&
  CopiedMerge(out, source, buffer, left, right) ==>
  SegmentPermutation(out, original, left, right) &&
  SortedSegment(out, left, right));

procedure countRangeSumRecursive(sum: [int]int, lower: int, upper: int,
                                 left: int, right: int)
  returns (out: [int]int, result: int)
  requires 0 <= left && left <= right;
  ensures result == PairCount(sum, left, right, lower, upper);
  ensures SegmentPermutation(out, sum, left, right);
  ensures SortedSegment(out, left, right);
{
  var mid: int;
  var leftSorted: [int]int;
  var source: [int]int;
  var n1: int;
  var n2: int;
  var ret: int;
  var i: int;
  var l: int;
  var r: int;
  var cross: int;
  var buffer: [int]int;
  var p1: int;
  var p2: int;
  var p: int;
  var copy: int;

  if (left == right) {
    out := sum;
    result := 0;
    return;
  }
  mid := (left + right) div 2;
  assert left <= mid && mid < right;
  call leftSorted, n1 :=
    countRangeSumRecursive(sum, lower, upper, left, mid);
  call source, n2 :=
    countRangeSumRecursive(leftSorted, lower, upper, mid + 1, right);
  assert n1 == PairCount(sum, left, mid, lower, upper);
  assert n2 == PairCount(leftSorted, mid + 1, right, lower, upper);
  assert (forall k: int :: mid + 1 <= k && k <= right ==>
    leftSorted[k] == sum[k]);
  assert PairCount(leftSorted, mid + 1, right, lower, upper) ==
    PairCount(sum, mid + 1, right, lower, upper);
  assert CrossPairCount(source, left, mid, right, lower, upper) ==
    CrossPairCount(sum, left, mid, right, lower, upper);
  ret := n1 + n2;

  i := left;
  l := mid + 1;
  r := mid + 1;
  cross := 0;
  assert CrossScan(source, left, mid, right, lower, upper,
                   i, l, r, cross);
  while (i <= mid)
    invariant left <= i && i <= mid + 1;
    invariant mid + 1 <= l && l <= right + 1;
    invariant mid + 1 <= r && r <= right + 1;
    invariant ret == n1 + n2 + cross;
    invariant CrossScan(source, left, mid, right, lower, upper,
                        i, l, r, cross);
  {
    while (l <= right && source[l] - source[i] < lower)
      invariant mid + 1 <= l && l <= right + 1;
      invariant CrossScan(source, left, mid, right, lower, upper,
                          i, l, r, cross);
    {
      l := l + 1;
    }
    while (r <= right && source[r] - source[i] <= upper)
      invariant mid + 1 <= r && r <= right + 1;
      invariant CrossScan(source, left, mid, right, lower, upper,
                          i, l, r, cross);
    {
      r := r + 1;
    }
    cross := cross + r - l;
    ret := ret + r - l;
    i := i + 1;
  }
  assert cross == CrossPairCount(source, left, mid, right, lower, upper);
  assert ret == PairCount(sum, left, right, lower, upper);

  buffer := (lambda k: int :: 0);
  p1 := left;
  p2 := mid + 1;
  p := 0;
  assert MergeScan(source, left, mid, right, buffer, p1, p2, p);
  while (p1 <= mid || p2 <= right)
    invariant left <= p1 && p1 <= mid + 1;
    invariant mid + 1 <= p2 && p2 <= right + 1;
    invariant 0 <= p && p <= right - left + 1;
    invariant p == (p1 - left) + (p2 - (mid + 1));
    invariant MergeScan(source, left, mid, right, buffer, p1, p2, p);
  {
    if (p1 > mid) {
      buffer[p] := source[p2];
      p := p + 1;
      p2 := p2 + 1;
    } else if (p2 > right) {
      buffer[p] := source[p1];
      p := p + 1;
      p1 := p1 + 1;
    } else {
      if (source[p1] < source[p2]) {
        buffer[p] := source[p1];
        p := p + 1;
        p1 := p1 + 1;
      } else {
        buffer[p] := source[p2];
        p := p + 1;
        p2 := p2 + 1;
      }
    }
  }
  assert MergeComplete(source, left, mid, right, buffer);

  out := source;
  copy := 0;
  while (copy < right - left + 1)
    invariant 0 <= copy && copy <= right - left + 1;
    invariant (forall k: int :: 0 <= k && k < copy ==>
      out[left + k] == buffer[k]);
    invariant (forall k: int :: k < left || right < k ==>
      out[k] == source[k]);
  {
    out[left + copy] := buffer[copy];
    copy := copy + 1;
  }
  assert CopiedMerge(out, source, buffer, left, right);
  result := ret;
}

procedure countRangeSum(nums: [int]int, numsSize: int,
                        lower: int, upper: int) returns (result: int)
  requires 1 <= numsSize && numsSize <= 100000;
  requires (forall i: int :: 0 <= i && i < numsSize ==>
    -2147483648 <= nums[i] && nums[i] <= 2147483647);
  requires -100000 <= lower && lower <= upper && upper <= 100000;
  requires RangeCount(nums, numsSize, lower, upper) <= 2147483647;
  ensures result == RangeCount(nums, numsSize, lower, upper);
{
  var sum: [int]int;
  var sorted: [int]int;
  var i: int;

  sum[0] := 0;
  i := 1;
  while (i <= numsSize)
    invariant 1 <= i && i <= numsSize + 1;
    invariant (forall k: int :: 0 <= k && k < i ==>
      sum[k] == Prefix(nums, k));
  {
    sum[i] := sum[i - 1] + nums[i - 1];
    i := i + 1;
  }
  assert PrefixArray(nums, numsSize, sum);
  call sorted, result :=
    countRangeSumRecursive(sum, lower, upper, 0, numsSize);
}
