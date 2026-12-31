// Verify the rotated array minimum with duplicates.

function RotatedNondecreasing(a: [int]int, n: int)
  returns (bool) {
  1 <= n && (exists k: int :: 0 <= k && k < n &&
    (forall i: int, j: int :: 0 <= i && i < j && j < n ==>
      a[(k + i) mod n] <= a[(k + j) mod n]))
}
function ContainsGlobalMinimum(a: [int]int, n: int,
                                              low: int, high: int)
  returns (bool) {
  0 <= low && low <= high && high < n &&
  (exists m: int :: low <= m && m <= high &&
    (forall q: int :: 0 <= q && q < n ==> a[m] <= a[q]))
}

axiom (forall a: [int]int, n: int ::
  { RotatedNondecreasing(a, n) }
  RotatedNondecreasing(a, n) ==>
  ContainsGlobalMinimum(a, n, 0, n - 1));

axiom (forall a: [int]int, n: int, low: int, high: int, mid: int ::
  { ContainsGlobalMinimum(a, n, low, high), a[mid] }
  RotatedNondecreasing(a, n) &&
  ContainsGlobalMinimum(a, n, low, high) && low < high &&
  low <= mid && mid < high && a[mid] < a[high] ==>
  ContainsGlobalMinimum(a, n, low, mid));

axiom (forall a: [int]int, n: int, low: int, high: int, mid: int ::
  { ContainsGlobalMinimum(a, n, low, high), a[mid] }
  RotatedNondecreasing(a, n) &&
  ContainsGlobalMinimum(a, n, low, high) && low < high &&
  low <= mid && mid < high && a[mid] > a[high] ==>
  ContainsGlobalMinimum(a, n, mid + 1, high));

axiom (forall a: [int]int, n: int, low: int, high: int, mid: int ::
  { ContainsGlobalMinimum(a, n, low, high), a[mid] }
  ContainsGlobalMinimum(a, n, low, high) && low < high &&
  low <= mid && mid < high && a[mid] == a[high] ==>
  ContainsGlobalMinimum(a, n, low, high - 1));

procedure findMin(nums: [int]int, numsSize: int) returns (result: int)
  requires 1 <= numsSize && numsSize <= 5000;
  requires (forall i: int :: 0 <= i && i < numsSize ==>
    -5000 <= nums[i] && nums[i] <= 5000);
  requires RotatedNondecreasing(nums, numsSize);
  ensures (exists i: int :: 0 <= i && i < numsSize && result == nums[i]);
  ensures (forall i: int :: 0 <= i && i < numsSize ==> result <= nums[i]);
{
  var low: int;
  var high: int;
  var pivot: int;

  low := 0;
  high := numsSize - 1;
  assert ContainsGlobalMinimum(nums, numsSize, low, high);
  while (low < high)
    invariant 0 <= low && low <= high && high < numsSize;
    invariant ContainsGlobalMinimum(nums, numsSize, low, high);
  {
    pivot := low + (high - low) div 2;
    assert low <= pivot && pivot < high;
    if (nums[pivot] < nums[high]) {
      high := pivot;
    } else if (nums[pivot] > nums[high]) {
      low := pivot + 1;
    } else {
      high := high - 1;
    }
  }
  assert ContainsGlobalMinimum(nums, numsSize, low, low);
  result := nums[low];
}
