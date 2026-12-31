// Verify the self-dividing numbers in a range.

function Pow10(k:int) returns (int);
function DecimalKey(phase:int,k:int) returns (int);

axiom (forall phase:int,k:int :: { DecimalKey(phase,k) } DecimalKey(phase,k)==0);

axiom Pow10(0)==1;

axiom (forall k:int :: { Pow10(k+1), DecimalKey(0,k) } 0<=k ==> Pow10(k+1)==10*Pow10(k));
function SelfDividingNumber(n:int) returns (bool);
function SelfDividingKey(n:int) returns (int);

axiom (forall n:int :: { SelfDividingKey(n) } SelfDividingKey(n)==0);

axiom (forall n:int :: { SelfDividingNumber(n), SelfDividingKey(n) } SelfDividingNumber(n) <==>
  0<n && (forall k:int :: 0<=k && Pow10(k)<=n ==> (n div Pow10(k)) mod 10 != 0 && n mod ((n div Pow10(k)) mod 10)==0));
function DigitState(num:int,temp:int) returns (bool);

axiom (forall n:int :: 0<n ==> DigitState(n,n));

axiom (forall n:int,t:int :: { DigitState(n,t), DecimalKey(1,t) } DigitState(n,t) && 0<t && t mod 10 != 0 && n mod (t mod 10)==0 ==> DigitState(n,t div 10));

axiom (forall n:int,t:int :: DigitState(n,t) && 0<t && (t mod 10==0 || n mod (t mod 10)!=0) ==> !SelfDividingNumber(n));

axiom (forall n:int :: 0<n && DigitState(n,0) ==> SelfDividingNumber(n));
function Enumerates(out:[int]int,size:int,left:int,next:int) returns (bool);
function EnumKey(size:int,left:int,next:int) returns (int);
function EnumProjectionKey(next:int) returns (int);

axiom (forall size:int,left:int,next:int :: { EnumKey(size,left,next) } EnumKey(size,left,next)==0);

axiom (forall next:int :: { EnumProjectionKey(next) } EnumProjectionKey(next)==0);

axiom (forall out:[int]int,left:int :: Enumerates(out,0,left,left));

axiom (forall out:[int]int,size:int,left:int,next:int :: { Enumerates(out,size,left,next), EnumKey(size,left,next) } Enumerates(out,size,left,next) && SelfDividingNumber(next) ==> Enumerates(out[size:=next],size+1,left,next+1));

axiom (forall out:[int]int,size:int,left:int,next:int :: { Enumerates(out,size,left,next), EnumKey(size,left,next) } Enumerates(out,size,left,next) && !SelfDividingNumber(next) ==> Enumerates(out,size,left,next+1));

axiom (forall out:[int]int,size:int,left:int,next:int :: { Enumerates(out,size,left,next), EnumProjectionKey(next) } Enumerates(out,size,left,next) ==>
  0<=size && size<=next-left &&
  (forall i:int :: 0<=i && i<size ==> left<=out[i] && out[i]<next && SelfDividingNumber(out[i])) &&
  (forall i:int,j:int :: 0<=i && i<j && j<size ==> out[i]<out[j]) &&
  (forall n:int :: left<=n && n<next ==> (SelfDividingNumber(n) <==> (exists i:int :: 0<=i && i<size && out[i]==n))));
procedure isSelfDividing(num:int) returns (result:int)
  requires 0<num;
  ensures result == (if SelfDividingNumber(num) then 1 else 0);
{
  var temp:int; var digit:int;
  temp:=num;
  while (temp>0)
    invariant 0<=temp;
    invariant DigitState(num,temp);
  {
    assert DecimalKey(1,temp)==0;
    digit:=temp mod 10;
    if (digit==0 || num mod digit != 0) { result:=0; return; }
    temp:=temp div 10;
  }
  result:=1;
}
procedure selfDividingNumbers(left:int,right:int) returns (result:[int]int,returnSize:[int]int)
  requires 1<=left && left<=right && right<=10000;
  ensures 0<=returnSize[0] && returnSize[0]<=right-left+1;
  ensures (forall i:int :: 0<=i && i<returnSize[0] ==> left<=result[i] && result[i]<=right && SelfDividingNumber(result[i]));
  ensures (forall i:int,j:int :: 0<=i && i<j && j<returnSize[0] ==> result[i]<result[j]);
  ensures (forall n:int :: left<=n && n<=right ==> (SelfDividingNumber(n) <==> (exists i:int :: 0<=i && i<returnSize[0] && result[i]==n)));
{
  var pos:int; var i:int; var ok:int;
  pos:=0; i:=left;
  while (i<=right)
    invariant left<=i && i<=right+1;
    invariant Enumerates(result,pos,left,i);
  {
    call ok:=isSelfDividing(i);
    assert EnumKey(pos,left,i)==0;
    if (ok==1) { result[pos]:=i; pos:=pos+1; }
    i:=i+1;
  }
  assert EnumProjectionKey(right+1)==0;
  returnSize[0]:=pos;
}
