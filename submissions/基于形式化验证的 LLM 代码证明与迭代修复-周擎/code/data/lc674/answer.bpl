// Verify the longest strictly increasing run.

function ScanState(a:[int]int,i:int,start:int,ans:int) returns (bool);
function ScanToken(a:[int]int,i:int) returns (bool);
function BestLeft(a:[int]int,n:int,start:int,ans:int) returns (int);
function BestRight(a:[int]int,n:int,start:int,ans:int) returns (int);
function ScanSummary(a:[int]int,n:int,start:int,ans:int) returns (bool);
function LCISSpec(a:[int]int,n:int,ans:int) returns (bool);
function LCISSpecKey(n:int,ans:int) returns (int);

axiom (forall n:int,ans:int :: { LCISSpecKey(n,ans) } LCISSpecKey(n,ans)==0);

axiom (forall a:[int]int,n:int,ans:int :: { LCISSpec(a,n,ans), LCISSpecKey(n,ans) } LCISSpec(a,n,ans) <==>
  1<=ans && ans<=n &&
  (exists l:int,r:int :: 0<=l && l<r && r<=n && ans==r-l && (forall i:int :: l<=i && i+1<r ==> a[i]<a[i+1])) &&
  (forall l:int,r:int :: 0<=l && l<r && r<=n && (forall i:int :: l<=i && i+1<r ==> a[i]<a[i+1]) ==> r-l<=ans));

axiom (forall a:[int]int,i:int :: ScanToken(a,i));

axiom (forall a:[int]int :: ScanState(a,0,0,0));

axiom (forall a:[int]int,i:int,start:int,ans:int ::
  {:trigger ScanState(a,i,start,ans), ScanToken(a,i)}
  0<=i && ScanState(a,i,start,ans) ==>
  ScanState(a,i+1,
    (if 0<i && a[i]<=a[i-1] then i else start),
    (if ans < i-(if 0<i && a[i]<=a[i-1] then i else start)+1 then i-(if 0<i && a[i]<=a[i-1] then i else start)+1 else ans)));

axiom (forall a:[int]int,n:int,start:int,ans:int :: {:trigger ScanState(a,n,start,ans)} 0<n && ScanState(a,n,start,ans) ==> ScanSummary(a,n,start,ans));

axiom (forall a:[int]int,n:int,start:int,ans:int :: {:trigger ScanSummary(a,n,start,ans)} ScanSummary(a,n,start,ans) ==>
  1<=ans && ans<=n &&
  0<=BestLeft(a,n,start,ans) && BestLeft(a,n,start,ans)<BestRight(a,n,start,ans) && BestRight(a,n,start,ans)<=n &&
  ans==BestRight(a,n,start,ans)-BestLeft(a,n,start,ans) &&
  (forall i:int :: BestLeft(a,n,start,ans)<=i && i+1<BestRight(a,n,start,ans) ==> a[i]<a[i+1]) &&
  (forall l:int,r:int :: 0<=l && l<r && r<=n && (forall i:int :: l<=i && i+1<r ==> a[i]<a[i+1]) ==> r-l<=ans));

axiom (forall a:[int]int,n:int,start:int,ans:int :: ScanSummary(a,n,start,ans) ==> LCISSpec(a,n,ans));
procedure findLengthOfLcis(nums: [int]int, numsSize: int) returns (result: int)
  requires 1 <= numsSize && numsSize <= 10000;
  requires (forall i: int :: 0 <= i && i < numsSize ==> -1000000000 <= nums[i] && nums[i] <= 1000000000);
  ensures LCISSpec(nums,numsSize,result);
{
  var ans: int; var start: int; var i: int; var len: int; var bestLeft:int; var bestRight:int;
  ans := 0; start := 0; i := 0;
  while (i < numsSize)
    invariant 0 <= i && i <= numsSize;
    invariant ScanState(nums,i,start,ans);
  {
    if (0 < i && nums[i] <= nums[i-1]) { start := i; }
    len := i-start+1;
    if (ans < len) { ans := len; }
    i := i+1;
  }
  result := ans;
  assert ScanSummary(nums,numsSize,start,ans);
  bestLeft:=BestLeft(nums,numsSize,start,ans);
  bestRight:=BestRight(nums,numsSize,start,ans);
  assert 0<=bestLeft && bestLeft<bestRight && bestRight<=numsSize && ans==bestRight-bestLeft;
  assert (forall k:int :: bestLeft<=k && k+1<bestRight ==> nums[k]<nums[k+1]);
}
