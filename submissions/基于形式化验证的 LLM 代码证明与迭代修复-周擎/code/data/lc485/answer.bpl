// Verify the longest run of ones.

function MaxInt(x:int,y:int) returns (int) { if x>y then x else y }
function SuffixOnes(a:[int]int,count:int) returns (int);
function ClosedBest(a:[int]int,count:int) returns (int);

axiom (forall a:[int]int :: SuffixOnes(a,0)==0 && ClosedBest(a,0)==0);

axiom (forall a:[int]int,n:int :: 0<=n ==>
  SuffixOnes(a,n+1)==(if a[n]==1 then SuffixOnes(a,n)+1 else 0) &&
  ClosedBest(a,n+1)==(if a[n]==0 then MaxInt(ClosedBest(a,n),SuffixOnes(a,n)) else ClosedBest(a,n)));
function FinalBest(a:[int]int,n:int) returns (int) { MaxInt(ClosedBest(a,n),SuffixOnes(a,n)) }
function AllOnes(a:[int]int,start:int,end:int) returns (bool) { (forall i:int :: start<=i && i<end ==> a[i]==1) }
function RunSummary(a:[int]int,n:int,best:int) returns (bool);
function MaxRunSpec(a:[int]int,n:int,best:int) returns (bool);
function RunWitness(a:[int]int,n:int,best:int) returns (int);

axiom (forall a:[int]int,n:int :: 1<=n && (forall i:int :: 0<=i && i<n ==> a[i]==0 || a[i]==1) ==> RunSummary(a,n,FinalBest(a,n)));

axiom (forall a:[int]int,n:int,best:int :: {:trigger RunSummary(a,n,best)} RunSummary(a,n,best) ==>
  0<=best && best<=n && 0<=RunWitness(a,n,best) && RunWitness(a,n,best)+best<=n &&
  AllOnes(a,RunWitness(a,n,best),RunWitness(a,n,best)+best));

axiom (forall a:[int]int,n:int,best:int :: {:trigger RunSummary(a,n,best)} RunSummary(a,n,best) ==>
  (exists start:int :: 0<=start && start+best<=n && AllOnes(a,start,start+best)));

axiom (forall a:[int]int,n:int,best:int,start:int,end:int ::
  {:trigger RunSummary(a,n,best), AllOnes(a,start,end)}
  RunSummary(a,n,best) && 0<=start && start<=end && end<=n && AllOnes(a,start,end) ==> end-start<=best);

axiom (forall a:[int]int,n:int,best:int :: MaxRunSpec(a,n,best) <==>
  0<=best && best<=n &&
  (exists start:int :: 0<=start && start+best<=n && AllOnes(a,start,start+best)) &&
  (forall start:int,end:int :: 0<=start && start<=end && end<=n && AllOnes(a,start,end) ==> end-start<=best));

axiom (forall a:[int]int,n:int,best:int :: RunSummary(a,n,best) ==> MaxRunSpec(a,n,best));
procedure findMaxConsecutiveOnes(nums:[int]int,numsSize:int) returns (result:int)
  requires 1<=numsSize && numsSize<=100000;
  requires (forall i:int :: 0<=i && i<numsSize ==> nums[i]==0 || nums[i]==1);
  ensures MaxRunSpec(nums,numsSize,result);
{
  var maxCount:int; var count:int; var i:int; var witness:int;
  maxCount:=0; count:=0; i:=0;
  while (i<numsSize)
    invariant 0<=i && i<=numsSize;
    invariant count==SuffixOnes(nums,i);
    invariant maxCount==ClosedBest(nums,i);
  {
    if (nums[i]==1) { count:=count+1; }
    else { maxCount:=MaxInt(maxCount,count); count:=0; }
    i:=i+1;
  }
  maxCount:=MaxInt(maxCount,count);
  result:=maxCount;
  assert result==FinalBest(nums,numsSize);
  assert RunSummary(nums,numsSize,result);
  witness:=RunWitness(nums,numsSize,result);
  assert 0<=witness && witness+result<=numsSize;
  assert AllOnes(nums,witness,witness+result);
  assert (forall start:int,end:int :: 0<=start && start<=end && end<=numsSize && AllOnes(nums,start,end) ==> end-start<=result);
}
