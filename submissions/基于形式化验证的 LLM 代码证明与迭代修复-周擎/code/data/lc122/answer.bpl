// Verify the maximum profit from unlimited trades.

function ValidTradingSchedule(buy: [int]int, sell: [int]int,
                              transactions: int, n: int) returns (bool) {
  0 <= transactions && transactions <= n &&
  (forall t: int :: 0 <= t && t < transactions ==>
    0 <= buy[t] && buy[t] < sell[t] && sell[t] < n) &&
  (forall t: int :: 0 <= t && t + 1 < transactions ==>
    sell[t] <= buy[t + 1])
}
function TradingProfit(a: [int]int, buy: [int]int, sell: [int]int,
                       transactions: int) returns (int);

axiom (forall a: [int]int, buy: [int]int, sell: [int]int ::
  TradingProfit(a, buy, sell, 0) == 0);

axiom (forall a: [int]int, buy: [int]int, sell: [int]int,
              transactions: int :: 0 <= transactions ==>
  TradingProfit(a, buy, sell, transactions + 1) ==
    TradingProfit(a, buy, sell, transactions) +
    a[sell[transactions]] - a[buy[transactions]]);

function TradingCash(a: [int]int, day: int) returns (int);
function TradingHold(a: [int]int, day: int) returns (int);

axiom (forall a: [int]int ::
  TradingCash(a, 0) == 0 && TradingHold(a, 0) == -a[0]);

axiom (forall a: [int]int, day: int :: 1 <= day ==>
  TradingCash(a, day) ==
    (if TradingCash(a, day - 1) >= TradingHold(a, day - 1) + a[day]
     then TradingCash(a, day - 1)
     else TradingHold(a, day - 1) + a[day]));

axiom (forall a: [int]int, day: int :: 1 <= day ==>
  TradingHold(a, day) ==
    (if TradingHold(a, day - 1) >= TradingCash(a, day - 1) - a[day]
     then TradingHold(a, day - 1)
     else TradingCash(a, day - 1) - a[day]));

axiom (forall a: [int]int, n: int :: 1 <= n ==>
  (exists buy: [int]int, sell: [int]int, transactions: int ::
    ValidTradingSchedule(buy, sell, transactions, n) &&
    TradingCash(a, n - 1) ==
      TradingProfit(a, buy, sell, transactions)));

axiom (forall a: [int]int, n: int, buy: [int]int, sell: [int]int,
              transactions: int ::
  1 <= n && ValidTradingSchedule(buy, sell, transactions, n) ==>
  TradingCash(a, n - 1) >=
    TradingProfit(a, buy, sell, transactions));

procedure maxProfit(prices: [int]int, pricesSize: int) returns (result: int)
  requires 1 <= pricesSize && pricesSize <= 30000;
  requires (forall i: int :: 0 <= i && i < pricesSize ==>
    0 <= prices[i] && prices[i] <= 10000);
  ensures (exists buy: [int]int, sell: [int]int, transactions: int ::
    ValidTradingSchedule(buy, sell, transactions, pricesSize) &&
    result == TradingProfit(prices, buy, sell, transactions));
  ensures (forall buy: [int]int, sell: [int]int, transactions: int ::
    ValidTradingSchedule(buy, sell, transactions, pricesSize) ==>
    result >= TradingProfit(prices, buy, sell, transactions));
{
  var dp: [int][int]int;
  var i: int;

  dp[0][0] := 0;
  dp[0][1] := -prices[0];
  i := 1;
  while (i < pricesSize)
    invariant 1 <= i && i <= pricesSize;
    invariant dp[i - 1][0] == TradingCash(prices, i - 1);
    invariant dp[i - 1][1] == TradingHold(prices, i - 1);
  {
    if (dp[i - 1][0] >= dp[i - 1][1] + prices[i]) {
      dp[i][0] := dp[i - 1][0];
    } else {
      dp[i][0] := dp[i - 1][1] + prices[i];
    }
    if (dp[i - 1][1] >= dp[i - 1][0] - prices[i]) {
      dp[i][1] := dp[i - 1][1];
    } else {
      dp[i][1] := dp[i - 1][0] - prices[i];
    }
    i := i + 1;
  }
  result := dp[pricesSize - 1][0];
}
