// Verify the anagram test.

function CStringLength(s: [int]int) returns (int);

axiom (forall s: [int]int, n: int ::
  0 <= n && s[n] == 0 &&
  (forall i: int :: 0 <= i && i < n ==> s[i] != 0) ==>
  CStringLength(s) == n);
function CharacterCount(s: [int]int, n: int, character: int) returns (int);

axiom (forall s: [int]int, character: int ::
  CharacterCount(s, 0, character) == 0);

axiom (forall s: [int]int, n: int, character: int :: 0 <= n ==>
  CharacterCount(s, n + 1, character) ==
    CharacterCount(s, n, character) +
      (if s[n] == character then 1 else 0));

function SortedChars(input: [int]int, n: int) returns ([int]int);
function SortedCharPermutation(sorted: [int]int, input: [int]int, n: int)
  returns (bool) {
  (forall i: int, j: int :: 0 <= i && i < j && j < n ==>
    sorted[i] <= sorted[j]) &&
  (forall character: int ::
    CharacterCount(sorted, n, character) ==
      CharacterCount(input, n, character))
}
function EqualPrefix(a: [int]int, b: [int]int, n: int) returns (bool) {
  (forall i: int :: 0 <= i && i < n ==> a[i] == b[i])
}
function SameLowercaseCounts(s: [int]int, t: [int]int, n: int)
  returns (bool) {
  (forall character: int :: 97 <= character && character <= 122 ==>
    CharacterCount(s, n, character) ==
      CharacterCount(t, n, character))
}

axiom (forall input: [int]int, n: int :: 0 <= n ==>
  SortedCharPermutation(SortedChars(input, n), input, n));

axiom (forall sortedS: [int]int, sortedT: [int]int,
              s: [int]int, t: [int]int, n: int ::
  SortedCharPermutation(sortedS, s, n) &&
  SortedCharPermutation(sortedT, t, n) &&
  (forall i: int :: 0 <= i && i < n ==>
    97 <= s[i] && s[i] <= 122 && 97 <= t[i] && t[i] <= 122) ==>
  (EqualPrefix(sortedS, sortedT, n) <==>
   SameLowercaseCounts(s, t, n)));

procedure strlenModel(s: [int]int) returns (length: int)
  ensures length == CStringLength(s);
{
  length := CStringLength(s);
}

procedure qsortChars(s: [int]int, n: int) returns (sorted: [int]int)
  requires 0 <= n;
  ensures SortedCharPermutation(sorted, s, n);
{
  sorted := SortedChars(s, n);
}

procedure strcmpModel(s: [int]int, t: [int]int, n: int)
  returns (comparison: int)
  ensures comparison == 0 <==> EqualPrefix(s, t, n);
{
  if (EqualPrefix(s, t, n)) {
    comparison := 0;
  } else {
    comparison := 1;
  }
}

procedure isAnagram(s: [int]int, t: [int]int) returns (result: int)
  requires 1 <= CStringLength(s) && CStringLength(s) <= 50000;
  requires s[CStringLength(s)] == 0;
  requires (forall i: int :: 0 <= i && i < CStringLength(s) ==>
    97 <= s[i] && s[i] <= 122);
  requires 1 <= CStringLength(t) && CStringLength(t) <= 50000;
  requires t[CStringLength(t)] == 0;
  requires (forall i: int :: 0 <= i && i < CStringLength(t) ==>
    97 <= t[i] && t[i] <= 122);
  ensures result == (if CStringLength(s) == CStringLength(t) &&
    SameLowercaseCounts(s, t, CStringLength(s)) then 1 else 0);
{
  var len_s: int;
  var len_t: int;
  var sortedS: [int]int;
  var sortedT: [int]int;
  var comparison: int;

  call len_s := strlenModel(s);
  call len_t := strlenModel(t);
  if (len_s != len_t) {
    result := 0;
    return;
  }
  call sortedS := qsortChars(s, len_s);
  call sortedT := qsortChars(t, len_t);
  call comparison := strcmpModel(sortedS, sortedT, len_s);
  if (comparison == 0) {
    result := 1;
  } else {
    result := 0;
  }
}
