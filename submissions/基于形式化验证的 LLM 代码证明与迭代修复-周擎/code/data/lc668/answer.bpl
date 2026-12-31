// Verify the kth smallest multiplication table entry.

function RowLE(row:int,columns:int,value:int) returns (int) { if value<0 then 0 else if value div row<columns then value div row else columns }
function TableLE(rows:int,columns:int,value:int) returns (int);

axiom (forall columns:int,value:int :: TableLE(0,columns,value)==0);

axiom (forall rows:int,columns:int,value:int ::
  {:trigger TableLE(rows+1,columns,value), RowLE(rows+1,columns,value)}
  0<=rows ==> TableLE(rows+1,columns,value)==TableLE(rows,columns,value)+RowLE(rows+1,columns,value));
function CountState(m:int,n:int,x:int,i:int) returns (int);
function CountToken(m:int,n:int,x:int,i:int) returns (bool);

axiom (forall m:int,n:int,x:int,i:int :: CountToken(m,n,x,i));

axiom (forall m:int,n:int,x:int,i:int :: {:trigger CountState(m,n,x,i)} 0<n && i==x div n+1 ==> CountState(m,n,x,i)==(x div n)*n);

axiom (forall m:int,n:int,x:int,i:int ::
  {:trigger CountState(m,n,x,i), CountToken(m,n,x,i)}
  0<n && x div n+1<=i && i<=m ==> CountState(m,n,x,i+1)==CountState(m,n,x,i)+x div i);

axiom (forall m:int,n:int,x:int,i:int :: {:trigger CountState(m,n,x,i)} 0<m && 0<n && 0<=x && x<=m*n && i==m+1 ==> CountState(m,n,x,i)==TableLE(m,n,x));
function RankWindow(m:int,n:int,k:int,left:int,right:int) returns (bool);
function RankKey(m:int,n:int,k:int,left:int,right:int) returns (int);
function RankResult(m:int,n:int,k:int,value:int) returns (bool);
function RankResultKey(m:int,n:int,k:int,value:int) returns (int);

axiom (forall m:int,n:int,k:int,left:int,right:int :: { RankKey(m,n,k,left,right) } RankKey(m,n,k,left,right)==0);

axiom (forall m:int,n:int,k:int,value:int :: { RankResultKey(m,n,k,value) } RankResultKey(m,n,k,value)==0);

axiom (forall m:int,n:int,k:int,value:int :: { RankResult(m,n,k,value), RankResultKey(m,n,k,value) } RankResult(m,n,k,value) <==>
  (exists row:int,column:int :: 1<=row && row<=m && 1<=column && column<=n && value==row*column) &&
  TableLE(m,n,value-1)<k && k<=TableLE(m,n,value));

axiom (forall m:int,n:int,k:int,left:int,right:int :: {:trigger RankWindow(m,n,k,left,right)}
  0<m && 0<n && 0<k && k<=m*n && left==1 && right==m*n ==> RankWindow(m,n,k,left,right));

axiom (forall m:int,n:int,k:int,left:int,right:int :: { RankWindow(m,n,k,left,right), RankKey(m,n,k,left,right) }
  RankWindow(m,n,k,left,right) && left<right && k<=TableLE(m,n,left+(right-left) div 2) ==>
  RankWindow(m,n,k,left,left+(right-left) div 2));

axiom (forall m:int,n:int,k:int,left:int,right:int :: { RankWindow(m,n,k,left,right), RankKey(m,n,k,left,right) }
  RankWindow(m,n,k,left,right) && left<right && TableLE(m,n,left+(right-left) div 2)<k ==>
  RankWindow(m,n,k,left+(right-left) div 2+1,right));

axiom (forall m:int,n:int,k:int,left:int,right:int :: {:trigger RankWindow(m,n,k,left,right)}
  RankWindow(m,n,k,left,right) && left==right ==> RankResult(m,n,k,left));
procedure lc668_count_le(m:int,n:int,x:int) returns (count:int)
  requires 0<m && 0<n && 0<=x && x<=m*n;
  ensures count==TableLE(m,n,x);
{
  var i:int;
  count:=(x div n)*n;
  i:=x div n+1;
  assert count==CountState(m,n,x,i);
  while (i<=m)
    invariant x div n+1<=i && i<=m+1;
    invariant count==CountState(m,n,x,i);
  {
    assert CountToken(m,n,x,i);
    count:=count+x div i;
    i:=i+1;
  }
}
procedure findKthNumber(m:int,n:int,k:int) returns (result:int)
  requires 1<=m && m<=30000;
  requires 1<=n && n<=30000;
  requires 1<=k && k<=m*n;
  ensures RankResult(m,n,k,result);
{
  var left:int; var right:int; var x:int; var count:int;
  left:=1; right:=m*n;
  assert RankWindow(m,n,k,left,right);
  while (left<right)
    invariant 1<=left && left<=right && right<=m*n;
    invariant RankWindow(m,n,k,left,right);
  {
    x:=left+(right-left) div 2;
    call count:=lc668_count_le(m,n,x);
    assert RankKey(m,n,k,left,right)==0;
    if (count>=k) { right:=x; } else { left:=x+1; }
  }
  result:=left;
}
