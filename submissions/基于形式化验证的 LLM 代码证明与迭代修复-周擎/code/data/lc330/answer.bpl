// Verify the minimum additions for subset sum coverage.

function SelectedSum(a: [int]int, take: [int]bool, k: int) returns (int);

axiom (forall a: [int]int, take: [int]bool ::
  SelectedSum(a, take, 0) == 0);

axiom (forall a: [int]int, take: [int]bool, k: int :: 0 < k ==>
  SelectedSum(a, take, k) == SelectedSum(a, take, k - 1) +
    (if take[k - 1] then a[k - 1] else 0));
function ValidPatches(patches: [int]int, m: int, limit: int) returns (bool) {
  0 <= m && (forall i: int :: 0 <= i && i < m ==>
    1 <= patches[i] && patches[i] <= limit)
}
function Covers(a: [int]int, size: int, patches: [int]int,
                m: int, limit: int) returns (bool) {
  (forall target: int :: 1 <= target && target <= limit ==>
    (exists useNums: [int]bool, usePatches: [int]bool ::
      SelectedSum(a, useNums, size) +
      SelectedSum(patches, usePatches, m) == target))
}
function GreedyInput(a: [int]int, size: int, limit: int) returns (bool) {
  1 <= size && 1 <= limit &&
  (forall i: int :: 0 <= i && i < size ==> 1 <= a[i]) &&
  (forall i: int :: 0 <= i && i + 1 < size ==> a[i] <= a[i + 1])
}
function GreedyCoverageState(a: [int]int, size: int, limit: int,
                             index: int, frontier: int,
                             patches: [int]int, count: int) returns (bool);

axiom (forall a: [int]int, size: int, limit: int, patches: [int]int ::
  GreedyInput(a, size, limit) ==>
  GreedyCoverageState(a, size, limit, 0, 1, patches, 0));

axiom (forall a: [int]int, size: int, limit: int, index: int,
              frontier: int, patches: [int]int, count: int ::
  GreedyCoverageState(a, size, limit, index, frontier, patches, count) &&
  index < size && a[index] <= frontier ==>
  GreedyCoverageState(a, size, limit, index + 1,
    frontier + a[index], patches, count));

axiom (forall a: [int]int, size: int, limit: int, index: int,
              frontier: int, patches: [int]int, count: int ::
  GreedyCoverageState(a, size, limit, index, frontier, patches, count) &&
  (index >= size || a[index] > frontier) && frontier <= limit ==>
  GreedyCoverageState(a, size, limit, index, 2 * frontier,
    patches[count := frontier], count + 1));

axiom (forall a: [int]int, size: int, limit: int, index: int,
              frontier: int, patches: [int]int, count: int ::
  GreedyCoverageState(a, size, limit, index, frontier, patches, count) ==>
  0 <= index && index <= size && 1 <= frontier && 0 <= count);

axiom (forall a: [int]int, size: int, limit: int, index: int,
              frontier: int, patches: [int]int, count: int ::
  GreedyCoverageState(a, size, limit, index, frontier, patches, count) &&
  frontier > limit ==>
  ValidPatches(patches, count, limit) &&
  Covers(a, size, patches, count, limit));

axiom (forall a: [int]int, size: int, limit: int, index: int,
              frontier: int, patches: [int]int, count: int,
              m: int, other: [int]int ::
  GreedyCoverageState(a, size, limit, index, frontier, patches, count) &&
  frontier > limit && 0 <= m && m < count ==>
  !(ValidPatches(other, m, limit) && Covers(a, size, other, m, limit)));

procedure minPatches(nums: [int]int, numsSize: int, n: int)
  returns (result: int)
  requires 1 <= numsSize && numsSize <= 1000;
  requires (forall i: int :: 0 <= i && i < numsSize ==>
    1 <= nums[i] && nums[i] <= 10000);
  requires (forall i: int :: 0 <= i && i + 1 < numsSize ==>
    nums[i] <= nums[i + 1]);
  requires 1 <= n && n <= 2147483647;
  ensures 0 <= result;
  ensures (exists patches: [int]int ::
    ValidPatches(patches, result, n) &&
    Covers(nums, numsSize, patches, result, n));
  ensures (forall m: int, patches: [int]int ::
    0 <= m && m < result ==>
    !(ValidPatches(patches, m, n) &&
      Covers(nums, numsSize, patches, m, n)));
{
  var patches: int;
  var x: int;
  var index: int;
  var patchValues: [int]int;

  patches := 0;
  x := 1;
  index := 0;
  assert GreedyInput(nums, numsSize, n);
  assert GreedyCoverageState(nums, numsSize, n,
    index, x, patchValues, patches);
  while (x <= n)
    invariant GreedyCoverageState(nums, numsSize, n,
      index, x, patchValues, patches);
    invariant 0 <= index && index <= numsSize;
    invariant 1 <= x && 0 <= patches;
  {
    if (index < numsSize && nums[index] <= x) {
      x := x + nums[index];
      index := index + 1;
    } else {
      patchValues[patches] := x;
      x := x * 2;
      patches := patches + 1;
    }
  }
  result := patches;
}
