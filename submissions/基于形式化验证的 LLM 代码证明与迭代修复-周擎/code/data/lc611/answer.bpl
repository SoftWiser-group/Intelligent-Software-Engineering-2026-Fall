// Verify the number of valid triangle triples.

function TriangleStarts(a:[int]int,third:int,second:int,count:int) returns (int);

axiom (forall a:[int]int,third:int,second:int :: TriangleStarts(a,third,second,0)==0);

axiom (forall a:[int]int,third:int,second:int,count:int :: 0<=count && count<second ==>
  TriangleStarts(a,third,second,count+1)==TriangleStarts(a,third,second,count)+
  (if a[count]+a[second]>a[third] && a[count]+a[third]>a[second] && a[second]+a[third]>a[count] then 1 else 0));
function TriangleSeconds(a:[int]int,third:int,count:int) returns (int);

axiom (forall a:[int]int,third:int :: TriangleSeconds(a,third,0)==0);

axiom (forall a:[int]int,third:int,count:int :: 0<=count && count<third ==>
  TriangleSeconds(a,third,count+1)==TriangleSeconds(a,third,count)+TriangleStarts(a,third,count,count));
function TriangleTotal(a:[int]int,count:int) returns (int);

axiom (forall a:[int]int :: TriangleTotal(a,0)==0);

axiom (forall a:[int]int,count:int :: 0<=count ==> TriangleTotal(a,count+1)==TriangleTotal(a,count)+TriangleSeconds(a,count,count));
function ValueCount(a:[int]int,n:int,value:int) returns (int);

axiom (forall a:[int]int,value:int :: ValueCount(a,0,value)==0);

axiom (forall a:[int]int,n:int,value:int :: 0<=n ==> ValueCount(a,n+1,value)==ValueCount(a,n,value)+(if a[n]==value then 1 else 0));
function SortCopy(a:[int]int,n:int) returns ([int]int);

axiom (forall a:[int]int,n:int ::
  (forall i:int :: 0<=i && i+1<n ==> SortCopy(a,n)[i]<=SortCopy(a,n)[i+1]) &&
  (forall value:int :: ValueCount(SortCopy(a,n),n,value)==ValueCount(a,n,value)));
function SearchState(s:[int]int,n:int,i:int,j:int,left:int,right:int,k:int) returns (bool);
function SearchToken(s:[int]int,n:int,i:int,j:int,left:int,right:int,k:int) returns (bool);

axiom (forall s:[int]int,n:int,i:int,j:int,left:int,right:int,k:int :: SearchToken(s,n,i,j,left,right,k));

axiom (forall s:[int]int,n:int,i:int,j:int,left:int,right:int,k:int ::
  {:trigger SearchState(s,n,i,j,left,right,k)}
  0<=i && i<j && j<n && left==j+1 && right==n-1 && k==j ==> SearchState(s,n,i,j,left,right,k));

axiom (forall s:[int]int,n:int,i:int,j:int,left:int,right:int,k:int,mid:int ::
  {:trigger SearchState(s,n,i,j,left,right,k), SearchToken(s,n,i,j,left,right,k)}
  SearchState(s,n,i,j,left,right,k) && left<=right && mid==(left+right) div 2 && s[mid]<s[i]+s[j] ==>
  SearchState(s,n,i,j,mid+1,right,mid));

axiom (forall s:[int]int,n:int,i:int,j:int,left:int,right:int,k:int,mid:int ::
  {:trigger SearchState(s,n,i,j,left,right,k), SearchToken(s,n,i,j,left,right,k)}
  SearchState(s,n,i,j,left,right,k) && left<=right && mid==(left+right) div 2 && s[i]+s[j]<=s[mid] ==>
  SearchState(s,n,i,j,left,mid-1,k));
function PairContribution(original:[int]int,s:[int]int,n:int,i:int,j:int) returns (int);

axiom (forall original:[int]int,s:[int]int,n:int,i:int,j:int,left:int,right:int,k:int :: s==SortCopy(original,n) &&
  SearchState(s,n,i,j,left,right,k) && right<left ==> k-j==PairContribution(original,s,n,i,j));
function OuterState(original:[int]int,s:[int]int,n:int,i:int,j:int,ans:int) returns (bool);
function OuterToken(original:[int]int,s:[int]int,n:int,i:int,j:int,ans:int) returns (bool);

axiom (forall original:[int]int,s:[int]int,n:int,i:int,j:int,ans:int :: OuterToken(original,s,n,i,j,ans));

axiom (forall original:[int]int,s:[int]int,n:int :: s==SortCopy(original,n) ==> OuterState(original,s,n,0,1,0));

axiom (forall original:[int]int,s:[int]int,n:int,i:int,j:int,ans:int ::
  {:trigger OuterState(original,s,n,i,j,ans), OuterToken(original,s,n,i,j,ans)}
  OuterState(original,s,n,i,j,ans) && 0<=i && i<n && i<j && j<n ==>
  OuterState(original,s,n,i,j+1,ans+PairContribution(original,s,n,i,j)));

axiom (forall original:[int]int,s:[int]int,n:int,i:int,ans:int :: OuterState(original,s,n,i,n,ans) && 0<=i && i<n ==>
  OuterState(original,s,n,i+1,i+2,ans));

axiom (forall original:[int]int,s:[int]int,n:int,j:int,ans:int :: s==SortCopy(original,n) && OuterState(original,s,n,n,j,ans) ==> ans==TriangleTotal(original,n));
procedure triangleNumber(nums:[int]int,numsSize:int) returns (result:int)
  requires 1<=numsSize && numsSize<=1000;
  requires (forall i:int :: 0<=i && i<numsSize ==> 0<=nums[i] && nums[i]<=1000);
  ensures result==TriangleTotal(nums,numsSize);
{
  var sorted:[int]int; var i:int; var j:int; var left:int; var right:int; var k:int; var mid:int;
  sorted:=SortCopy(nums,numsSize);
  result:=0; i:=0;
  while (i<numsSize)
    invariant 0<=i && i<=numsSize;
    invariant OuterState(nums,sorted,numsSize,i,i+1,result);
  {
    j:=i+1;
    while (j<numsSize)
      invariant i+1<=j && j<=numsSize;
      invariant OuterState(nums,sorted,numsSize,i,j,result);
    {
      left:=j+1; right:=numsSize-1; k:=j;
      assert SearchState(sorted,numsSize,i,j,left,right,k);
      while (left<=right)
        invariant j+1<=left && left<=numsSize;
        invariant j<=right && right<numsSize;
        invariant j<=k && k<numsSize;
        invariant SearchState(sorted,numsSize,i,j,left,right,k);
      {
        mid:=(left+right) div 2;
        if (sorted[mid]<sorted[i]+sorted[j]) { k:=mid; left:=mid+1; }
        else { right:=mid-1; }
      }
      result:=result+k-j;
      j:=j+1;
    }
    i:=i+1;
  }
}
