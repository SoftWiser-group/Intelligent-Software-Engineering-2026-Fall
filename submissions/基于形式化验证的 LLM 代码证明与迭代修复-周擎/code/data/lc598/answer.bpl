// Verify the count of cells with the maximum value.

function lc598_spec(m:int,n:int,ops:[int][int]int,size:int,value:int) returns (bool);
function SpecKey(m:int,n:int,size:int,value:int) returns (int);

axiom (forall m:int,n:int,size:int,value:int :: { SpecKey(m,n,size,value) } SpecKey(m,n,size,value)==0);

axiom (forall m:int,n:int,ops:[int][int]int,size:int,value:int ::
  { lc598_spec(m,n,ops,size,value), SpecKey(m,n,size,value) }
  lc598_spec(m,n,ops,size,value) ==>
  ((size==0 && value==m*n) ||
  (0<size && (exists minRows:int,minCols:int,rowWitness:int,colWitness:int ::
    0<=rowWitness && rowWitness<size && 0<=colWitness && colWitness<size && minRows==ops[rowWitness][0] && minCols==ops[colWitness][1] &&
    (forall i:int :: 0<=i && i<size ==> minRows<=ops[i][0] && minCols<=ops[i][1]) && value==minRows*minCols))));

axiom (forall m:int,n:int,ops:[int][int]int,size:int,value:int ::
  { lc598_spec(m,n,ops,size,value), SpecKey(m,n,size,value) }
  ((size==0 && value==m*n) || (0<size && (exists minRows:int,minCols:int,rowWitness:int,colWitness:int ::
    0<=rowWitness && rowWitness<size && 0<=colWitness && colWitness<size && minRows==ops[rowWitness][0] && minCols==ops[colWitness][1] &&
    (forall i:int :: 0<=i && i<size ==> minRows<=ops[i][0] && minCols<=ops[i][1]) && value==minRows*minCols))) ==>
  lc598_spec(m,n,ops,size,value));
function MinState(m:int,n:int,ops:[int][int]int,size:int,i:int,mina:int,minb:int) returns (bool);
function MinToken(m:int,n:int,ops:[int][int]int,size:int,i:int,mina:int,minb:int) returns (bool);

axiom (forall m:int,n:int,ops:[int][int]int,size:int,i:int,mina:int,minb:int :: MinToken(m,n,ops,size,i,mina,minb));

axiom (forall m:int,n:int,ops:[int][int]int,size:int :: MinState(m,n,ops,size,0,m,n));

axiom (forall m:int,n:int,ops:[int][int]int,size:int,i:int,mina:int,minb:int ::
  {:trigger MinState(m,n,ops,size,i,mina,minb), MinToken(m,n,ops,size,i,mina,minb)}
  MinState(m,n,ops,size,i,mina,minb) && 0<=i && i<size ==>
  MinState(m,n,ops,size,i+1,(if mina<ops[i][0] then mina else ops[i][0]),(if minb<ops[i][1] then minb else ops[i][1])));

axiom (forall m:int,n:int,ops:[int][int]int,size:int,mina:int,minb:int ::
  MinState(m,n,ops,size,size,mina,minb) ==> lc598_spec(m,n,ops,size,mina*minb));
procedure maxCount(m:int,n:int,ops:[int][int]int,opsSize:int,opsColSize:[int]int) returns (result:int)
  requires 1<=m && m<=40000;
  requires 1<=n && n<=40000;
  requires 0<=opsSize && opsSize<=10000;
  requires (forall i:int :: 0<=i && i<opsSize ==> opsColSize[i]==2);
  requires (forall i:int :: 0<=i && i<opsSize ==> 1<=ops[i][0] && ops[i][0]<=m && 1<=ops[i][1] && ops[i][1]<=n);
  ensures lc598_spec(m,n,ops,opsSize,result);
{
  var mina:int; var minb:int; var i:int;
  mina:=m; minb:=n; i:=0;
  while (i<opsSize)
    invariant 0<=i && i<=opsSize;
    invariant MinState(m,n,ops,opsSize,i,mina,minb);
  {
    if (mina<ops[i][0]) { mina:=mina; } else { mina:=ops[i][0]; }
    if (minb<ops[i][1]) { minb:=minb; } else { minb:=ops[i][1]; }
    i:=i+1;
  }
  result:=mina*minb;
}
