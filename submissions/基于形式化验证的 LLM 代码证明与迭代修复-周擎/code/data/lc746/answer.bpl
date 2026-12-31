// Verify the minimum stair climbing cost.

function StairMinCost(cost: [int]int, n: int) returns (int);

axiom (forall cost: [int]int :: StairMinCost(cost,0)==0 && StairMinCost(cost,1)==0);

axiom (forall cost: [int]int, n: int :: 2<=n ==> StairMinCost(cost,n)==
  (if StairMinCost(cost,n-1)+cost[n-1] <= StairMinCost(cost,n-2)+cost[n-2]
   then StairMinCost(cost,n-1)+cost[n-1] else StairMinCost(cost,n-2)+cost[n-2]));
procedure minCostClimbingStairs(cost: [int]int, costSize: int) returns (result: int)
  requires 2 <= costSize && costSize <= 1000;
  requires (forall i: int :: 0<=i && i<costSize ==> 0<=cost[i] && cost[i]<=999);
  ensures result == StairMinCost(cost,costSize);
{
  var dp: [int]int; var i: int; var left: int; var right: int;
  dp[0] := 0; dp[1] := 0; i := 2;
  while (i <= costSize)
    invariant 2<=i && i<=costSize+1;
    invariant (forall j: int :: 0<=j && j<i ==> dp[j]==StairMinCost(cost,j));
  {
    left := dp[i-1]+cost[i-1];
    right := dp[i-2]+cost[i-2];
    if (left <= right) { dp[i] := left; } else { dp[i] := right; }
    i := i+1;
  }
  result := dp[costSize];
}
