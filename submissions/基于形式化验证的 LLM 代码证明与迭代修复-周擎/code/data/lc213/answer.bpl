// Verify the maximum nonadjacent sum on a circle.

function ValidCircularSelection(selected: [int]bool, n: int) returns (bool) {
  1 <= n && (n == 1 ||
    (forall i: int :: 0 <= i && i < n ==>
      !(selected[i] && selected[(i + 1) mod n])))
}
function SelectedSum(a: [int]int, selected: [int]bool, n: int)
  returns (int);

axiom (forall a: [int]int, selected: [int]bool ::
  SelectedSum(a, selected, 0) == 0);

axiom (forall a: [int]int, selected: [int]bool, n: int :: 0 <= n ==>
  SelectedSum(a, selected, n + 1) ==
    SelectedSum(a, selected, n) +
      (if selected[n] then a[n] else 0));

function LinearRob(a: [int]int, start: int, i: int) returns (int);

axiom (forall a: [int]int, start: int ::
  LinearRob(a, start, start) == a[start]);

axiom (forall a: [int]int, start: int ::
  LinearRob(a, start, start + 1) ==
    (if a[start] >= a[start + 1] then a[start] else a[start + 1]));

axiom (forall a: [int]int, start: int, i: int :: start + 2 <= i ==>
  LinearRob(a, start, i) ==
    (if LinearRob(a, start, i - 2) + a[i] >= LinearRob(a, start, i - 1)
     then LinearRob(a, start, i - 2) + a[i]
     else LinearRob(a, start, i - 1)));

function CircularRobValue(a: [int]int, n: int) returns (int) {
  if n == 1 then a[0]
  else if n == 2 then (if a[0] >= a[1] then a[0] else a[1])
  else (if LinearRob(a, 0, n - 2) >= LinearRob(a, 1, n - 1)
        then LinearRob(a, 0, n - 2) else LinearRob(a, 1, n - 1))
}

axiom (forall a: [int]int, n: int :: 1 <= n ==>
  (exists selected: [int]bool ::
    ValidCircularSelection(selected, n) &&
    CircularRobValue(a, n) == SelectedSum(a, selected, n)));

axiom (forall a: [int]int, selected: [int]bool, n: int ::
  1 <= n && ValidCircularSelection(selected, n) ==>
  CircularRobValue(a, n) >= SelectedSum(a, selected, n));

procedure robRange(nums: [int]int, start: int, end: int)
  returns (result: int)
  requires 0 <= start && start + 1 <= end;
  ensures result == LinearRob(nums, start, end);
{
  var first: int;
  var second: int;
  var temp: int;
  var i: int;

  first := nums[start];
  if (nums[start] >= nums[start + 1]) {
    second := nums[start];
  } else {
    second := nums[start + 1];
  }
  i := start + 2;
  while (i <= end)
    invariant start + 2 <= i && i <= end + 1;
    invariant first == LinearRob(nums, start, i - 2);
    invariant second == LinearRob(nums, start, i - 1);
  {
    temp := second;
    if (first + nums[i] >= second) {
      second := first + nums[i];
    } else {
      second := second;
    }
    first := temp;
    i := i + 1;
  }
  result := second;
}

procedure rob(nums: [int]int, numsSize: int) returns (result: int)
  requires 1 <= numsSize && numsSize <= 100;
  requires (forall i: int :: 0 <= i && i < numsSize ==>
    0 <= nums[i] && nums[i] <= 1000);
  ensures (exists selected: [int]bool ::
    ValidCircularSelection(selected, numsSize) &&
    result == SelectedSum(nums, selected, numsSize));
  ensures (forall selected: [int]bool ::
    ValidCircularSelection(selected, numsSize) ==>
    result >= SelectedSum(nums, selected, numsSize));
{
  var firstRange: int;
  var secondRange: int;

  if (numsSize == 1) {
    result := nums[0];
  } else if (numsSize == 2) {
    if (nums[0] >= nums[1]) {
      result := nums[0];
    } else {
      result := nums[1];
    }
  } else {
    call firstRange := robRange(nums, 0, numsSize - 2);
    call secondRange := robRange(nums, 1, numsSize - 1);
    if (firstRange >= secondRange) {
      result := firstRange;
    } else {
      result := secondRange;
    }
  }
  assert result == CircularRobValue(nums, numsSize);
}
