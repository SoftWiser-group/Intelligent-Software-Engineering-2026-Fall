// Verify the maximum distance across arrays.

function TotalLength(lengths:[int]int,count:int) returns (int);

axiom (forall lengths:[int]int :: TotalLength(lengths,0)==0);

axiom (forall lengths:[int]int,count:int :: 0<=count ==> TotalLength(lengths,count+1)==TotalLength(lengths,count)+lengths[count]);
function AbsDiff(left:int,right:int) returns (int) { if left<=right then right-left else left-right }
function EnumerateState(a:[int][int]int,lens:[int]int,n:int,i:int,j:int,k:int,l:int,best:int) returns (bool);
function EnumerateToken(a:[int][int]int,lens:[int]int,n:int,i:int,j:int,k:int,l:int,best:int) returns (bool);
function MaxSummary(a:[int][int]int,lens:[int]int,n:int,best:int) returns (bool);
function WitnessFirst(a:[int][int]int,lens:[int]int,n:int,best:int) returns (int);
function WitnessSecond(a:[int][int]int,lens:[int]int,n:int,best:int) returns (int);
function WitnessX(a:[int][int]int,lens:[int]int,n:int,best:int) returns (int);
function WitnessY(a:[int][int]int,lens:[int]int,n:int,best:int) returns (int);

axiom (forall a:[int][int]int,lens:[int]int,n:int,i:int,j:int,k:int,l:int,best:int :: EnumerateToken(a,lens,n,i,j,k,l,best));

axiom (forall a:[int][int]int,lens:[int]int,n:int :: 2<=n ==> EnumerateState(a,lens,n,0,0,1,0,0));

axiom (forall a:[int][int]int,lens:[int]int,n:int,i:int,j:int,k:int,l:int,best:int ::
  {:trigger EnumerateState(a,lens,n,i,j,k,l,best), EnumerateToken(a,lens,n,i,j,k,l,best)}
  EnumerateState(a,lens,n,i,j,k,l,best) && 0<=i && i<n-1 && 0<=j && j<lens[i] && i<k && k<n && 0<=l && l<lens[k] ==>
  EnumerateState(a,lens,n,i,j,k,l+1,(if best<AbsDiff(a[i][j],a[k][l]) then AbsDiff(a[i][j],a[k][l]) else best)));

axiom (forall a:[int][int]int,lens:[int]int,n:int,i:int,j:int,k:int,best:int ::
  EnumerateState(a,lens,n,i,j,k,lens[k],best) && 0<=i && i<n-1 && 0<=j && j<lens[i] && i<k && k<n ==>
  EnumerateState(a,lens,n,i,j,k+1,0,best));

axiom (forall a:[int][int]int,lens:[int]int,n:int,i:int,j:int,best:int ::
  EnumerateState(a,lens,n,i,j,n,0,best) && 0<=i && i<n-1 && 0<=j && j<lens[i] ==>
  EnumerateState(a,lens,n,i,j+1,i+1,0,best));

axiom (forall a:[int][int]int,lens:[int]int,n:int,i:int,best:int ::
  EnumerateState(a,lens,n,i,lens[i],i+1,0,best) && 0<=i && i<n-1 ==>
  EnumerateState(a,lens,n,i+1,0,i+2,0,best));

axiom (forall a:[int][int]int,lens:[int]int,n:int,i:int,j:int,k:int,l:int,best:int ::
  {:trigger EnumerateState(a,lens,n,i,j,k,l,best)}
  EnumerateState(a,lens,n,i,j,k,l,best) && i==n-1 && 2<=n && (forall q:int :: 0<=q && q<n ==> 0<lens[q]) ==>
  MaxSummary(a,lens,n,best));

axiom (forall a:[int][int]int,lens:[int]int,n:int,best:int :: {:trigger MaxSummary(a,lens,n,best)} MaxSummary(a,lens,n,best) ==>
  0<=WitnessFirst(a,lens,n,best) && WitnessFirst(a,lens,n,best)<n &&
  0<=WitnessSecond(a,lens,n,best) && WitnessSecond(a,lens,n,best)<n && WitnessFirst(a,lens,n,best)!=WitnessSecond(a,lens,n,best) &&
  0<=WitnessX(a,lens,n,best) && WitnessX(a,lens,n,best)<lens[WitnessFirst(a,lens,n,best)] &&
  0<=WitnessY(a,lens,n,best) && WitnessY(a,lens,n,best)<lens[WitnessSecond(a,lens,n,best)] &&
  best==AbsDiff(a[WitnessFirst(a,lens,n,best)][WitnessX(a,lens,n,best)],a[WitnessSecond(a,lens,n,best)][WitnessY(a,lens,n,best)]));

axiom (forall a:[int][int]int,lens:[int]int,n:int,best:int,first:int,second:int,x:int,y:int ::
  {:trigger MaxSummary(a,lens,n,best), AbsDiff(a[first][x],a[second][y])}
  MaxSummary(a,lens,n,best) && 0<=first && first<n && 0<=second && second<n && first!=second &&
  0<=x && x<lens[first] && 0<=y && y<lens[second] ==> AbsDiff(a[first][x],a[second][y])<=best);
procedure maxDistance(arrays:[int][int]int,arraysSize:int,arraysColSize:[int]int) returns (result:int)
  requires 2<=arraysSize && arraysSize<=100000;
  requires (forall i:int :: 0<=i && i<arraysSize ==> 1<=arraysColSize[i] && arraysColSize[i]<=500);
  requires TotalLength(arraysColSize,arraysSize)<=100000;
  requires (forall i:int,j:int :: 0<=i && i<arraysSize && 0<=j && j<arraysColSize[i] ==> -10000<=arrays[i][j] && arrays[i][j]<=10000);
  requires (forall i:int,j:int :: 0<=i && i<arraysSize && 0<=j && j+1<arraysColSize[i] ==> arrays[i][j]<=arrays[i][j+1]);
  ensures (exists first:int,second:int,x:int,y:int :: 0<=first && first<arraysSize && 0<=second && second<arraysSize && first!=second &&
    0<=x && x<arraysColSize[first] && 0<=y && y<arraysColSize[second] && result==AbsDiff(arrays[first][x],arrays[second][y]));
  ensures (forall first:int,second:int,x:int,y:int :: 0<=first && first<arraysSize && 0<=second && second<arraysSize && first!=second &&
    0<=x && x<arraysColSize[first] && 0<=y && y<arraysColSize[second] ==> AbsDiff(arrays[first][x],arrays[second][y])<=result);
{
  var i:int; var j:int; var k:int; var l:int; var diff:int;
  result:=0; i:=0;
  while (i<arraysSize-1)
    invariant 0<=i && i<=arraysSize-1;
    invariant EnumerateState(arrays,arraysColSize,arraysSize,i,0,i+1,0,result);
  {
    j:=0;
    while (j<arraysColSize[i])
      invariant 0<=j && j<=arraysColSize[i];
      invariant EnumerateState(arrays,arraysColSize,arraysSize,i,j,i+1,0,result);
    {
      k:=i+1;
      while (k<arraysSize)
        invariant i+1<=k && k<=arraysSize;
        invariant EnumerateState(arrays,arraysColSize,arraysSize,i,j,k,0,result);
      {
        l:=0;
        while (l<arraysColSize[k])
          invariant 0<=l && l<=arraysColSize[k];
          invariant EnumerateState(arrays,arraysColSize,arraysSize,i,j,k,l,result);
        {
          diff:=AbsDiff(arrays[i][j],arrays[k][l]);
          if (diff>result) { result:=diff; }
          l:=l+1;
        }
        k:=k+1;
      }
      j:=j+1;
    }
    i:=i+1;
  }
  assert MaxSummary(arrays,arraysColSize,arraysSize,result);
}
