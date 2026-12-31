// Verify increasing triplet detection.

function PrefixMin(a: [int]int, i: int) returns (int);

axiom (forall a: [int]int :: PrefixMin(a, 0) == a[0]);

axiom (forall a: [int]int, i: int :: 1 <= i ==>
  PrefixMin(a, i) ==
    (if PrefixMin(a, i - 1) <= a[i] then PrefixMin(a, i - 1) else a[i]));
function SuffixMax(a: [int]int, n: int, i: int) returns (int);

axiom (forall a: [int]int, n: int :: 1 <= n ==>
  SuffixMax(a, n, n - 1) == a[n - 1]);

axiom (forall a: [int]int, n: int, i: int :: 0 <= i && i < n - 1 ==>
  SuffixMax(a, n, i) ==
    (if SuffixMax(a, n, i + 1) >= a[i]
     then SuffixMax(a, n, i + 1) else a[i]));
function HasTriplet(a: [int]int, n: int) returns (bool) {
  (exists i: int, j: int, k: int ::
    0 <= i && i < j && j < k && k < n &&
    a[i] < a[j] && a[j] < a[k])
}

axiom (forall a: [int]int, n: int :: 3 <= n ==>
  (HasTriplet(a, n) <==>
   (exists j: int :: 1 <= j && j < n - 1 &&
     a[j] > PrefixMin(a, j - 1) &&
     a[j] < SuffixMax(a, n, j + 1))));

procedure increasingTriplet(nums: [int]int, numsSize: int)
  returns (result: int)
  requires 1 <= numsSize && numsSize <= 500000;
  requires (forall i: int :: 0 <= i && i < numsSize ==>
    -2147483648 <= nums[i] && nums[i] <= 2147483647);
  ensures result == 0 || result == 1;
  ensures (result == 1) <==> HasTriplet(nums, numsSize);
{
  var leftMin: [int]int;
  var rightMax: [int]int;
  var i: int;

  if (numsSize < 3) {
    result := 0;
    return;
  }
  leftMin[0] := nums[0];
  i := 1;
  while (i < numsSize)
    invariant 1 <= i && i <= numsSize;
    invariant (forall k: int :: 0 <= k && k < i ==>
      leftMin[k] == PrefixMin(nums, k));
  {
    if (leftMin[i - 1] > nums[i]) {
      leftMin[i] := nums[i];
    } else {
      leftMin[i] := leftMin[i - 1];
    }
    i := i + 1;
  }

  rightMax[numsSize - 1] := nums[numsSize - 1];
  i := numsSize - 2;
  while (i >= 0)
    invariant -1 <= i && i <= numsSize - 2;
    invariant (forall k: int :: i < k && k < numsSize ==>
      rightMax[k] == SuffixMax(nums, numsSize, k));
  {
    if (rightMax[i + 1] < nums[i]) {
      rightMax[i] := nums[i];
    } else {
      rightMax[i] := rightMax[i + 1];
    }
    i := i - 1;
  }

  i := 1;
  while (i < numsSize - 1)
    invariant 1 <= i && i <= numsSize - 1;
    invariant (forall j: int :: 1 <= j && j < i ==>
      !(nums[j] > PrefixMin(nums, j - 1) &&
        nums[j] < SuffixMax(nums, numsSize, j + 1)));
  {
    if (nums[i] > leftMin[i - 1] && nums[i] < rightMax[i + 1]) {
      result := 1;
      return;
    }
    i := i + 1;
  }
  result := 0;
}
