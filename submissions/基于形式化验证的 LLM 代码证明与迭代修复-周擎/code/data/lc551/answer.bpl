// Verify attendance award eligibility.

function CStringLength(s:[int]int) returns (int);

axiom (forall s:[int]int, n:int :: 0 <= n && s[n] == 0 && (forall i:int :: 0 <= i && i < n ==> s[i] != 0) ==> CStringLength(s) == n);
function CharacterCount(s:[int]int, n:int, character:int) returns (int);
function lc551_key(phase:int,n:int) returns (int);

axiom (forall phase:int,n:int :: { lc551_key(phase,n) } lc551_key(phase,n)==0);

axiom (forall s:[int]int, character:int :: CharacterCount(s, 0, character) == 0);

axiom (forall s:[int]int, n:int, character:int :: { CharacterCount(s,n+1,character), lc551_key(0,n) } 0 <= n ==> CharacterCount(s, n + 1, character) == CharacterCount(s, n, character) + (if s[n] == character then 1 else 0));
function lc551_late_run(s: [int]int, n: int) returns (int);
function lc551_valid_record(s:[int]int,n:int) returns (bool);

axiom (forall s:[int]int,n:int :: lc551_valid_record(s,n) <==>
  CharacterCount(s,n,65)<2 && (forall i:int :: 0<=i && i+2<n ==> !(s[i]==76 && s[i+1]==76 && s[i+2]==76)));

axiom (forall s: [int]int :: lc551_late_run(s, 0) == 0);

axiom (forall s: [int]int, n: int :: { lc551_late_run(s,n+1), lc551_key(1,n) } 0 <= n ==> lc551_late_run(s, n + 1) == (if s[n] == 76 then lc551_late_run(s, n) + 1 else 0));

axiom (forall s: [int]int, n: int, i: int :: 0 <= i && i < n && CharacterCount(s, i + 1, 65) >= 2 ==> !(CharacterCount(s, n, 65) < 2));

axiom (forall s:[int]int,n:int,i:int :: 0<=i && i<n && CharacterCount(s,i+1,65)>=2 ==> !lc551_valid_record(s,n));

axiom (forall s: [int]int, n: int, i: int :: 0 <= i && i < n && lc551_late_run(s, i + 1) >= 3 ==>
  (exists p: int :: 0 <= p && p + 2 < n && s[p] == 76 && s[p + 1] == 76 && s[p + 2] == 76));

axiom (forall s:[int]int,n:int,i:int :: 0<=i && i<n && lc551_late_run(s,i+1)>=3 ==> !lc551_valid_record(s,n));

axiom (forall s: [int]int, n: int :: (forall i: int :: 0 <= i && i < n ==> lc551_late_run(s, i + 1) < 3) ==>
  (forall p: int :: 0 <= p && p + 2 < n ==> !(s[p] == 76 && s[p + 1] == 76 && s[p + 2] == 76)));

axiom (forall s:[int]int,n:int :: CharacterCount(s,n,65)<2 &&
  (forall i:int :: 0<=i && i<n ==> lc551_late_run(s,i+1)<3) ==> lc551_valid_record(s,n));

procedure checkRecord(in_s: [int]int) returns (result: int)
  requires 1 <= CStringLength(in_s) && CStringLength(in_s) <= 1000;
  requires in_s[CStringLength(in_s)] == 0;
  requires (forall i:int :: 0 <= i && i < CStringLength(in_s) ==> in_s[i] == 65 || in_s[i] == 76 || in_s[i] == 80);
  ensures result == (if lc551_valid_record(in_s,CStringLength(in_s)) then 1 else 0);
{
  var absents: int; var lates: int; var n: int; var i: int; var c: int;
  absents := 0; lates := 0; n := CStringLength(in_s); i := 0;
  while (i < n)
    invariant 0 <= i && i <= n;
    invariant absents == CharacterCount(in_s, i, 65);
    invariant lates == lc551_late_run(in_s, i);
    invariant absents < 2 && lates < 3;
    invariant (forall p: int :: 0 <= p && p < i ==> lc551_late_run(in_s, p + 1) < 3);
  {
    assert lc551_key(0,i)==0;
    assert lc551_key(1,i)==0;
    c := in_s[i];
    if (c == 65) { absents := absents + 1; assert absents==CharacterCount(in_s,i+1,65); if (absents >= 2) { result := 0; return; } }
    if (c == 76) { lates := lates + 1; assert lates==lc551_late_run(in_s,i+1); if (lates >= 3) { result := 0; return; } }
    else { lates := 0; }
    assert absents==CharacterCount(in_s,i+1,65);
    assert lates==lc551_late_run(in_s,i+1);
    i := i + 1;
  }
  assert lc551_valid_record(in_s,n);
  result := 1;
}
