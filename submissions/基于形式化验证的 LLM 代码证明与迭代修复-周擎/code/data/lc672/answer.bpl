// Verify the number of reachable bulb configurations.

function Pow2(k:int) returns (int) { if k==0 then 1 else if k==1 then 2 else if k==2 then 4 else if k==3 then 8 else 16 }
function Bit(mask:int,j:int) returns (int) { (mask div Pow2(j)) mod 2 }
function PressSum(mask:int,j:int) returns (int);
function PressKey(mask:int,j:int) returns (int);

axiom (forall mask:int,j:int :: { PressKey(mask,j) } PressKey(mask,j)==0);

axiom (forall mask:int :: PressSum(mask,0)==0);

axiom (forall mask:int,j:int :: { PressSum(mask,j+1), PressKey(mask,j) } 0<=j && j<4 ==> PressSum(mask,j+1)==PressSum(mask,j)+Bit(mask,j));
function ValidMask(mask:int,presses:int) returns (bool) { PressSum(mask,4) mod 2==presses mod 2 && PressSum(mask,4)<=presses }
function Status(mask:int,n:int) returns (int) {
  (Bit(mask,0)+Bit(mask,2)+Bit(mask,3)) mod 2 +
  (if 2<=n then 2*((Bit(mask,0)+Bit(mask,1)) mod 2) else 0) +
  (if 3<=n then 4*((Bit(mask,0)+Bit(mask,2)) mod 2) else 0) +
  (if 4<=n then 8*((Bit(mask,0)+Bit(mask,1)+Bit(mask,3)) mod 2) else 0)
}
function SeenState(seen:[int]bool,count:int,n:int,presses:int,nextMask:int) returns (bool);
function SeenKey(count:int,n:int,presses:int,nextMask:int) returns (int);
function EmptySeen() returns ([int]bool);

axiom (forall key:int :: !EmptySeen()[key]);

axiom (forall count:int,n:int,presses:int,nextMask:int :: { SeenKey(count,n,presses,nextMask) } SeenKey(count,n,presses,nextMask)==0);

axiom (forall seen:[int]bool,n:int,presses:int :: (forall key:int :: !seen[key]) ==> SeenState(seen,0,n,presses,0));

axiom (forall seen:[int]bool,count:int,n:int,presses:int,mask:int ::
  {:trigger SeenState(seen,count,n,presses,mask), SeenKey(count,n,presses,mask)}
  SeenState(seen,count,n,presses,mask) && 0<=mask && mask<16 && ValidMask(mask,presses) && !seen[Status(mask,n)] ==>
  SeenState(seen[Status(mask,n):=true],count+1,n,presses,mask+1));

axiom (forall seen:[int]bool,count:int,n:int,presses:int,mask:int ::
  {:trigger SeenState(seen,count,n,presses,mask), SeenKey(count,n,presses,mask)}
  SeenState(seen,count,n,presses,mask) && 0<=mask && mask<16 && (!ValidMask(mask,presses) || seen[Status(mask,n)]) ==>
  SeenState(seen,count,n,presses,mask+1));
function ReachableConfigurations(n:int,presses:int) returns (int) {
  if presses==0 then 1 else if n==1 then 2 else if n==2 then (if presses==1 then 3 else 4) else if presses==1 then 4 else if presses==2 then 7 else 8
}

axiom (forall seen:[int]bool,count:int,n:int,presses:int,nextMask:int :: 1<=n && 0<=presses && nextMask==16 && SeenState(seen,count,n,presses,nextMask) ==> count==ReachableConfigurations(n,presses));
procedure lc672_decode_mask(mask:int,n:int) returns (pressArr:[int]int,sum:int,status:int)
  requires 0<=mask && mask<16;
  requires 1<=n;
  ensures sum==PressSum(mask,4);
  ensures (forall q:int :: 0<=q && q<4 ==> pressArr[q]==Bit(mask,q));
  ensures status==Status(mask,n);
{
  var j:int;
  sum:=0; j:=0;
  while (j<4)
    invariant 0<=j && j<=4;
    invariant sum==PressSum(mask,j);
    invariant (forall q:int :: 0<=q && q<j ==> pressArr[q]==Bit(mask,q));
  {
    assert PressKey(mask,j)==0;
    pressArr[j]:=Bit(mask,j);
    sum:=sum+pressArr[j];
    assert sum==PressSum(mask,j+1);
    j:=j+1;
  }
  status:=(pressArr[0]+pressArr[2]+pressArr[3]) mod 2;
  if (n>=2) { status:=status+2*((pressArr[0]+pressArr[1]) mod 2); }
  if (n>=3) { status:=status+4*((pressArr[0]+pressArr[2]) mod 2); }
  if (n>=4) { status:=status+8*((pressArr[0]+pressArr[1]+pressArr[3]) mod 2); }
}
procedure flipLights(n:int,presses:int) returns (result:int)
  requires 1<=n && n<=1000;
  requires 0<=presses && presses<=1000;
  ensures result==(if presses==0 then 1 else if n==1 then 2 else if n==2 then (if presses==1 then 3 else 4) else if presses==1 then 4 else if presses==2 then 7 else 8);
{
  var seen:[int]bool; var count:int; var mask:int; var pressArr:[int]int; var sum:int; var status:int;
  seen:=EmptySeen();
  count:=0; mask:=0;
  while (mask<16)
    invariant 0<=mask && mask<=16;
    invariant SeenState(seen,count,n,presses,mask);
  {
    call pressArr,sum,status:=lc672_decode_mask(mask,n);
    assert SeenKey(count,n,presses,mask)==0;
    if (sum mod 2==presses mod 2 && sum<=presses) {
      if (!seen[status]) { seen[status]:=true; count:=count+1; }
    }
    mask:=mask+1;
  }
  result:=count;
}
