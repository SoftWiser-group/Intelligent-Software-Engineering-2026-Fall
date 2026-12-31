// Verify the unpaired element in a sorted array.

function ValueCount(A: [int]int, n: int, value: int) returns (int);

axiom (forall A: [int]int, value: int :: ValueCount(A, 0, value) == 0);

axiom (forall A: [int]int, n: int, value: int :: 0 <= n ==> ValueCount(A, n + 1, value) == ValueCount(A, n, value) + (if A[n] == value then 1 else 0));
function lc540_xor1(mid: int) returns (int) { if mid mod 2 == 0 then mid + 1 else mid - 1 }
function lc540_window(a: [int]int, n: int, low: int, high: int) returns (bool);

axiom (forall a: [int]int, n: int, low:int, high:int ::
  {:trigger lc540_window(a,n,low,high)}
  1<=n && low==0 && high==n-1 ==> lc540_window(a,n,low,high));

axiom (forall a: [int]int, n: int, low: int, high: int, mid: int ::
  lc540_window(a, n, low, high) && low <= mid && mid < high && a[mid] == a[lc540_xor1(mid)] ==>
  lc540_window(a, n, mid + 1, high));

axiom (forall a: [int]int, n: int, low: int, high: int, mid: int ::
  lc540_window(a, n, low, high) && low <= mid && mid < high && a[mid] != a[lc540_xor1(mid)] ==>
  lc540_window(a, n, low, mid));

axiom (forall a: [int]int, n: int, p: int :: lc540_window(a, n, p, p) ==> ValueCount(a, n, a[p]) == 1);

procedure singleNonDuplicate(in_nums: [int]int, in_numsSize: int) returns (result: int)
  requires 1 <= in_numsSize && in_numsSize <= 100000;
  requires (forall i: int :: 0 <= i && i < in_numsSize ==> 0 <= in_nums[i] && in_nums[i] <= 100000);
  requires (forall i: int :: 0 <= i && i + 1 < in_numsSize ==> in_nums[i] <= in_nums[i + 1]);
  requires (exists uniqueIndex: int :: 0 <= uniqueIndex && uniqueIndex < in_numsSize && ValueCount(in_nums, in_numsSize, in_nums[uniqueIndex]) == 1 && (forall i: int :: 0 <= i && i < in_numsSize && in_nums[i] != in_nums[uniqueIndex] ==> ValueCount(in_nums, in_numsSize, in_nums[i]) == 2));
  ensures ValueCount(in_nums, in_numsSize, result) == 1;
{
  var low: int; var high: int; var mid: int;
  low := 0; high := in_numsSize - 1;
  while (low < high)
    invariant 0 <= low && low <= high && high < in_numsSize;
    invariant lc540_window(in_nums, in_numsSize, low, high);
  {
    mid := (high - low) div 2 + low;
    if (in_nums[mid] == in_nums[lc540_xor1(mid)]) { low := mid + 1; } else { high := mid; }
  }
  result := in_nums[low];
}
