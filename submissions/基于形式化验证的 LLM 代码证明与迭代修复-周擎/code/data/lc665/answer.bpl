// Verify whether at most one edit restores sorted order.

function Sorted(a: [int]int, n: int) returns (bool) { (forall i: int :: 0 <= i && i + 1 < n ==> a[i] <= a[i+1]) }
function OneChangePossible(a: [int]int, n: int) returns (bool);
function OneChangeKey(n:int) returns (int);

axiom (forall n:int :: { OneChangeKey(n) } OneChangeKey(n)==0);

axiom (forall a:[int]int,n:int :: { OneChangePossible(a,n), OneChangeKey(n) } OneChangePossible(a,n) <==>
  (exists candidate:[int]int,changed:int :: -1<=changed && changed<n &&
    (forall i:int :: 0<=i && i<n && i!=changed ==> candidate[i]==a[i]) && Sorted(candidate,n)));
function CheckState(a:[int]int,n:int,i:int) returns (bool);
function CheckToken(a:[int]int,n:int,i:int) returns (bool);

axiom (forall a:[int]int,n:int,i:int :: CheckToken(a,n,i));

axiom (forall a:[int]int,n:int :: CheckState(a,n,0));

axiom (forall a:[int]int,n:int,i:int :: { CheckState(a,n,i), CheckToken(a,n,i) }
  CheckState(a,n,i) && 0<=i && i<n-1 && a[i]<=a[i+1] ==> CheckState(a,n,i+1));

axiom (forall a: [int]int, n: int, i: int :: 0 <= i && i+1<n && CheckState(a,n,i) && a[i] > a[i+1] ==>
  (OneChangePossible(a,n) <==> (Sorted(a[i := a[i+1]],n) || Sorted(a[i+1 := a[i]],n))));

axiom (forall a: [int]int, n: int :: 0 < n && Sorted(a,n) ==> OneChangePossible(a,n));

axiom (forall a:[int]int,n:int :: 1<=n && CheckState(a,n,n-1) ==> OneChangePossible(a,n));
procedure isSorted(nums: [int]int, numsSize: int) returns (result: int)
  requires 1 <= numsSize;
  ensures result == (if Sorted(nums,numsSize) then 1 else 0);
{
  var i: int;
  i := 1;
  while (i < numsSize)
    invariant 1 <= i && i <= numsSize;
    invariant (forall j: int :: 0 <= j && j + 1 < i ==> nums[j] <= nums[j+1]);
  {
    if (nums[i-1] > nums[i]) { result := 0; return; }
    i := i + 1;
  }
  result := 1;
}
procedure checkPossibility(nums: [int]int, numsSize: int) returns (result: int)
  requires 1 <= numsSize && numsSize <= 10000;
  requires (forall i: int :: 0 <= i && i < numsSize ==> -100000000 <= nums[i] && nums[i] <= 100000000);
  ensures result == (if OneChangePossible(nums,numsSize) then 1 else 0);
{
  var original: [int]int; var work: [int]int; var i: int; var x: int; var y: int; var ok: int;
  original := nums; work := nums; i := 0;
  while (i < numsSize - 1)
    invariant 0 <= i && i <= numsSize - 1;
    invariant work == original;
    invariant CheckState(original,numsSize,i);
  {
    x := work[i]; y := work[i+1];
    if (x > y) {
      work := work[i := y];
      call ok := isSorted(work,numsSize);
      if (ok == 1) { result := 1; return; }
      work := work[i := x];
      work := work[i+1 := x];
      call result := isSorted(work,numsSize);
      return;
    }
    assert CheckToken(original,numsSize,i);
    i := i + 1;
  }
  result := 1;
}
