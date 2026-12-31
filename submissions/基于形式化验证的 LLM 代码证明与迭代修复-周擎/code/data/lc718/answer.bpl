// Verify the longest common subarray length.

function MatchLength(a:[int]int,n:int,b:[int]int,m:int,i:int,j:int) returns (int);
function Matches(a:[int]int,b:[int]int,i:int,j:int,len:int) returns (bool) {
  0<=len && (forall k:int :: 0<=k && k<len ==> a[i+k]==b[j+k])
}

axiom (forall a:[int]int,n:int,b:[int]int,m:int,i:int,j:int :: (n<=i || m<=j) ==> MatchLength(a,n,b,m,i,j)==0);

axiom (forall a:[int]int,n:int,b:[int]int,m:int,i:int,j:int :: 0<=i && i<n && 0<=j && j<m ==>
  MatchLength(a,n,b,m,i,j)==(if a[i]==b[j] then MatchLength(a,n,b,m,i+1,j+1)+1 else 0));
function ZeroMatrix(n:int,m:int) returns ([int][int]int);

axiom (forall n:int,m:int,i:int,j:int :: 0<=i && i<=n && 0<=j && j<=m ==> ZeroMatrix(n,m)[i][j]==0);
function BestState(a:[int]int,n:int,b:[int]int,m:int,i:int,j:int,ans:int) returns (bool);
function BestToken(a:[int]int,n:int,b:[int]int,m:int,i:int,j:int,ans:int) returns (bool);

axiom (forall a:[int]int,n:int,b:[int]int,m:int,i:int,j:int,ans:int :: BestToken(a,n,b,m,i,j,ans));

axiom (forall a:[int]int,n:int,b:[int]int,m:int,i:int,j:int,ans:int ::
  {:trigger BestState(a,n,b,m,i,j,ans)}
  0<n && 0<m && i==n-1 && j==m-1 && ans==0 ==> BestState(a,n,b,m,i,j,ans));

axiom (forall a:[int]int,n:int,b:[int]int,m:int,i:int,j:int,ans:int ::
  {:trigger BestState(a,n,b,m,i,j,ans), BestToken(a,n,b,m,i,j,ans)}
  BestState(a,n,b,m,i,j,ans) && 0<=i && i<n && 0<=j && j<m ==>
  BestState(a,n,b,m,i,j-1,(if ans<MatchLength(a,n,b,m,i,j) then MatchLength(a,n,b,m,i,j) else ans)));

axiom (forall a:[int]int,n:int,b:[int]int,m:int,i:int,ans:int :: BestState(a,n,b,m,i,-1,ans) && 0<=i && i<n ==>
  BestState(a,n,b,m,i-1,m-1,ans));
function BestSummary(a:[int]int,n:int,b:[int]int,m:int,ans:int) returns (bool);
function SummaryI(a:[int]int,n:int,b:[int]int,m:int,ans:int) returns (int);
function SummaryJ(a:[int]int,n:int,b:[int]int,m:int,ans:int) returns (int);

axiom (forall a:[int]int,n:int,b:[int]int,m:int,ans:int :: BestState(a,n,b,m,-1,m-1,ans) ==> BestSummary(a,n,b,m,ans));

axiom (forall a:[int]int,n:int,b:[int]int,m:int,ans:int :: {:trigger BestSummary(a,n,b,m,ans)} BestSummary(a,n,b,m,ans) ==>
  0<=ans && ans<=n && ans<=m && 0<=SummaryI(a,n,b,m,ans) && SummaryI(a,n,b,m,ans)+ans<=n &&
  0<=SummaryJ(a,n,b,m,ans) && SummaryJ(a,n,b,m,ans)+ans<=m && Matches(a,b,SummaryI(a,n,b,m,ans),SummaryJ(a,n,b,m,ans),ans));

axiom (forall a:[int]int,n:int,b:[int]int,m:int,ans:int,i:int,j:int,len:int ::
  {:trigger BestSummary(a,n,b,m,ans), Matches(a,b,i,j,len)}
  BestSummary(a,n,b,m,ans) && 0<=i && 0<=j && i+len<=n && j+len<=m && Matches(a,b,i,j,len) ==> len<=ans);
procedure findLength(nums1:[int]int,nums1Size:int,nums2:[int]int,nums2Size:int) returns (result:int)
  requires 1<=nums1Size && nums1Size<=1000;
  requires 1<=nums2Size && nums2Size<=1000;
  requires (forall i:int :: 0<=i && i<nums1Size ==> 0<=nums1[i] && nums1[i]<=100);
  requires (forall i:int :: 0<=i && i<nums2Size ==> 0<=nums2[i] && nums2[i]<=100);
  ensures 0<=result && result<=nums1Size && result<=nums2Size;
  ensures (exists i:int,j:int :: 0<=i && i+result<=nums1Size && 0<=j && j+result<=nums2Size && Matches(nums1,nums2,i,j,result));
  ensures (forall i:int,j:int,len:int :: 0<=i && 0<=j && 0<=len && i+len<=nums1Size && j+len<=nums2Size &&
    Matches(nums1,nums2,i,j,len) ==> len<=result);
{
  var dp:[int][int]int; var ans:int; var i:int; var j:int; var cell:int;
  dp:=ZeroMatrix(nums1Size,nums2Size);
  ans:=0; i:=nums1Size-1;
  assert BestState(nums1,nums1Size,nums2,nums2Size,i,nums2Size-1,ans);
  while (0<=i)
    invariant -1<=i && i<nums1Size;
    invariant (forall c:int :: 0<=c && c<=nums2Size ==> dp[nums1Size][c]==0);
    invariant (forall r:int :: 0<=r && r<=nums1Size ==> dp[r][nums2Size]==0);
    invariant (forall r:int,c:int :: i<r && r<=nums1Size && 0<=c && c<=nums2Size ==> dp[r][c]==MatchLength(nums1,nums1Size,nums2,nums2Size,r,c));
    invariant BestState(nums1,nums1Size,nums2,nums2Size,i,nums2Size-1,ans);
  {
    j:=nums2Size-1;
    while (0<=j)
      invariant -1<=j && j<nums2Size;
      invariant (forall c:int :: 0<=c && c<=nums2Size ==> dp[nums1Size][c]==0);
      invariant (forall r:int :: 0<=r && r<=nums1Size ==> dp[r][nums2Size]==0);
      invariant (forall c:int :: j<c && c<=nums2Size ==> dp[i][c]==MatchLength(nums1,nums1Size,nums2,nums2Size,i,c));
      invariant (forall r:int,c:int :: i<r && r<=nums1Size && 0<=c && c<=nums2Size ==> dp[r][c]==MatchLength(nums1,nums1Size,nums2,nums2Size,r,c));
      invariant BestState(nums1,nums1Size,nums2,nums2Size,i,j,ans);
    {
      if (nums1[i]==nums2[j]) { cell:=dp[i+1][j+1]+1; } else { cell:=0; }
      assert cell==MatchLength(nums1,nums1Size,nums2,nums2Size,i,j);
      dp[i][j]:=cell;
      if (ans<dp[i][j]) { ans:=dp[i][j]; }
      j:=j-1;
    }
    i:=i-1;
  }
  result:=ans;
  assert BestSummary(nums1,nums1Size,nums2,nums2Size,ans);
}
