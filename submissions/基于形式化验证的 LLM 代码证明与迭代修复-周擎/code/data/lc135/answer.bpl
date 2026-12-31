// Verify the minimum candy allocation.

function ValidCandy(ratings: [int]int, n: int, allocation: [int]int)
  returns (bool) {
  (forall i: int :: 0 <= i && i < n ==> allocation[i] >= 1) &&
  (forall i: int :: 1 <= i && i < n ==>
    (ratings[i] > ratings[i - 1] ==> allocation[i] > allocation[i - 1]) &&
    (ratings[i] < ratings[i - 1] ==> allocation[i] < allocation[i - 1]))
}
function ArraySum(a: [int]int, n: int) returns (int);

axiom (forall a: [int]int :: ArraySum(a, 0) == 0);

axiom (forall a: [int]int, n: int :: 0 <= n ==>
  ArraySum(a, n + 1) == ArraySum(a, n) + a[n]);

function LeftCandy(ratings: [int]int, i: int) returns (int);

axiom (forall ratings: [int]int :: LeftCandy(ratings, 0) == 1);

axiom (forall ratings: [int]int, i: int :: 1 <= i ==>
  LeftCandy(ratings, i) ==
    (if ratings[i] > ratings[i - 1]
     then LeftCandy(ratings, i - 1) + 1 else 1));

function RightCandy(ratings: [int]int, n: int, i: int) returns (int);

axiom (forall ratings: [int]int, n: int :: 1 <= n ==>
  RightCandy(ratings, n, n - 1) == 1);

axiom (forall ratings: [int]int, n: int, i: int ::
  0 <= i && i < n - 1 ==>
  RightCandy(ratings, n, i) ==
    (if ratings[i] > ratings[i + 1]
     then RightCandy(ratings, n, i + 1) + 1 else 1));

function {:inline true} CandyAt(ratings: [int]int, n: int, i: int)
  returns (int) {
  if LeftCandy(ratings, i) >= RightCandy(ratings, n, i)
  then LeftCandy(ratings, i) else RightCandy(ratings, n, i)
}
function CandySuffix(ratings: [int]int, n: int, i: int) returns (int);

axiom (forall ratings: [int]int, n: int ::
  CandySuffix(ratings, n, n) == 0);

axiom (forall ratings: [int]int, n: int, i: int ::
  0 <= i && i < n ==>
  CandySuffix(ratings, n, i) ==
    CandyAt(ratings, n, i) + CandySuffix(ratings, n, i + 1));

axiom (forall ratings: [int]int, n: int, i: int ::
  1 <= n && 0 <= i && i < n ==>
  1 <= LeftCandy(ratings, i) && LeftCandy(ratings, i) <= n &&
  1 <= RightCandy(ratings, n, i) && RightCandy(ratings, n, i) <= n);

axiom (forall ratings: [int]int, n: int, i: int ::
  1 <= n && n <= 20000 && 0 <= i && i <= n ==>
  0 <= CandySuffix(ratings, n, i) &&
  CandySuffix(ratings, n, i) <= 400000000);

axiom (forall ratings: [int]int, n: int :: 1 <= n ==>
  (exists allocation: [int]int ::
    ValidCandy(ratings, n, allocation) &&
    CandySuffix(ratings, n, 0) == ArraySum(allocation, n)));

axiom (forall ratings: [int]int, n: int, allocation: [int]int ::
  1 <= n && ValidCandy(ratings, n, allocation) ==>
  CandySuffix(ratings, n, 0) <= ArraySum(allocation, n));

procedure candy(ratings: [int]int, ratingsSize: int) returns (result: int)
  requires 1 <= ratingsSize && ratingsSize <= 20000;
  requires (forall i: int :: 0 <= i && i < ratingsSize ==>
    0 <= ratings[i] && ratings[i] <= 20000);
  ensures (exists allocation: [int]int ::
    ValidCandy(ratings, ratingsSize, allocation) &&
    result == ArraySum(allocation, ratingsSize));
  ensures (forall allocation: [int]int ::
    ValidCandy(ratings, ratingsSize, allocation) ==>
    result <= ArraySum(allocation, ratingsSize));
{
  var left: [int]int;
  var i: int;
  var right: int;
  var ret: int;

  i := 0;
  while (i < ratingsSize)
    invariant 0 <= i && i <= ratingsSize;
    invariant (forall k: int :: 0 <= k && k < i ==>
      left[k] == LeftCandy(ratings, k));
  {
    if (i > 0 && ratings[i] > ratings[i - 1]) {
      left[i] := left[i - 1] + 1;
    } else {
      left[i] := 1;
    }
    i := i + 1;
  }

  right := 0;
  ret := 0;
  i := ratingsSize - 1;
  while (i >= 0)
    invariant -1 <= i && i < ratingsSize;
    invariant (forall k: int :: 0 <= k && k < ratingsSize ==>
      left[k] == LeftCandy(ratings, k));
    invariant ret == CandySuffix(ratings, ratingsSize, i + 1);
    invariant i < ratingsSize - 1 ==>
      right == RightCandy(ratings, ratingsSize, i + 1);
    invariant 0 <= ret && ret <= 400000000;
    invariant 0 <= right && right <= ratingsSize;
  {
    if (i < ratingsSize - 1 && ratings[i] > ratings[i + 1]) {
      right := right + 1;
    } else {
      right := 1;
    }
    assert right == RightCandy(ratings, ratingsSize, i);
    if (left[i] >= right) {
      ret := ret + left[i];
    } else {
      ret := ret + right;
    }
    assert ret == CandySuffix(ratings, ratingsSize, i);
    i := i - 1;
  }
  result := ret;
}
