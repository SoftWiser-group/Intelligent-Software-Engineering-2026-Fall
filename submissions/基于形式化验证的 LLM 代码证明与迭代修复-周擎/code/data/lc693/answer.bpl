// Verify the alternating bit test.

function Pow2(k:int) returns (int);

axiom Pow2(0)==1;

axiom (forall k:int :: 0<=k ==> Pow2(k+1)==2*Pow2(k));
function Alternating(original:int) returns (bool) {
  (exists highest:int :: 0<=highest && Pow2(highest)<=original && original<Pow2(highest+1) &&
    (forall bit:int :: 0<=bit && bit<highest ==> (original div Pow2(bit)) mod 2 != (original div Pow2(bit+1)) mod 2))
}
function BitState(original:int, remaining:int, prev:int) returns (bool);

axiom (forall n:int :: 0<n ==> BitState(n,n,2));

axiom (forall original:int,remaining:int,prev:int :: BitState(original,remaining,prev) && 0<remaining && remaining mod 2 != prev ==>
  BitState(original,remaining div 2,remaining mod 2));

axiom (forall original:int,remaining:int,prev:int :: BitState(original,remaining,prev) && 0<remaining && remaining mod 2==prev ==> !Alternating(original));

axiom (forall original:int,prev:int :: 0<original && BitState(original,0,prev) ==> Alternating(original));
procedure hasAlternatingBits(n:int) returns (result:int)
  requires 1<=n && n<=2147483647;
  ensures result == (if Alternating(n) then 1 else 0);
{
  var original:int; var remaining:int; var prev:int; var cur:int;
  original:=n; remaining:=n; prev:=2;
  while (remaining!=0)
    invariant 0<=remaining;
    invariant BitState(original,remaining,prev);
  {
    cur:=remaining mod 2;
    if (cur==prev) { result:=0; return; }
    prev:=cur;
    remaining:=remaining div 2;
  }
  result:=1;
}
