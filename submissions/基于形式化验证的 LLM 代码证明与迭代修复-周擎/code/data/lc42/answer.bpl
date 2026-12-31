// Verify the trapped water volume.

function ArrayLength(a: [int]int) returns (int);
function BarWidth(i: int) returns (int);
function IMin(a: int, b: int) returns (int);

axiom (forall a: int, b: int :: IMin(a, b) == (if a <= b then a else b));
function RangeMax(a: [int]int, lo: int, hi: int) returns (int);

axiom (forall a: [int]int, lo: int :: RangeMax(a, lo, lo) == a[lo]);

axiom (forall a: [int]int, lo: int, hi: int :: lo < hi ==>
  RangeMax(a, lo, hi) ==
    (if RangeMax(a, lo, hi - 1) >= a[hi] then RangeMax(a, lo, hi - 1) else a[hi]));
function TrapPrefix(a: [int]int, n: int, k: int) returns (int);

axiom (forall a: [int]int, n: int :: TrapPrefix(a, n, 0) == 0);

axiom (forall a: [int]int, n: int, k: int :: 0 <= k && k < n ==>
  TrapPrefix(a, n, k + 1) == TrapPrefix(a, n, k) +
    (IMin(RangeMax(a, 0, k), RangeMax(a, k, n - 1)) - a[k]) * BarWidth(k));

axiom (forall a: [int]int, lo: int, hi: int :: lo < hi ==>
  RangeMax(a, lo, hi) ==
    (if a[lo] >= RangeMax(a, lo + 1, hi) then a[lo] else RangeMax(a, lo + 1, hi)));

function LeftPrefix(height: [int]int, maxima: [int]int, end: int) returns (bool) {
  (forall k: int :: 0 <= k && k < end ==> maxima[k] == RangeMax(height, 0, k))
}
function RightSuffix(height: [int]int, maxima: [int]int, start: int, n: int)
  returns (bool) {
  (forall k: int :: start < k && k < n ==> maxima[k] == RangeMax(height, k, n - 1))
}

procedure trap(height: [int]int, heightSize: int) returns (result: int)
  requires heightSize == ArrayLength(height);
  requires 1 <= heightSize && heightSize <= 20000;
  requires (forall i: int :: 0 <= i && i < heightSize ==>
    0 <= height[i] && height[i] <= 100000);
  requires (forall i: int :: 0 <= i && i < heightSize ==> BarWidth(i) == 1);
  ensures result == TrapPrefix(height, heightSize, heightSize);
{
  var n: int;
  var leftMax: [int]int;
  var rightMax: [int]int;
  var i: int;
  var ans: int;

  n := heightSize;
  leftMax[0] := height[0];
  i := 1;
  while (i < n)
    invariant 1 <= i && i <= n;
    invariant LeftPrefix(height, leftMax, i);
    invariant (forall k: int :: 0 <= k && k < i ==>
      0 <= leftMax[k] && leftMax[k] <= 100000 && height[k] <= leftMax[k]);
  {
    leftMax[i] := if leftMax[i - 1] >= height[i] then leftMax[i - 1] else height[i];
    i := i + 1;
  }

  rightMax[n - 1] := height[n - 1];
  i := n - 2;
  while (i >= 0)
    invariant -1 <= i && i <= n - 2;
    invariant RightSuffix(height, rightMax, i, n);
    invariant (forall k: int :: i < k && k < n ==>
      0 <= rightMax[k] && rightMax[k] <= 100000 && height[k] <= rightMax[k]);
  {
    rightMax[i] := if rightMax[i + 1] >= height[i] then rightMax[i + 1] else height[i];
    i := i - 1;
  }

  ans := 0;
  i := 0;
  while (i < n)
    invariant 0 <= i && i <= n;
    invariant LeftPrefix(height, leftMax, n);
    invariant RightSuffix(height, rightMax, -1, n);
    invariant ans == TrapPrefix(height, n, i);
    invariant 0 <= ans && ans <= i * 100000;
  {
    ans := ans + IMin(leftMax[i], rightMax[i]) - height[i];
    i := i + 1;
  }
  result := ans;
}
