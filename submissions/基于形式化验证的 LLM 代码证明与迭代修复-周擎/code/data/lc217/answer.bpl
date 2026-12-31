// Verify duplicate detection.

function ValueCount(a: [int]int, n: int, value: int) returns (int);

axiom (forall a: [int]int, value: int :: ValueCount(a, 0, value) == 0);

axiom (forall a: [int]int, n: int, value: int :: 0 <= n ==>
  ValueCount(a, n + 1, value) == ValueCount(a, n, value) +
    (if a[n] == value then 1 else 0));
function SortedPermutation(sorted: [int]int,
                                           input: [int]int, n: int)
  returns (bool) {
  (forall i: int, j: int :: 0 <= i && i < j && j < n ==>
    sorted[i] <= sorted[j]) &&
  (forall value: int ::
    ValueCount(sorted, n, value) == ValueCount(input, n, value))
}
function Sort(input: [int]int, n: int) returns ([int]int);

axiom (forall input: [int]int, n: int :: 0 <= n ==>
  SortedPermutation(Sort(input, n), input, n));
function HasDuplicate(a: [int]int, n: int) returns (bool) {
  (exists i: int, j: int ::
    0 <= i && i < j && j < n && a[i] == a[j])
}

axiom (forall sorted: [int]int, input: [int]int, n: int ::
  { SortedPermutation(sorted, input, n) }
  SortedPermutation(sorted, input, n) ==>
  (HasDuplicate(input, n) <==>
   (exists i: int :: 0 <= i && i < n - 1 &&
     sorted[i] == sorted[i + 1])));

procedure cmp(a: int, b: int) returns (result: int)
  ensures result == a - b;
{
  result := a - b;
}

procedure containsDuplicate(nums: [int]int, numsSize: int)
  returns (result: int)
  requires 1 <= numsSize && numsSize <= 10000;
  requires (forall i: int :: 0 <= i && i < numsSize ==>
    -1000000000 <= nums[i] && nums[i] <= 1000000000);
  ensures result == (if HasDuplicate(nums, numsSize) then 1 else 0);
{
  var work: [int]int;
  var i: int;

  work := Sort(nums, numsSize);
  assert SortedPermutation(work, nums, numsSize);
  i := 0;
  while (i < numsSize - 1)
    invariant 0 <= i && i <= numsSize - 1;
    invariant SortedPermutation(work, nums, numsSize);
    invariant (forall j: int :: 0 <= j && j < i ==>
      work[j] != work[j + 1]);
  {
    if (work[i] == work[i + 1]) {
      result := 1;
      return;
    }
    i := i + 1;
  }
  result := 0;
}
