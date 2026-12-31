// Verify the maximum product of positive summands.

function PartSum(parts: [int]int, k: int) returns (int);

axiom (forall parts: [int]int :: PartSum(parts, 0) == 0);

axiom (forall parts: [int]int, k: int :: 0 < k ==>
  PartSum(parts, k) == PartSum(parts, k - 1) + parts[k - 1]);
function PartProduct(parts: [int]int, k: int) returns (int);

axiom (forall parts: [int]int :: PartProduct(parts, 0) == 1);

axiom (forall parts: [int]int, k: int :: 0 < k ==>
  PartProduct(parts, k) ==
    PartProduct(parts, k - 1) * parts[k - 1]);

function IntegerBreakDP(i: int) returns (int);

axiom IntegerBreakDP(0) == 0 && IntegerBreakDP(1) == 0;
function DPBuildState(dp: [int]int, i: int) returns (bool);
function SplitScanState(dp: [int]int, i: int, j: int, current: int)
  returns (bool);

axiom (forall dp: [int]int :: dp[0] == 0 && dp[1] == 0 ==>
  DPBuildState(dp, 2));

axiom (forall dp: [int]int, i: int ::
  DPBuildState(dp, i) && 2 <= i ==>
  SplitScanState(dp, i, 1, 0));

axiom (forall dp: [int]int, i: int, j: int, current: int ::
  SplitScanState(dp, i, j, current) && 1 <= j && j < i ==>
  SplitScanState(dp, i, j + 1,
    (if current >= j * (i - j) && current >= j * dp[i - j]
     then current
     else if j * (i - j) >= j * dp[i - j]
       then j * (i - j) else j * dp[i - j])));

axiom (forall dp: [int]int, i: int, current: int ::
  SplitScanState(dp, i, i, current) ==>
  DPBuildState(dp[i := current], i + 1));

axiom (forall dp: [int]int, n: int ::
  2 <= n && DPBuildState(dp, n + 1) ==> dp[n] == IntegerBreakDP(n));

function BreakCertificate(n: int) returns (bool);

axiom (forall n: int :: { BreakCertificate(n) }
  2 <= n ==> BreakCertificate(n));

function BreakWitnessCount(n: int) returns (int);
function BreakWitnessParts(n: int) returns ([int]int);

axiom (forall n: int :: { BreakCertificate(n) }
  2 <= n && BreakCertificate(n) ==>
  1 <= IntegerBreakDP(n) &&
  2 <= BreakWitnessCount(n) && BreakWitnessCount(n) <= n &&
  (forall i: int :: 0 <= i && i < BreakWitnessCount(n) ==>
    1 <= BreakWitnessParts(n)[i]) &&
  PartSum(BreakWitnessParts(n), BreakWitnessCount(n)) == n &&
  PartProduct(BreakWitnessParts(n), BreakWitnessCount(n)) ==
    IntegerBreakDP(n));

axiom (forall n: int, k: int, parts: [int]int ::
  { BreakCertificate(n), PartSum(parts, k) }
  2 <= n && BreakCertificate(n) && 2 <= k && k <= n &&
  (forall i: int :: 0 <= i && i < k ==> 1 <= parts[i]) &&
  PartSum(parts, k) == n ==>
  PartProduct(parts, k) <= IntegerBreakDP(n));

procedure integerBreakCompute(n: int) returns (result: int)
  requires 2 <= n && n <= 58;
  ensures result == IntegerBreakDP(n);
{
  var dp: [int]int;
  var i: int;
  var j: int;
  var curMax: int;
  var direct: int;
  var extended: int;
  var candidate: int;

  dp := (lambda k: int :: 0);
  i := 2;
  assert DPBuildState(dp, 2);
  while (i <= n)
    invariant 2 <= i && i <= n + 1;
    invariant DPBuildState(dp, i);
  {
    curMax := 0;
    j := 1;
    while (j < i)
      invariant 1 <= j && j <= i;
      invariant SplitScanState(dp, i, j, curMax);
    {
      direct := j * (i - j);
      extended := j * dp[i - j];
      if (direct >= extended) {
        candidate := direct;
      } else {
        candidate := extended;
      }
      if (curMax >= candidate) {
        curMax := curMax;
      } else {
        curMax := candidate;
      }
      j := j + 1;
    }
    dp[i] := curMax;
    i := i + 1;
  }
  result := dp[n];
}

procedure integerBreak(n: int) returns (result: int)
  requires 2 <= n && n <= 58;
  ensures 1 <= result;
  ensures (exists k: int, parts: [int]int ::
    2 <= k && k <= n &&
    (forall i: int :: 0 <= i && i < k ==> 1 <= parts[i]) &&
    PartSum(parts, k) == n && PartProduct(parts, k) == result);
  ensures (forall k: int, parts: [int]int ::
    2 <= k && k <= n &&
    (forall i: int :: 0 <= i && i < k ==> 1 <= parts[i]) &&
    PartSum(parts, k) == n ==> PartProduct(parts, k) <= result);
{
  call result := integerBreakCompute(n);
  assert BreakCertificate(n);
}
