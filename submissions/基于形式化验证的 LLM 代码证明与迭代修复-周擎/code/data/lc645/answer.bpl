// Verify the duplicate and missing values.

function ValueCount(a:[int]int,n:int,value:int) returns (int);

axiom (forall a:[int]int,value:int :: ValueCount(a,0,value)==0);

axiom (forall a:[int]int,n:int,value:int :: 0<=n ==> ValueCount(a,n+1,value)==ValueCount(a,n,value)+(if a[n]==value then 1 else 0));
function SortCopy(a:[int]int,n:int) returns ([int]int);

axiom (forall a:[int]int,n:int ::
  (forall i:int :: 0<=i && i+1<n ==> SortCopy(a,n)[i]<=SortCopy(a,n)[i+1]) &&
  (forall value:int :: ValueCount(SortCopy(a,n),n,value)==ValueCount(a,n,value)));
function Corrupt(a:[int]int,n:int) returns (bool) {
  (exists duplicate:int,missing:int :: 1<=duplicate && duplicate<=n && 1<=missing && missing<=n && duplicate!=missing &&
    ValueCount(a,n,duplicate)==2 && ValueCount(a,n,missing)==0 &&
    (forall value:int :: 1<=value && value<=n && value!=duplicate && value!=missing ==> ValueCount(a,n,value)==1))
}
function ErrorState(original:[int]int,sorted:[int]int,n:int,i:int,prev:int,out:[int]int) returns (bool);
function ErrorToken(original:[int]int,sorted:[int]int,n:int,i:int,prev:int,out:[int]int) returns (bool);

axiom (forall original:[int]int,sorted:[int]int,n:int,i:int,prev:int,out:[int]int :: ErrorToken(original,sorted,n,i,prev,out));

axiom (forall original:[int]int,sorted:[int]int,n:int,out:[int]int :: sorted==SortCopy(original,n) ==> ErrorState(original,sorted,n,0,0,out));

axiom (forall original:[int]int,sorted:[int]int,n:int,i:int,prev:int,out:[int]int ::
  {:trigger ErrorState(original,sorted,n,i,prev,out), ErrorToken(original,sorted,n,i,prev,out)}
  ErrorState(original,sorted,n,i,prev,out) && 0<=i && i<n && sorted[i]==prev ==>
  ErrorState(original,sorted,n,i+1,sorted[i],out[0:=prev]));

axiom (forall original:[int]int,sorted:[int]int,n:int,i:int,prev:int,out:[int]int ::
  {:trigger ErrorState(original,sorted,n,i,prev,out), ErrorToken(original,sorted,n,i,prev,out)}
  ErrorState(original,sorted,n,i,prev,out) && 0<=i && i<n && sorted[i]!=prev && 1<sorted[i]-prev ==>
  ErrorState(original,sorted,n,i+1,sorted[i],out[1:=prev+1]));

axiom (forall original:[int]int,sorted:[int]int,n:int,i:int,prev:int,out:[int]int ::
  {:trigger ErrorState(original,sorted,n,i,prev,out), ErrorToken(original,sorted,n,i,prev,out)}
  ErrorState(original,sorted,n,i,prev,out) && 0<=i && i<n && sorted[i]!=prev && sorted[i]-prev<=1 ==>
  ErrorState(original,sorted,n,i+1,sorted[i],out));
function ErrorSummary(original:[int]int,n:int,out:[int]int) returns (bool);

axiom (forall original:[int]int,sorted:[int]int,n:int,prev:int,out:[int]int ::
  Corrupt(original,n) && sorted==SortCopy(original,n) && ErrorState(original,sorted,n,n,prev,out) ==>
  ErrorSummary(original,n,(if sorted[n-1]!=n then out[1:=n] else out)));

axiom (forall original:[int]int,n:int,out:[int]int :: ErrorSummary(original,n,out) ==>
  1<=out[0] && out[0]<=n && ValueCount(original,n,out[0])==2 &&
  1<=out[1] && out[1]<=n && ValueCount(original,n,out[1])==0 &&
  (forall value:int :: 1<=value && value<=n && value!=out[0] && value!=out[1] ==> ValueCount(original,n,value)==1));
procedure findErrorNums(nums:[int]int,numsSize:int) returns (result:[int]int,returnSize:[int]int)
  requires 2<=numsSize && numsSize<=10000;
  requires (forall i:int :: 0<=i && i<numsSize ==> 1<=nums[i] && nums[i]<=numsSize);
  requires Corrupt(nums,numsSize);
  ensures returnSize[0]==2;
  ensures 1<=result[0] && result[0]<=numsSize && ValueCount(nums,numsSize,result[0])==2;
  ensures 1<=result[1] && result[1]<=numsSize && ValueCount(nums,numsSize,result[1])==0;
  ensures (forall value:int :: 1<=value && value<=numsSize && value!=result[0] && value!=result[1] ==> ValueCount(nums,numsSize,value)==1);
{
  var sorted:[int]int; var prev:int; var i:int; var curr:int;
  returnSize[0]:=2;
  sorted:=SortCopy(nums,numsSize);
  prev:=0; i:=0;
  while (i<numsSize)
    invariant 0<=i && i<=numsSize;
    invariant ErrorState(nums,sorted,numsSize,i,prev,result);
  {
    curr:=sorted[i];
    if (curr==prev) { result[0]:=prev; }
    else { if (curr-prev>1) { result[1]:=prev+1; } }
    prev:=curr;
    i:=i+1;
  }
  if (sorted[numsSize-1]!=numsSize) { result[1]:=numsSize; }
  assert ErrorSummary(nums,numsSize,result);
}
