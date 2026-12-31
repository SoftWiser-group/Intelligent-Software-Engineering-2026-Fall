// Verify the number of eligible attendance records.

const lc552_MOD: int;

axiom lc552_MOD == 1000000007;
function lc552_state(n: int, i: int, phase: int, j: int, k: int, dp: [int][int][int]int) returns (bool);
function lc552_done(n: int, dp: [int][int][int]int) returns (bool);
function lc552_key(i: int, phase: int, j: int, k: int) returns (int);

axiom (forall i: int, phase: int, j: int, k: int :: { lc552_key(i, phase, j, k) } lc552_key(i, phase, j, k) == 0);

axiom (forall n: int, dp: [int][int][int]int :: dp[0][0][0] == 1 &&
  dp[0][0][1] == 0 && dp[0][0][2] == 0 && dp[0][1][0] == 0 && dp[0][1][1] == 0 && dp[0][1][2] == 0 ==>
  lc552_state(n, 1, 0, 0, 0, dp));

axiom (forall n: int, i: int, j: int, k: int, dp: [int][int][int]int ::
  { lc552_state(n, i, 0, j, k, dp), lc552_key(i, 0, j, k) }
  lc552_state(n, i, 0, j, k, dp) && 1 <= i && i <= n && 0 <= j && j <= 1 && 0 <= k && k <= 2 ==>
  lc552_state(n, i, 0, (if k < 2 then j else j + 1), (if k < 2 then k + 1 else 0),
    dp[i := dp[i][j := dp[i][j][0 := (dp[i][j][0] + dp[i - 1][j][k]) mod lc552_MOD]]]));

axiom (forall n: int, i: int, dp: [int][int][int]int :: { lc552_state(n,i,0,2,0,dp), lc552_key(i,3,0,0) } lc552_state(n, i, 0, 2, 0, dp) ==> lc552_state(n, i, 1, 0, 0, dp));

axiom (forall n: int, i: int, k: int, dp: [int][int][int]int ::
  { lc552_state(n, i, 1, 0, k, dp), lc552_key(i, 1, 0, k) }
  lc552_state(n, i, 1, 0, k, dp) && 0 <= k && k <= 2 ==>
  lc552_state(n, i, 1, 0, k + 1,
    dp[i := dp[i][1 := dp[i][1][0 := (dp[i][1][0] + dp[i - 1][0][k]) mod lc552_MOD]]]));

axiom (forall n: int, i: int, dp: [int][int][int]int :: { lc552_state(n,i,1,0,3,dp), lc552_key(i,4,0,0) } lc552_state(n, i, 1, 0, 3, dp) ==> lc552_state(n, i, 2, 0, 1, dp));

axiom (forall n: int, i: int, j: int, k: int, dp: [int][int][int]int ::
  { lc552_state(n, i, 2, j, k, dp), lc552_key(i, 2, j, k) }
  lc552_state(n, i, 2, j, k, dp) && 0 <= j && j <= 1 && 1 <= k && k <= 2 ==>
  lc552_state(n, i, 2, (if k < 2 then j else j + 1), (if k < 2 then k + 1 else 1),
    dp[i := dp[i][j := dp[i][j][k := (dp[i][j][k] + dp[i - 1][j][k - 1]) mod lc552_MOD]]]));

axiom (forall n: int, i: int, dp: [int][int][int]int :: { lc552_state(n,i,2,2,1,dp), lc552_key(i,5,0,0) } lc552_state(n, i, 2, 2, 1, dp) && i < n ==> lc552_state(n, i + 1, 0, 0, 0, dp));

axiom (forall n: int, dp: [int][int][int]int :: { lc552_state(n,n,2,2,1,dp), lc552_key(n,6,0,0) } lc552_state(n, n, 2, 2, 1, dp) ==> lc552_done(n, dp));

axiom (forall n: int, dp: [int][int][int]int :: lc552_done(n, dp) ==>
  dp[0][0][0] == 1 && dp[0][0][1] == 0 && dp[0][0][2] == 0 && dp[0][1][0] == 0 && dp[0][1][1] == 0 && dp[0][1][2] == 0 &&
  (forall i: int, absent: int, late: int :: 0 <= i && i < n && 0 <= absent && absent <= 1 && 0 <= late && late <= 2 ==>
    dp[i + 1][absent][late] == (if late == 0 then (dp[i][absent][0] + dp[i][absent][1] + dp[i][absent][2] + (if absent == 1 then dp[i][0][0] + dp[i][0][1] + dp[i][0][2] else 0)) mod lc552_MOD else dp[i][absent][late - 1])));
function lc552_sum(dp: [int][int][int]int, n: int, j: int, k: int) returns (int);

axiom (forall dp: [int][int][int]int, n: int :: lc552_sum(dp, n, 0, 0) == 0);

axiom (forall dp: [int][int][int]int, n: int, j: int, k: int :: { lc552_sum(dp,n,j,k), lc552_key(n,7,j,k) } 0 <= j && j <= 1 && 0 <= k && k <= 2 ==>
  lc552_sum(dp, n, j, k + 1) == (lc552_sum(dp, n, j, k) + dp[n][j][k]) mod lc552_MOD);

axiom (forall dp: [int][int][int]int, n: int, j: int :: { lc552_sum(dp,n,j,3), lc552_key(n,8,j,0) } 0 <= j && j <= 1 ==>
  lc552_sum(dp, n, j + 1, 0) == lc552_sum(dp, n, j, 3));

axiom (forall dp: [int][int][int]int, n: int :: lc552_sum(dp, n, 2, 0) ==
  (dp[n][0][0] + dp[n][0][1] + dp[n][0][2] + dp[n][1][0] + dp[n][1][1] + dp[n][1][2]) mod lc552_MOD);

procedure checkRecord(in_n: int) returns (result: int)
  requires 1 <= in_n && in_n <= 100000;
  ensures (exists records: [int][int][int]int :: records[0][0][0] == 1 && records[0][0][1] == 0 && records[0][0][2] == 0 && records[0][1][0] == 0 && records[0][1][1] == 0 && records[0][1][2] == 0 && (forall i: int, absent: int, late: int :: 0 <= i && i < in_n && 0 <= absent && absent <= 1 && 0 <= late && late <= 2 ==> records[i + 1][absent][late] == (if late == 0 then (records[i][absent][0] + records[i][absent][1] + records[i][absent][2] + (if absent == 1 then records[i][0][0] + records[i][0][1] + records[i][0][2] else 0)) mod 1000000007 else records[i][absent][late - 1])) && result == (records[in_n][0][0] + records[in_n][0][1] + records[in_n][0][2] + records[in_n][1][0] + records[in_n][1][1] + records[in_n][1][2]) mod 1000000007);
{
  var dp: [int][int][int]int; var i: int; var j: int; var k: int; var sum: int;
  dp := (lambda x: int :: (lambda a: int :: (lambda l: int :: 0))); dp[0][0][0] := 1; i := 1;
  while (i <= in_n)
    invariant 1 <= i && i <= in_n + 1;
    invariant i <= in_n ==> lc552_state(in_n, i, 0, 0, 0, dp);
    invariant i == in_n + 1 ==> lc552_done(in_n, dp);
  {
    j := 0;
    while (j <= 1)
      invariant 0 <= j && j <= 2;
      invariant lc552_state(in_n, i, 0, j, 0, dp);
    {
      k := 0;
      while (k <= 2)
        invariant 0 <= k && k <= 3;
        invariant k<=2 ==> lc552_state(in_n, i, 0, j, k, dp);
        invariant k==3 ==> lc552_state(in_n, i, 0, j+1, 0, dp);
      { assert lc552_key(i, 0, j, k) == 0; dp[i][j][0] := (dp[i][j][0] + dp[i - 1][j][k]) mod lc552_MOD; k := k + 1; }
      j := j + 1;
    }
    assert lc552_key(i,3,0,0)==0;
    k := 0;
    while (k <= 2)
      invariant 0 <= k && k <= 3;
      invariant lc552_state(in_n, i, 1, 0, k, dp);
    { assert lc552_key(i, 1, 0, k) == 0; dp[i][1][0] := (dp[i][1][0] + dp[i - 1][0][k]) mod lc552_MOD; k := k + 1; }
    assert lc552_key(i,4,0,0)==0;
    j := 0;
    while (j <= 1)
      invariant 0 <= j && j <= 2;
      invariant lc552_state(in_n, i, 2, j, 1, dp);
    {
      k := 1;
      while (k <= 2)
        invariant 1 <= k && k <= 3;
        invariant k<=2 ==> lc552_state(in_n, i, 2, j, k, dp);
        invariant k==3 ==> lc552_state(in_n, i, 2, j+1, 1, dp);
      { assert lc552_key(i, 2, j, k) == 0; dp[i][j][k] := (dp[i][j][k] + dp[i - 1][j][k - 1]) mod lc552_MOD; k := k + 1; }
      j := j + 1;
    }
    assert lc552_key(i,5,0,0)==0;
    if (i==in_n) { assert lc552_key(i,6,0,0)==0; }
    i := i + 1;
  }
  sum := 0; j := 0;
  while (j <= 1)
    invariant 0 <= j && j <= 2;
    invariant sum == lc552_sum(dp, in_n, j, 0);
  {
    k := 0;
    while (k <= 2)
      invariant 0 <= k && k <= 3;
      invariant sum == lc552_sum(dp, in_n, j, k);
    { assert lc552_key(in_n,7,j,k)==0; sum := (sum + dp[in_n][j][k]) mod lc552_MOD; k := k + 1; }
    assert lc552_key(in_n,8,j,0)==0;
    j := j + 1;
  }
  result := sum;
}
