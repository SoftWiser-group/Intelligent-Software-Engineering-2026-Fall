// Verify the maximum profit from at most two trades.

function AtMostTwoProfit(a: [int]int, n: int, p: int) returns (bool) {
  p == 0 ||
  (exists b: int, s: int ::
    0 <= b && b < s && s < n && p == a[s] - a[b]) ||
  (exists b1: int, s1: int, b2: int, s2: int ::
    0 <= b1 && b1 < s1 && s1 < b2 && b2 < s2 && s2 < n &&
    p == a[s1] - a[b1] + a[s2] - a[b2])
}

function BuyOne(a: [int]int, day: int) returns (int);
function SellOne(a: [int]int, day: int) returns (int);
function BuyTwo(a: [int]int, day: int) returns (int);
function SellTwo(a: [int]int, day: int) returns (int);

axiom (forall a: [int]int ::
  BuyOne(a, 0) == -a[0] && SellOne(a, 0) == 0 &&
  BuyTwo(a, 0) == -a[0] && SellTwo(a, 0) == 0);

axiom (forall a: [int]int, day: int :: 1 <= day ==>
  BuyOne(a, day) ==
    (if BuyOne(a, day - 1) < -a[day]
     then -a[day] else BuyOne(a, day - 1)));

axiom (forall a: [int]int, day: int :: 1 <= day ==>
  SellOne(a, day) ==
    (if SellOne(a, day - 1) < BuyOne(a, day) + a[day]
     then BuyOne(a, day) + a[day] else SellOne(a, day - 1)));

axiom (forall a: [int]int, day: int :: 1 <= day ==>
  BuyTwo(a, day) ==
    (if BuyTwo(a, day - 1) < SellOne(a, day) - a[day]
     then SellOne(a, day) - a[day] else BuyTwo(a, day - 1)));

axiom (forall a: [int]int, day: int :: 1 <= day ==>
  SellTwo(a, day) ==
    (if SellTwo(a, day - 1) < BuyTwo(a, day) + a[day]
     then BuyTwo(a, day) + a[day] else SellTwo(a, day - 1)));

axiom (forall a: [int]int, n: int :: 1 <= n ==>
  AtMostTwoProfit(a, n, SellTwo(a, n - 1)));

axiom (forall a: [int]int, n: int, p: int ::
  1 <= n && AtMostTwoProfit(a, n, p) ==>
  SellTwo(a, n - 1) >= p);

procedure maxProfit(prices: [int]int, pricesSize: int) returns (result: int)
  requires 1 <= pricesSize && pricesSize <= 100000;
  requires (forall i: int :: 0 <= i && i < pricesSize ==>
    0 <= prices[i] && prices[i] <= 100000);
  ensures AtMostTwoProfit(prices, pricesSize, result);
  ensures (forall p: int :: AtMostTwoProfit(prices, pricesSize, p) ==>
    result >= p);
{
  var buy1: int;
  var sell1: int;
  var buy2: int;
  var sell2: int;
  var i: int;

  buy1 := -prices[0];
  sell1 := 0;
  buy2 := -prices[0];
  sell2 := 0;
  i := 1;
  while (i < pricesSize)
    invariant 1 <= i && i <= pricesSize;
    invariant buy1 == BuyOne(prices, i - 1);
    invariant sell1 == SellOne(prices, i - 1);
    invariant buy2 == BuyTwo(prices, i - 1);
    invariant sell2 == SellTwo(prices, i - 1);
  {
    if (buy1 < -prices[i]) {
      buy1 := -prices[i];
    } else {
      buy1 := buy1;
    }
    if (sell1 < buy1 + prices[i]) {
      sell1 := buy1 + prices[i];
    } else {
      sell1 := sell1;
    }
    if (buy2 < sell1 - prices[i]) {
      buy2 := sell1 - prices[i];
    } else {
      buy2 := buy2;
    }
    if (sell2 < buy2 + prices[i]) {
      sell2 := buy2 + prices[i];
    } else {
      sell2 := sell2;
    }
    i := i + 1;
  }
  result := sell2;
}
