// Verify the target index in a rotated array.

function StrictRotation(nums: [int]int, n: int) returns (bool) {
  (exists base: [int]int, shift: int ::
    0 <= shift && shift < n &&
    (forall i: int :: 0 <= i && i + 1 < n ==> base[i] < base[i + 1]) &&
    (forall j: int :: 0 <= j && j < n ==>
      nums[j] == base[(j + shift) mod n]))
}

function RotationPivot(nums: [int]int, n: int) returns (int);

axiom (forall nums: [int]int, n: int :: 0 < n && StrictRotation(nums, n) ==>
  0 <= RotationPivot(nums, n) && RotationPivot(nums, n) < n);

axiom (forall nums: [int]int, n: int, i: int ::
  0 < n && StrictRotation(nums, n) &&
  0 <= i && i < RotationPivot(nums, n) ==> nums[n - 1] < nums[i]);

axiom (forall nums: [int]int, n: int, i: int ::
  0 < n && StrictRotation(nums, n) &&
  RotationPivot(nums, n) <= i && i < n - 1 ==> nums[i] < nums[n - 1]);

axiom (forall nums: [int]int, n: int, i: int, j: int ::
  0 < n && StrictRotation(nums, n) &&
  0 <= i && i < j && j < RotationPivot(nums, n) ==> nums[i] < nums[j]);

axiom (forall nums: [int]int, n: int, i: int, j: int ::
  0 < n && StrictRotation(nums, n) &&
  RotationPivot(nums, n) <= i && i < j && j < n ==> nums[i] < nums[j]);

function RangeStrict(nums: [int]int, left: int, right: int) returns (bool) {
  (forall i: int, j: int :: left < i && i < j && j < right ==>
    nums[i] < nums[j])
}

procedure findMin(nums: [int]int, numsSize: int) returns (result: int)
  requires 1 <= numsSize;
  requires StrictRotation(nums, numsSize);
  ensures result == RotationPivot(nums, numsSize);
  ensures 0 <= result && result < numsSize;
{
  var left: int;
  var right: int;
  var mid: int;

  left := -1;
  right := numsSize - 1;
  while (left + 1 < right)
    invariant -1 <= left && left < right && right < numsSize;
    invariant left < RotationPivot(nums, numsSize);
    invariant RotationPivot(nums, numsSize) <= right;
  {
    mid := left + (right - left) div 2;
    if (nums[mid] < nums[numsSize - 1]) {
      right := mid;
    } else {
      left := mid;
    }
  }
  result := right;
}

procedure lowerBound(nums: [int]int, n: int, initialLeft: int,
                     initialRight: int, target: int) returns (result: int)
  requires -1 <= initialLeft && initialLeft < initialRight && initialRight <= n;
  requires RangeStrict(nums, initialLeft, initialRight);
  requires initialRight < n ||
    (initialRight == n && initialLeft < n - 1 && target <= nums[n - 1]);
  requires initialRight == n || nums[initialRight] != target;
  ensures result == -1 ||
    (initialLeft < result && result < initialRight && nums[result] == target);
  ensures result == -1 <==>
    (forall k: int :: initialLeft < k && k < initialRight ==>
      nums[k] != target);
{
  var left: int;
  var right: int;
  var mid: int;

  left := initialLeft;
  right := initialRight;
  while (left + 1 < right)
    invariant initialLeft <= left && left < right && right <= initialRight;
    invariant (forall k: int :: initialLeft < k && k <= left ==>
      nums[k] < target);
    invariant (forall k: int :: right <= k && k < initialRight ==>
      target <= nums[k]);
  {
    mid := left + (right - left) div 2;
    if (nums[mid] >= target) {
      right := mid;
    } else {
      left := mid;
    }
  }
  assert right < n;
  if (nums[right] == target) {
    result := right;
  } else {
    result := -1;
  }
}

procedure search(nums: [int]int, numsSize: int, target: int)
  returns (result: int)
  requires 1 <= numsSize && numsSize <= 5000;
  requires (forall i: int :: 0 <= i && i < numsSize ==>
    -10000 <= nums[i] && nums[i] <= 10000);
  requires (forall i: int, j: int :: 0 <= i && i < j && j < numsSize ==>
    nums[i] != nums[j]);
  requires StrictRotation(nums, numsSize);
  requires -10000 <= target && target <= 10000;
  ensures ((exists i: int :: 0 <= i && i < numsSize && nums[i] == target) &&
      0 <= result && result < numsSize && nums[result] == target) ||
    ((forall i: int :: 0 <= i && i < numsSize ==> nums[i] != target) &&
      result == -1);
{
  var pivot: int;

  call pivot := findMin(nums, numsSize);
  if (target > nums[numsSize - 1]) {
    assert RangeStrict(nums, -1, pivot);
    assert nums[pivot] != target;
    call result := lowerBound(nums, numsSize, -1, pivot, target);
    return;
  }
  assert RangeStrict(nums, pivot - 1, numsSize);
  call result := lowerBound(nums, numsSize, pivot - 1, numsSize, target);
}
