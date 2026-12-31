// Verify the indices of a pair with the target sum.

procedure twoSum(numbers: [int]int, numbersSize: int, target: int,
                 inReturnSize: [int]int)
  returns (result: [int]int, returnSize: [int]int)
  requires 2 <= numbersSize && numbersSize <= 30000;
  requires (forall i: int :: 0 <= i && i < numbersSize ==>
    -1000 <= numbers[i] && numbers[i] <= 1000);
  requires (forall i: int, j: int ::
    0 <= i && i < j && j < numbersSize ==> numbers[i] <= numbers[j]);
  requires -1000 <= target && target <= 1000;
  requires (exists i: int, j: int ::
    0 <= i && i < j && j < numbersSize &&
    numbers[i] + numbers[j] == target);
  requires (forall i: int, j: int, p: int, q: int ::
    0 <= i && i < j && j < numbersSize &&
    0 <= p && p < q && q < numbersSize &&
    numbers[i] + numbers[j] == target &&
    numbers[p] + numbers[q] == target ==> i == p && j == q);
  ensures returnSize[0] == 2;
  ensures 1 <= result[0] && result[0] < result[1] &&
    result[1] <= numbersSize;
  ensures numbers[result[0] - 1] + numbers[result[1] - 1] == target;
{
  var ret: [int]int;
  var i: int;
  var low: int;
  var high: int;
  var mid: int;

  returnSize := inReturnSize;
  returnSize[0] := 2;
  i := 0;
  while (i < numbersSize)
    invariant 0 <= i && i <= numbersSize;
    invariant (forall p: int, q: int ::
      0 <= p && p < i && p < q && q < numbersSize ==>
      numbers[p] + numbers[q] != target);
  {
    low := i + 1;
    high := numbersSize - 1;
    while (low <= high)
      invariant i + 1 <= low && low <= numbersSize;
      invariant i <= high && high < numbersSize;
      invariant low <= high + 1;
      invariant (forall j: int :: i < j && j < low ==>
        numbers[j] < target - numbers[i]);
      invariant (forall j: int :: high < j && j < numbersSize ==>
        numbers[j] > target - numbers[i]);
    {
      mid := (high - low) div 2 + low;
      assert low <= mid && mid <= high;
      if (numbers[mid] == target - numbers[i]) {
        ret[0] := i + 1;
        ret[1] := mid + 1;
        result := ret;
        return;
      } else if (numbers[mid] > target - numbers[i]) {
        high := mid - 1;
      } else {
        low := mid + 1;
      }
    }
    assert (forall j: int :: i < j && j < numbersSize ==>
      numbers[i] + numbers[j] != target);
    i := i + 1;
  }

  ret[0] := -1;
  ret[1] := -1;
  result := ret;
}
