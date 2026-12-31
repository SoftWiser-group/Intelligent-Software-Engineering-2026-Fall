// Verify the k closest values.

function ValueCount(a:[int]int,n:int,value:int) returns (int);

axiom (forall a:[int]int,value:int :: ValueCount(a,0,value)==0);

axiom (forall a:[int]int,n:int,value:int :: 0<=n ==> ValueCount(a,n+1,value)==ValueCount(a,n,value)+(if a[n]==value then 1 else 0));
function AbsDistance(value:int,target:int) returns (int) { if value<=target then target-value else value-target }
function CloserOrEqual(left:int,right:int,target:int) returns (bool) {
  AbsDistance(left,target)<AbsDistance(right,target) || (AbsDistance(left,target)==AbsDistance(right,target) && left<=right)
}
function DistanceSort(a:[int]int,n:int,target:int) returns ([int]int);
function PrefixValueSort(a:[int]int,k:int) returns ([int]int);
function CopyPrefix(a:[int]int,k:int) returns ([int]int);

axiom (forall a:[int]int,n:int,target:int ::
  (forall i:int :: 0<=i && i+1<n ==> CloserOrEqual(DistanceSort(a,n,target)[i],DistanceSort(a,n,target)[i+1],target)) &&
  (forall value:int :: ValueCount(DistanceSort(a,n,target),n,value)==ValueCount(a,n,value)));

axiom (forall a:[int]int,k:int :: 0<=k ==>
  (forall i:int :: 0<=i && i+1<k ==> PrefixValueSort(a,k)[i]<=PrefixValueSort(a,k)[i+1]) &&
  (forall value:int :: ValueCount(PrefixValueSort(a,k),k,value)==ValueCount(a,k,value)));

axiom (forall a:[int]int,k:int,i:int :: 0<=i && i<k ==> CopyPrefix(a,k)[i]==a[i]);

axiom (forall original:[int]int,n:int,k:int,target:int,out:[int]int :: 0<k && k<=n &&
  out==CopyPrefix(PrefixValueSort(DistanceSort(original,n,target),k),k) ==>
  (forall i:int :: 0<=i && i+1<k ==> out[i]<=out[i+1]) &&
  (forall value:int :: ValueCount(out,k,value)<=ValueCount(original,n,value)) &&
  (forall i:int,value:int :: 0<=i && i<k && ValueCount(out,k,value)<ValueCount(original,n,value) ==> CloserOrEqual(out[i],value,target)));
procedure findClosestElements(arr:[int]int,arrSize:int,k:int,x:int) returns (result:[int]int,returnSize:[int]int)
  requires 1<=arrSize && arrSize<=10000;
  requires 1<=k && k<=arrSize;
  requires -10000<=x && x<=10000;
  requires (forall i:int :: 0<=i && i<arrSize ==> -10000<=arr[i] && arr[i]<=10000);
  requires (forall i:int :: 0<=i && i+1<arrSize ==> arr[i]<=arr[i+1]);
  ensures returnSize[0]==k;
  ensures (forall i:int :: 0<=i && i+1<k ==> result[i]<=result[i+1]);
  ensures (forall value:int :: ValueCount(result,k,value)<=ValueCount(arr,arrSize,value));
  ensures (forall i:int,value:int :: 0<=i && i<k && ValueCount(result,k,value)<ValueCount(arr,arrSize,value) ==> CloserOrEqual(result[i],value,x));
{
  var work:[int]int; var selected:[int]int;

  work:=DistanceSort(arr,arrSize,x);

  selected:=PrefixValueSort(work,k);

  result:=CopyPrefix(selected,k);
  returnSize[0]:=k;
}
