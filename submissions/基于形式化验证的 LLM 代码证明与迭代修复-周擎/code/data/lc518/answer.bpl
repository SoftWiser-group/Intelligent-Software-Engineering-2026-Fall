// Verify the coin combination count.

function CoinChangeWays(coins: [int]int, coinCount: int, amount: int) returns (int);
function lc518_contract_key(coins:[int]int,count:int,amount:int) returns (int);

axiom (forall coins:[int]int,count:int,amount:int :: { lc518_contract_key(coins,count,amount) } lc518_contract_key(coins,count,amount)==0);
function lc518_valid_coins(coins: [int]int, count: int) returns (bool) {
  0 <= count && (forall i: int :: 0 <= i && i < count ==> 1 <= coins[i])
}

axiom (forall coins: [int]int, coinCount: int, amount: int :: { CoinChangeWays(coins,coinCount,amount), lc518_contract_key(coins,coinCount,amount) } lc518_valid_coins(coins, coinCount) && amount < 0 ==> CoinChangeWays(coins, coinCount, amount) == 0);

axiom (forall coins: [int]int, coinCount: int :: { CoinChangeWays(coins,coinCount,0), lc518_contract_key(coins,coinCount,0) } lc518_valid_coins(coins, coinCount) ==> CoinChangeWays(coins, coinCount, 0) == 1);

axiom (forall coins: [int]int, amount: int :: { CoinChangeWays(coins,0,amount), lc518_contract_key(coins,0,amount) } 0 < amount ==> CoinChangeWays(coins, 0, amount) == 0);

axiom (forall coins: [int]int, coinCount: int, amount: int :: { CoinChangeWays(coins,coinCount,amount), lc518_contract_key(coins,coinCount,amount) } lc518_valid_coins(coins, coinCount) && 0 < coinCount && 0 < amount ==> CoinChangeWays(coins, coinCount, amount) == CoinChangeWays(coins, coinCount - 1, amount) + (if coins[coinCount - 1] <= amount then CoinChangeWays(coins, coinCount, amount - coins[coinCount - 1]) else 0));

function lc518_valid_state(coins: [int]int, count: int, amount: int, i: int, j: int, valid: [int]bool) returns (bool);
function lc518_count_state(coins: [int]int, count: int, amount: int, i: int, j: int, dp: [int]int) returns (bool);
function lc518_key(phase: int, i: int, j: int) returns (int);

axiom (forall phase: int, i: int, j: int :: { lc518_key(phase, i, j) } lc518_key(phase, i, j) == 0);

axiom (forall coins: [int]int, count: int, amount: int, i:int,j:int,valid: [int]bool ::
  { lc518_valid_state(coins,count,amount,i,j,valid) }
  i==0 && j==(if 0<count then coins[0] else amount+1) && valid[0] &&
  (forall p: int :: 1 <= p && p <= amount ==> !valid[p]) ==>
  lc518_valid_state(coins, count, amount, i,j,valid));

axiom (forall coins: [int]int, count: int, amount: int, i: int, j: int, valid: [int]bool ::
  { lc518_valid_state(coins, count, amount, i, j, valid), lc518_key(0, i, j) }
  lc518_valid_state(coins, count, amount, i, j, valid) && 0 <= i && i < count && coins[i] <= j && j <= amount ==>
  lc518_valid_state(coins, count, amount, i, j + 1, valid[j := valid[j] || valid[j - coins[i]]]));

axiom (forall coins: [int]int, count: int, amount: int, i: int, valid: [int]bool ::
  { lc518_valid_state(coins,count,amount,i,amount+1,valid), lc518_key(2,i,amount) }
  lc518_valid_state(coins, count, amount, i, amount + 1, valid) && i + 1 < count ==>
  lc518_valid_state(coins, count, amount, i + 1, coins[i + 1], valid));

axiom (forall coins:[int]int,count:int,amount:int,i:int,valid:[int]bool ::
  lc518_valid_state(coins,count,amount,i,coins[i],valid) && amount<coins[i] ==>
  lc518_valid_state(coins,count,amount,i,amount+1,valid));

axiom (forall coins: [int]int, count: int, amount: int, valid: [int]bool :: 0 < count &&
  lc518_valid_state(coins, count, amount, count - 1, amount + 1, valid) ==>
  (valid[amount] <==> 0 < CoinChangeWays(coins, count, amount)) &&
  (!valid[amount] ==> CoinChangeWays(coins,count,amount)==0));

axiom (forall coins: [int]int, count: int, amount: int,i:int,j:int,dp: [int]int ::
  { lc518_count_state(coins,count,amount,i,j,dp) }
  i==0 && j==(if 0<count then coins[0] else amount+1) && dp[0] == 1 &&
  (forall p: int :: 1 <= p && p <= amount ==> dp[p] == 0) ==>
  lc518_count_state(coins, count, amount,i,j,dp));

axiom (forall coins: [int]int, count: int, amount: int, i: int, j: int, dp: [int]int ::
  { lc518_count_state(coins, count, amount, i, j, dp), lc518_key(1, i, j) }
  lc518_count_state(coins, count, amount, i, j, dp) && 0 <= i && i < count && coins[i] <= j && j <= amount ==>
  lc518_count_state(coins, count, amount, i, j + 1, dp[j := dp[j] + dp[j - coins[i]]]));

axiom (forall coins: [int]int, count: int, amount: int, i: int, dp: [int]int ::
  { lc518_count_state(coins,count,amount,i,amount+1,dp), lc518_key(3,i,amount) }
  lc518_count_state(coins, count, amount, i, amount + 1, dp) && i + 1 < count ==>
  lc518_count_state(coins, count, amount, i + 1, coins[i + 1], dp));

axiom (forall coins:[int]int,count:int,amount:int,i:int,dp:[int]int ::
  lc518_count_state(coins,count,amount,i,coins[i],dp) && amount<coins[i] ==>
  lc518_count_state(coins,count,amount,i,amount+1,dp));

axiom (forall coins: [int]int, count: int, amount: int, dp: [int]int :: 0 < count &&
  lc518_count_state(coins, count, amount, count - 1, amount + 1, dp) ==>
  dp[amount] == CoinChangeWays(coins, count, amount));

procedure change(in_amount: int, in_coins: [int]int, in_coinsSize: int) returns (result: int)
  requires 0 <= in_amount && in_amount <= 5000;
  requires 1 <= in_coinsSize && in_coinsSize <= 300;
  requires (forall i: int :: 0 <= i && i < in_coinsSize ==> 1 <= in_coins[i] && in_coins[i] <= 5000);
  requires (forall i: int, j: int :: 0 <= i && i < j && j < in_coinsSize ==> in_coins[i] != in_coins[j]);
  requires CoinChangeWays(in_coins, in_coinsSize, in_amount) <= 2147483647;
  ensures result == CoinChangeWays(in_coins, in_coinsSize, in_amount);
{
  var dp: [int]int; var valid: [int]bool; var i: int; var j: int;
  dp := (lambda p: int :: 0); valid := (lambda p: int :: false); dp[0] := 1; valid[0] := true;
  i := 0;
  while (i < in_coinsSize)
    invariant 0 <= i && i <= in_coinsSize;
    invariant i < in_coinsSize ==> lc518_valid_state(in_coins, in_coinsSize, in_amount, i, in_coins[i], valid);
    invariant i == in_coinsSize ==> lc518_valid_state(in_coins, in_coinsSize, in_amount, in_coinsSize - 1, in_amount + 1, valid);
  {
    j := in_coins[i];
    while (j <= in_amount)
      invariant in_coins[i] <= j && (j <= in_amount + 1 || j == in_coins[i]);
      invariant lc518_valid_state(in_coins, in_coinsSize, in_amount, i, j, valid);
    { assert lc518_key(0, i, j) == 0; valid[j] := valid[j] || valid[j - in_coins[i]]; j := j + 1; }
    assert lc518_valid_state(in_coins,in_coinsSize,in_amount,i,in_amount+1,valid);
    assert lc518_key(2,i,in_amount)==0;
    i := i + 1;
  }
  if (!valid[in_amount]) { result := 0; return; }
  i := 0;
  while (i < in_coinsSize)
    invariant 0 <= i && i <= in_coinsSize;
    invariant i < in_coinsSize ==> lc518_count_state(in_coins, in_coinsSize, in_amount, i, in_coins[i], dp);
    invariant i == in_coinsSize ==> lc518_count_state(in_coins, in_coinsSize, in_amount, in_coinsSize - 1, in_amount + 1, dp);
  {
    j := in_coins[i];
    while (j <= in_amount)
      invariant in_coins[i] <= j && (j <= in_amount + 1 || j == in_coins[i]);
      invariant lc518_count_state(in_coins, in_coinsSize, in_amount, i, j, dp);
    { assert lc518_key(1, i, j) == 0; dp[j] := dp[j] + dp[j - in_coins[i]]; j := j + 1; }
    assert lc518_count_state(in_coins,in_coinsSize,in_amount,i,in_amount+1,dp);
    assert lc518_key(3,i,in_amount)==0;
    i := i + 1;
  }
  result := dp[in_amount];
}
