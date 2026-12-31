// Verify duplicate detection within distance k.

function {:inline true} HasNearbyDuplicate(a: [int]int, n: int, k: int)
  returns (bool) {
  (exists p: int, q: int ::
    0 <= p && p < q && q < n && a[p] == a[q] && q - p <= k)
}

procedure hashFindItem(present: [int]bool, last: [int]int, key: int)
  returns (found: int, value: int)
  ensures found == 0 || found == 1;
  ensures found == 1 ==> present[key] && value == last[key];
  ensures found == 0 ==> !present[key];
{
  if (present[key]) {
    found := 1;
    value := last[key];
  } else {
    found := 0;
    value := 0;
  }
}

procedure hashAddItem(present: [int]bool, last: [int]int,
                      key: int, value: int)
  returns (newPresent: [int]bool, newLast: [int]int)
  ensures newPresent == present[key := true];
  ensures newLast == last[key := value];
{
  newPresent := present;
  newLast := last;
  newPresent[key] := true;
  newLast[key] := value;
}

procedure hashFreeAll(present: [int]bool, last: [int]int)
  returns (newPresent: [int]bool, newLast: [int]int)
  ensures (forall key: int :: !newPresent[key]);
{
  newPresent := (lambda key: int :: false);
  newLast := last;
}

procedure containsNearbyDuplicate(nums: [int]int, numsSize: int, k: int)
  returns (result: int)
  requires 1 <= numsSize && numsSize <= 10000;
  requires (forall i: int :: 0 <= i && i < numsSize ==>
    -1000000000 <= nums[i] && nums[i] <= 1000000000);
  requires 0 <= k && k <= 10000;
  ensures result == (if HasNearbyDuplicate(nums, numsSize, k) then 1 else 0);
{
  var present: [int]bool;
  var last: [int]int;
  var i: int;
  var found: int;
  var entryValue: int;

  present := (lambda key: int :: false);
  last := (lambda key: int :: 0);
  i := 0;
  while (i < numsSize)
    invariant 0 <= i && i <= numsSize;
    invariant (forall value: int ::
      present[value] <==>
      (exists p: int :: 0 <= p && p < i && nums[p] == value));
    invariant (forall value: int :: present[value] ==>
      0 <= last[value] && last[value] < i &&
      nums[last[value]] == value &&
      (forall q: int :: last[value] < q && q < i ==>
        nums[q] != value));
    invariant (forall p: int, q: int ::
      0 <= p && p < q && q < i && nums[p] == nums[q] ==> q - p > k);
  {
    call found, entryValue := hashFindItem(present, last, nums[i]);
    if (found != 0 && i - entryValue <= k) {
      assert 0 <= entryValue && entryValue < i;
      assert nums[entryValue] == nums[i];
      call present, last := hashFreeAll(present, last);
      result := 1;
      return;
    }
    if (found != 0) {
      assert i - last[nums[i]] > k;
      assert (forall p: int :: 0 <= p && p < i &&
        nums[p] == nums[i] ==> i - p > k);
    }
    call present, last :=
      hashAddItem(present, last, nums[i], i);
    i := i + 1;
  }
  call present, last := hashFreeAll(present, last);
  result := 0;
}
