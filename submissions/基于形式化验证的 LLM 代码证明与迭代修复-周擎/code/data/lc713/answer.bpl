// Verify the number of subarrays with product below k.

function RangeProduct(a:[int]int,left:int,right:int) returns (int);
function RangeKey(left:int,right:int) returns (int);

axiom (forall left:int,right:int :: { RangeKey(left,right) } RangeKey(left,right)==0);

axiom (forall a:[int]int,left:int :: RangeProduct(a,left,left)==1);

axiom (forall a:[int]int,left:int,right:int :: { RangeProduct(a,left,right+1), RangeKey(left,right) } left<=right ==> RangeProduct(a,left,right+1)==RangeProduct(a,left,right)*a[right]);
function GoodStarts(a:[int]int,limit:int,right:int,count:int) returns (int);
function GoodKey(phase:int,count:int) returns (int);

axiom (forall phase:int,count:int :: { GoodKey(phase,count) } GoodKey(phase,count)==0);

axiom (forall a:[int]int,limit:int,right:int :: GoodStarts(a,limit,right,0)==0);

axiom (forall a:[int]int,limit:int,right:int,count:int :: { GoodStarts(a,limit,right,count+1), GoodKey(0,count) } 0<=count && count<right ==>
  GoodStarts(a,limit,right,count+1)==GoodStarts(a,limit,right,count)+(if RangeProduct(a,count,right)<limit then 1 else 0));
function GoodSubarrays(a:[int]int,limit:int,count:int) returns (int);

axiom (forall a:[int]int,limit:int :: GoodSubarrays(a,limit,0)==0);

axiom (forall a:[int]int,limit:int,count:int :: { GoodSubarrays(a,limit,count+1), GoodKey(1,count) } 0<=count ==>
  GoodSubarrays(a,limit,count+1)==GoodSubarrays(a,limit,count)+GoodStarts(a,limit,count+1,count+1));

axiom (forall a:[int]int,n:int :: 0<=n && (forall i:int :: 0<=i && i<n ==> 0<a[i]) ==> GoodSubarrays(a,0,n)==0);
function LogOf(value:int) returns (real);
function LogSum(a:[int]int,count:int) returns (real);
function LogKey(count:int) returns (int);

axiom (forall count:int :: { LogKey(count) } LogKey(count)==0);
function Epsilon() returns (real);

axiom Epsilon()==0.0000000001;

axiom (forall a:[int]int :: LogSum(a,0)==0.0);

axiom (forall a:[int]int,count:int :: { LogSum(a,count+1), LogKey(count) } 0<=count ==> LogSum(a,count+1)==LogSum(a,count)+LogOf(a[count]));

axiom (forall a:[int]int,n:int,limit:int,j:int,mid:int,base:real :: 0<limit && 0<=mid && mid<=j+1 && j<n &&
  (forall q:int :: 0<=q && q<n ==> 1<=a[q] && a[q]<=1000) ==>
  (base+LogSum(a,mid) > base+LogSum(a,j+1)-LogOf(limit)+Epsilon() <==> RangeProduct(a,mid,j+1)<limit));
function BinaryState(a:[int]int,n:int,limit:int,j:int,base:real,l:int,r:int,idx:int) returns (bool);
function BinaryKey(n:int,limit:int,j:int,l:int,r:int,idx:int) returns (int);

axiom (forall n:int,limit:int,j:int,l:int,r:int,idx:int :: { BinaryKey(n,limit,j,l,r,idx) } BinaryKey(n,limit,j,l,r,idx)==0);

axiom (forall a:[int]int,n:int,limit:int,j:int,base:real,l:int,r:int,idx:int :: {:trigger BinaryState(a,n,limit,j,base,l,r,idx)} 0<=j && j<n && l==0 && r==j+1 && idx==j+1 ==> BinaryState(a,n,limit,j,base,l,r,idx));

axiom (forall a:[int]int,n:int,limit:int,j:int,base:real,l:int,r:int,idx:int ::
  {:trigger BinaryState(a,n,limit,j,base,l,r,idx), BinaryKey(n,limit,j,l,r,idx)}
  BinaryState(a,n,limit,j,base,l,r,idx) && l<=r && RangeProduct(a,(l+r) div 2,j+1)<limit ==>
  BinaryState(a,n,limit,j,base,l,(l+r) div 2-1,(l+r) div 2));

axiom (forall a:[int]int,n:int,limit:int,j:int,base:real,l:int,r:int,idx:int ::
  {:trigger BinaryState(a,n,limit,j,base,l,r,idx), BinaryKey(n,limit,j,l,r,idx)}
  BinaryState(a,n,limit,j,base,l,r,idx) && l<=r && limit<=RangeProduct(a,(l+r) div 2,j+1) ==>
  BinaryState(a,n,limit,j,base,(l+r) div 2+1,r,idx));

axiom (forall a:[int]int,n:int,limit:int,j:int,base:real,l:int,r:int,idx:int :: 0<limit && BinaryState(a,n,limit,j,base,l,r,idx) && r<l ==>
  j+1-idx==GoodStarts(a,limit,j+1,j+1));
procedure lc713_build_prefix(nums:[int]int,numsSize:int,base:real) returns (logPrefix:[int]real)
  requires 1<=numsSize;
  ensures (forall q:int :: 0<=q && q<=numsSize ==> logPrefix[q]==base+LogSum(nums,q));
{
  var i:int;
  logPrefix[0]:=base;
  i:=0;
  while (i<numsSize)
    invariant 0<=i && i<=numsSize;
    invariant (forall q:int :: 0<=q && q<=i ==> logPrefix[q]==base+LogSum(nums,q));
  {
    assert LogKey(i)==0;
    logPrefix[i+1]:=logPrefix[i]+LogOf(nums[i]);
    i:=i+1;
  }
}
procedure lc713_count_ending(nums:[int]int,numsSize:int,k:int,j:int,base:real,logPrefix:[int]real,logk:real) returns (add:int)
  requires 0<k && 0<=j && j<numsSize;
  requires (forall q:int :: 0<=q && q<numsSize ==> 1<=nums[q] && nums[q]<=1000);
  requires (forall q:int :: 0<=q && q<=numsSize ==> logPrefix[q]==base+LogSum(nums,q));
  requires logk==LogOf(k);
  ensures add==GoodStarts(nums,k,j+1,j+1);
{
  var l:int; var r:int; var idx:int; var mid:int; var val:real;
  l:=0; r:=j+1; idx:=j+1;
  val:=logPrefix[j+1]-logk+Epsilon();
  while (l<=r)
    invariant 0<=l && l<=j+2;
    invariant -1<=r && r<=j+1;
    invariant 0<=idx && idx<=j+1;
    invariant BinaryState(nums,numsSize,k,j,base,l,r,idx);
  {
    mid:=(l+r) div 2;
    assert BinaryKey(numsSize,k,j,l,r,idx)==0;
    if (logPrefix[mid]>val) {
      assert RangeProduct(nums,mid,j+1)<k;
      idx:=mid; r:=mid-1;
    }
    else {
      assert k<=RangeProduct(nums,mid,j+1);
      l:=mid+1;
    }
  }
  add:=j+1-idx;
}
procedure numSubarrayProductLessThanK(nums:[int]int,numsSize:int,k:int) returns (result:int)
  requires 1<=numsSize && numsSize<=30000;
  requires (forall i:int :: 0<=i && i<numsSize ==> 1<=nums[i] && nums[i]<=1000);
  requires 0<=k && k<=1000000;
  ensures result==GoodSubarrays(nums,k,numsSize);
{
  var logPrefix:[int]real; var base:real; var logk:real;
  var j:int; var add:int;
  if (k==0) { result:=0; return; }
  base:=logPrefix[0];
  call logPrefix:=lc713_build_prefix(nums,numsSize,base);
  logk:=LogOf(k); result:=0; j:=0;
  while (j<numsSize)
    invariant 0<=j && j<=numsSize;
    invariant result==GoodSubarrays(nums,k,j);
  {
    call add:=lc713_count_ending(nums,numsSize,k,j,base,logPrefix,logk);
    assert GoodKey(1,j)==0;
    result:=result+add;
    j:=j+1;
  }
}
