// Verify the maximum stock profit after fees.

function MaxInt(left: int, right: int) returns (int) { if left < right then right else left }
procedure maxProfit(prices: [int]int, pricesSize: int, fee: int) returns (result: int)
  requires 1 <= pricesSize && pricesSize <= 50000;
  requires (forall i: int :: 0 <= i && i < pricesSize ==> 1 <= prices[i] && prices[i] < 50000);
  requires 0 <= fee && fee < 50000;
  ensures (exists cash: [int]int, hold: [int]int :: cash[0]==0 && hold[0]==-prices[0] &&
    (forall day: int :: 1<=day && day<pricesSize ==>
      cash[day]==MaxInt(cash[day-1],hold[day-1]+prices[day]-fee) &&
      hold[day]==MaxInt(hold[day-1],cash[day-1]-prices[day])) && result==cash[pricesSize-1]);
{
  var cash: [int]int; var hold: [int]int; var i: int;
  cash[0] := 0;
  hold[0] := -prices[0];
  i := 1;
  while (i < pricesSize)
    invariant 1 <= i && i <= pricesSize;
    invariant cash[0]==0 && hold[0]==-prices[0];
    invariant (forall day: int :: 1<=day && day<i ==>
      cash[day]==MaxInt(cash[day-1],hold[day-1]+prices[day]-fee) &&
      hold[day]==MaxInt(hold[day-1],cash[day-1]-prices[day]));
  {
    cash[i] := MaxInt(cash[i-1],hold[i-1]+prices[i]-fee);
    hold[i] := MaxInt(hold[i-1],cash[i-1]-prices[i]);
    i := i+1;
  }
  result := cash[pricesSize-1];
}
