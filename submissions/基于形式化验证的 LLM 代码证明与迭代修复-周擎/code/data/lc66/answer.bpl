// Verify decimal array incrementation.

function DigitsValue(a: [int]int, n: int) returns (int);

axiom (forall a: [int]int, n: int :: n == 0 ==> DigitsValue(a, n) == 0);

axiom (forall a: [int]int, n: int :: n > 0 ==>
  DigitsValue(a, n) == 10 * DigitsValue(a, n - 1) + a[n - 1]);

function {:inline true} ValidDigits(a: [int]int, n: int) returns (bool) {
  1 <= n && a[0] != 0 &&
  (forall j: int :: 0 <= j && j < n ==> 0 <= a[j] && a[j] <= 9)
}
function {:inline true} AllNine(a: [int]int, n: int) returns (bool) {
  (forall j: int :: 0 <= j && j < n ==> a[j] == 9)
}
function {:inline true} CarryState(a: [int]int, n: int, i: int)
  returns ([int]int) {
  (lambda j: int :: if 0 <= j && j < n
                    then (if j <= i then a[j] else 0)
                    else a[j])
}
function {:inline true} PlusOneAt(a: [int]int, n: int, k: int)
  returns ([int]int) {
  CarryState(a, n, k)[k := a[k] + 1]
}
function {:inline true} IsOneZero(a: [int]int, n: int) returns (bool) {
  1 <= n && a[0] == 1 &&
  (forall j: int :: 0 < j && j < n ==> a[j] == 0)
}

axiom (forall a: [int]int, n: int, k: int ::
  ValidDigits(a, n) && 0 <= k && k < n && a[k] < 9 &&
  (forall j: int :: k < j && j < n ==> a[j] == 9) ==>
  DigitsValue(PlusOneAt(a, n, k), n) == DigitsValue(a, n) + 1);

axiom (forall a: [int]int, b: [int]int, n: int ::
  ValidDigits(a, n) && AllNine(a, n) && IsOneZero(b, n + 1) ==>
  DigitsValue(b, n + 1) == DigitsValue(a, n) + 1);

procedure plusOne(digits: [int]int, digitsSize: int,
                  inReturnSize: [int]int)
  returns (result: [int]int, returnSize: [int]int)
  requires 1 <= digitsSize && digitsSize <= 100;
  requires (forall i: int :: 0 <= i && i < digitsSize ==>
    0 <= digits[i] && digits[i] <= 9);
  requires digits[0] != 0;
  requires DigitsValue(digits, digitsSize) == DigitsValue(digits, digitsSize);
  ensures DigitsValue(result, returnSize[0]) ==
    DigitsValue(digits, digitsSize) + 1;
  ensures returnSize[0] >= 1;
  ensures (forall j: int :: 0 <= j && j < returnSize[0] ==>
    0 <= result[j] && result[j] <= 9);
  ensures returnSize[0] == 1 || result[0] != 0;
  ensures DigitsValue(result, returnSize[0]) ==
    DigitsValue(result, returnSize[0]);
  ensures AllNine(digits, digitsSize) ==>
    returnSize[0] == digitsSize + 1 && result[0] == 1 &&
    (forall i: int :: 0 < i && i < returnSize[0] ==> result[i] == 0);
  ensures (exists k: int :: 0 <= k && k < digitsSize && digits[k] != 9 &&
    (forall i: int :: k < i && i < digitsSize ==> digits[i] == 9)) ==>
    (exists k: int :: 0 <= k && k < digitsSize && digits[k] != 9 &&
      (forall i: int :: k < i && i < digitsSize ==> digits[i] == 9) &&
      returnSize[0] == digitsSize &&
      (forall i: int :: 0 <= i && i < k ==> result[i] == digits[i]) &&
      result[k] == digits[k] + 1 &&
      (forall i: int :: k < i && i < digitsSize ==> result[i] == 0));
{
  var work: [int]int;
  var i: int;

  work := digits;
  returnSize := inReturnSize;
  i := digitsSize - 1;
  while (i >= 0)
    invariant -1 <= i && i < digitsSize;
    invariant work == CarryState(digits, digitsSize, i);
    invariant (forall j: int :: i < j && j < digitsSize ==> digits[j] == 9);
  {
    work[i] := work[i] + 1;
    if (work[i] != 10) {
      assert digits[i] != 9;
      assert digits[i] < 9;
      assert work == PlusOneAt(digits, digitsSize, i);
      returnSize[0] := digitsSize;
      result := work;
      assert DigitsValue(result, returnSize[0]) ==
        DigitsValue(digits, digitsSize) + 1;
      assert (forall j: int :: 0 <= j && j < returnSize[0] ==>
        0 <= result[j] && result[j] <= 9);
      assert result[0] != 0;
      return;
    }
    if (work[i] == 10) {
      work[i] := 0;
    }
    i := i - 1;
  }

  assert AllNine(digits, digitsSize);
  result := (lambda j: int :: 0);
  result[0] := 1;
  returnSize[0] := digitsSize + 1;
  assert IsOneZero(result, digitsSize + 1);
}
