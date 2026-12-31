// Verify reachability of the last index.

function Reach(a: [int]int, n: int, target: int, steps: int) returns (bool);

axiom (forall a: [int]int, n: int, target: int ::
  Reach(a, n, target, 0) <==> target == 0);

axiom (forall a: [int]int, n: int, target: int, steps: int :: steps > 0 ==>
  (Reach(a, n, target, steps) <==>
    (0 <= target && target < n &&
     (exists prev: int :: 0 <= prev && prev < target &&
       Reach(a, n, prev, steps - 1) &&
       1 <= target - prev && target - prev <= a[prev]))));

function ReachByIndex(a: [int]int, n: int, target: int) returns (bool);

axiom (forall a: [int]int, n: int, target: int ::
  ReachByIndex(a, n, target) <==>
    (exists steps: int :: 0 <= steps && steps <= target &&
      Reach(a, n, target, steps)));

axiom (forall a: [int]int, n: int, prev: int, target: int ::
  0 <= prev && prev < target && target < n &&
  ReachByIndex(a, n, prev) && target - prev <= a[prev] ==>
  ReachByIndex(a, n, target));

function JumpBarrier(a: [int]int, n: int, cut: int) returns (bool);

axiom (forall a: [int]int, n: int, cut: int ::
  JumpBarrier(a, n, cut) <==>
    (1 <= cut && cut < n &&
     (forall k: int :: 0 <= k && k < cut ==> k + a[k] < cut)));

axiom (forall a: [int]int, n: int, cut: int, target: int, steps: int ::
  JumpBarrier(a, n, cut) && cut <= target && target < n && 0 <= steps ==>
  !Reach(a, n, target, steps));

procedure canJump(nums: [int]int, numsSize: int) returns (result: int)
  requires 1 <= numsSize && numsSize <= 10000;
  requires (forall i: int :: 0 <= i && i < numsSize ==>
    0 <= nums[i] && nums[i] <= 100000);
  ensures result == (if (exists m: int :: 0 <= m && m <= numsSize - 1 &&
    Reach(nums, numsSize, numsSize - 1, m)) then 1 else 0);
{
  var mx: int;
  var i: int;

  mx := 0;
  i := 0;
  while (i < numsSize)
    invariant 0 <= i && i <= numsSize;
    invariant 0 <= mx;
    invariant i <= mx + 1;
    invariant (forall k: int :: 0 <= k && k < i ==> k + nums[k] <= mx);
    invariant (forall target: int :: 0 <= target && target < numsSize &&
      target <= mx ==> ReachByIndex(nums, numsSize, target));
  {
    if (i > mx) {
      assert 1 <= i && i < numsSize;
      assert (forall k: int :: 0 <= k && k < i ==> k + nums[k] < i);
      assert JumpBarrier(nums, numsSize, i);
      assert !(exists m: int :: 0 <= m && m <= numsSize - 1 &&
        Reach(nums, numsSize, numsSize - 1, m));
      result := 0;
      return;
    }

    assert ReachByIndex(nums, numsSize, i);
    if (i + nums[i] > mx) {
      mx := i + nums[i];
    } else {
      mx := mx;
    }
    i := i + 1;
  }

  assert ReachByIndex(nums, numsSize, numsSize - 1);
  result := 1;
}
