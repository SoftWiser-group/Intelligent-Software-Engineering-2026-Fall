// Verify the final codeword length.

function ReachMap(bits:[int]int) returns ([int]int);

axiom (forall bits:[int]int :: ReachMap(bits)[0]==1);

axiom (forall bits:[int]int,p:int :: 1<=p ==> ReachMap(bits)[p]==
  (if (ReachMap(bits)[p-1]==1 && bits[p-1]==0) || (2<=p && ReachMap(bits)[p-2]==1 && bits[p-2]==1) then 1 else 0));
function CursorState(bits:[int]int,n:int,i:int) returns (bool);

axiom (forall bits:[int]int,n:int :: 1<=n ==> CursorState(bits,n,0));

axiom (forall bits:[int]int,n:int,i:int :: CursorState(bits,n,i) && 0<=i && i<n-1 && (bits[i]==0 || bits[i]==1) ==>
  CursorState(bits,n,i+bits[i]+1));

axiom (forall bits:[int]int,n:int,i:int :: 1<=n &&
  (forall k:int :: 0<=k && k<n ==> bits[k]==0 || bits[k]==1) && CursorState(bits,n,i) && n-1<=i && i<=n ==>
  ((i==n-1) <==> ReachMap(bits)[n-1]==1));
procedure isOneBitCharacter(bits:[int]int,bitsSize:int) returns (result:int)
  requires 1<=bitsSize && bitsSize<=1000;
  requires (forall i:int :: 0<=i && i<bitsSize ==> bits[i]==0 || bits[i]==1);
  requires bits[bitsSize-1]==0;
  ensures (exists reachable:[int]int :: reachable[0]==1 &&
    (forall p:int :: 1<=p && p<=bitsSize ==> reachable[p]==
      (if (reachable[p-1]==1 && bits[p-1]==0) || (2<=p && reachable[p-2]==1 && bits[p-2]==1) then 1 else 0)) &&
    result==reachable[bitsSize-1]);
{
  var i:int; var reachable:[int]int;
  i:=0;
  while (i<bitsSize-1)
    invariant 0<=i && i<=bitsSize;
    invariant CursorState(bits,bitsSize,i);
  {
    i:=i+bits[i]+1;
  }
  if (i==bitsSize-1) { result:=1; } else { result:=0; }
  reachable:=ReachMap(bits);
}
