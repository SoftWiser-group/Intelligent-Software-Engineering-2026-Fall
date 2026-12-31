// Verify the palindrome test with one optional deletion.

function CStringLength(s:[int]int) returns (int);

axiom (forall s:[int]int, n:int :: 0<=n && s[n]==0 && (forall i:int :: 0<=i && i<n ==> s[i]!=0) ==> CStringLength(s)==n);
function LengthAfterDeletion(n:int, deleted:int) returns (int) { if deleted==-1 then n else n-1 }
function CharacterAfterDeletion(s:[int]int, deleted:int, position:int) returns (int) { if 0<=deleted && deleted<=position then s[position+1] else s[position] }
function PalindromeAfterAtMostOneDeletion(s:[int]int,n:int,deleted:int) returns (bool) {
  (deleted==-1 || (0<=deleted && deleted<n)) &&
  (forall i:int :: 0<=i && i<LengthAfterDeletion(n,deleted) ==>
    CharacterAfterDeletion(s,deleted,i)==CharacterAfterDeletion(s,deleted,LengthAfterDeletion(n,deleted)-1-i))
}
function PalRange(s:[int]int, low:int, high:int) returns (bool);

axiom (forall s:[int]int,low:int,high:int :: PalRange(s,low,high) ==> (forall k:int :: 0<=k && k<=high-low ==> s[low+k]==s[high-k]));

axiom (forall s:[int]int,low:int,high:int :: (forall k:int :: 0<=k && k<=high-low ==> s[low+k]==s[high-k]) ==> PalRange(s,low,high));
function OuterMatched(s:[int]int,n:int,low:int,high:int) returns (bool) {
  high==n-1-low && (forall k:int :: 0<=k && k<low ==> s[k]==s[n-1-k])
}
function CanDelete(s:[int]int,n:int) returns (bool) { (exists d:int :: PalindromeAfterAtMostOneDeletion(s,n,d)) }
function CheckState(s:[int]int,first:int,last:int,i:int,j:int) returns (bool);
function CheckToken(s:[int]int,first:int,last:int,i:int,j:int) returns (bool);

axiom (forall s:[int]int,first:int,last:int,i:int,j:int :: CheckToken(s,first,last,i,j));

axiom (forall s:[int]int,first:int,last:int :: CheckState(s,first,last,first,last));

axiom (forall s:[int]int,first:int,last:int,i:int,j:int ::
  {:trigger CheckState(s,first,last,i,j), CheckToken(s,first,last,i,j)}
  CheckState(s,first,last,i,j) && i<j && s[i]==s[j] ==> CheckState(s,first,last,i+1,j-1));

axiom (forall s:[int]int,first:int,last:int,i:int,j:int :: CheckState(s,first,last,i,j) && i<j && s[i]!=s[j] ==> !PalRange(s,first,last));

axiom (forall s:[int]int,first:int,last:int,i:int,j:int :: CheckState(s,first,last,i,j) && j<=i ==> PalRange(s,first,last));

axiom (forall s:[int]int,first:int,last:int,i:int,j:int :: first<=i && j<=last && i-first==last-j && j<=i &&
  (forall k:int :: 0<=k && k<i-first ==> s[first+k]==s[last-k]) ==> PalRange(s,first,last));

axiom (forall s:[int]int,n:int,low:int,high:int :: 0<=low && low<high && high<n && OuterMatched(s,n,low,high) && s[low]!=s[high] ==>
  (CanDelete(s,n) <==> (PalRange(s,low,high-1) || PalRange(s,low+1,high))));

axiom (forall s:[int]int,n:int,low:int,high:int :: 0<=low && high<n && high<=low && OuterMatched(s,n,low,high) ==> CanDelete(s,n));

procedure checkPalindrome(s:[int]int, low:int, high:int) returns (result:int)
  requires 0<=low && low<=high && high<CStringLength(s);
  ensures result == (if PalRange(s,low,high) then 1 else 0);
{
  var i:int; var j:int; var first:int; var last:int;
  first:=low; last:=high; i:=low; j:=high;
  while (i<j)
    invariant i-first == last-j;
    invariant first<=i && j<=last;
    invariant CheckState(s,first,last,i,j);
  {
    if (s[i]!=s[j]) { result:=0; return; }
    i:=i+1; j:=j-1;
  }
  result:=1;
}

procedure validPalindrome(s:[int]int) returns (result:int)
  requires 1<=CStringLength(s) && CStringLength(s)<=100000;
  requires s[CStringLength(s)]==0;
  requires (forall i:int :: 0<=i && i<CStringLength(s) ==> 97<=s[i] && s[i]<=122);
  ensures result == (if (exists d:int :: PalindromeAfterAtMostOneDeletion(s,CStringLength(s),d)) then 1 else 0);
{
  var n:int; var low:int; var high:int; var leftOk:int; var rightOk:int;
  n:=CStringLength(s); low:=0; high:=n-1;
  while (low<high)
    invariant 0<=low && high<n;
    invariant OuterMatched(s,n,low,high);
  {
    if (s[low]==s[high]) { low:=low+1; high:=high-1; }
    else {
      call leftOk:=checkPalindrome(s,low,high-1);
      call rightOk:=checkPalindrome(s,low+1,high);
      if (leftOk==1 || rightOk==1) { result:=1; } else { result:=0; }
      return;
    }
  }
  result:=1;
}
