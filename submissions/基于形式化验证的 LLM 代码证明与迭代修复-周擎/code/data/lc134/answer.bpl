// Verify the starting station for a circular route.

function CircularSum(a: [int]int, n: int, start: int, steps: int)
  returns (int);

axiom (forall a: [int]int, n: int, start: int ::
  CircularSum(a, n, start, 0) == 0);

axiom (forall a: [int]int, n: int, start: int, steps: int ::
  0 < n && 0 <= steps ==>
  CircularSum(a, n, start, steps + 1) ==
    CircularSum(a, n, start, steps) + a[(start + steps) mod n]);

function GasFeasible(gas: [int]int, cost: [int]int,
                     n: int, start: int) returns (bool) {
  0 <= start && start < n &&
  (forall steps: int :: 1 <= steps && steps <= n ==>
    CircularSum(gas, n, start, steps) -
    CircularSum(cost, n, start, steps) >= 0)
}
function PrefixSafe(gas: [int]int, cost: [int]int,
                    n: int, start: int, count: int) returns (bool) {
  0 < n && 0 <= start && start < n && 0 <= count && count <= n &&
  (forall steps: int :: 1 <= steps && steps <= count ==>
    CircularSum(gas, n, start, steps) -
    CircularSum(cost, n, start, steps) >= 0)
}
function FirstFailure(gas: [int]int, cost: [int]int,
                      n: int, start: int, count: int) returns (bool) {
  0 < n && 0 <= start && start < n && 0 <= count && count < n &&
  PrefixSafe(gas, cost, n, start, count) &&
  CircularSum(gas, n, start, count + 1) -
    CircularSum(cost, n, start, count + 1) < 0
}
function EliminatedPrefix(gas: [int]int, cost: [int]int,
                          n: int, end: int) returns (bool) {
  0 <= end &&
  (forall s: int :: 0 <= s && s < end && s < n ==>
    !GasFeasible(gas, cost, n, s))
}

axiom (forall gas: [int]int, cost: [int]int, n: int,
              start: int, count: int ::
  0 < n && 0 <= start && start < n && 0 <= count && count < n &&
  PrefixSafe(gas, cost, n, start, count) &&
  CircularSum(gas, n, start, count + 1) -
    CircularSum(cost, n, start, count + 1) >= 0 ==>
  PrefixSafe(gas, cost, n, start, count + 1));

axiom (forall gas: [int]int, cost: [int]int, n: int,
              start: int, count: int ::
  EliminatedPrefix(gas, cost, n, start) &&
  FirstFailure(gas, cost, n, start, count) ==>
  EliminatedPrefix(gas, cost, n, start + count + 1));

procedure canCompleteCircuit(gas: [int]int, gasSize: int,
                             cost: [int]int, costSize: int)
  returns (result: int)
  requires gasSize == costSize;
  requires 1 <= gasSize && gasSize <= 100000;
  requires (forall i: int :: 0 <= i && i < gasSize ==>
    0 <= gas[i] && gas[i] <= 10000 &&
    0 <= cost[i] && cost[i] <= 10000);
  requires (forall s1: int, s2: int ::
    GasFeasible(gas, cost, gasSize, s1) &&
    GasFeasible(gas, cost, gasSize, s2) ==> s1 == s2);
  ensures (result == -1 &&
    (forall s: int :: 0 <= s && s < gasSize ==>
      !GasFeasible(gas, cost, gasSize, s))) ||
    GasFeasible(gas, cost, gasSize, result);
{
  var i: int;
  var sumOfGas: int;
  var sumOfCost: int;
  var cnt: int;
  var j: int;
  var failed: int;

  i := 0;
  assert EliminatedPrefix(gas, cost, gasSize, 0);
  while (i < gasSize)
    invariant 0 <= i && i <= 2 * gasSize;
    invariant EliminatedPrefix(gas, cost, gasSize, i);
  {
    sumOfGas := 0;
    sumOfCost := 0;
    cnt := 0;
    failed := 0;
    assert PrefixSafe(gas, cost, gasSize, i, 0);
    while (cnt < gasSize && failed == 0)
      invariant 0 <= cnt && cnt <= gasSize;
      invariant failed == 0 || failed == 1;
      invariant failed == 0 ==>
        sumOfGas == CircularSum(gas, gasSize, i, cnt) &&
        sumOfCost == CircularSum(cost, gasSize, i, cnt) &&
        PrefixSafe(gas, cost, gasSize, i, cnt);
      invariant failed == 1 ==>
        cnt < gasSize &&
        sumOfGas == CircularSum(gas, gasSize, i, cnt + 1) &&
        sumOfCost == CircularSum(cost, gasSize, i, cnt + 1) &&
        FirstFailure(gas, cost, gasSize, i, cnt);
    {
      j := (i + cnt) mod gasSize;
      sumOfGas := sumOfGas + gas[j];
      sumOfCost := sumOfCost + cost[j];
      assert sumOfGas == CircularSum(gas, gasSize, i, cnt + 1);
      assert sumOfCost == CircularSum(cost, gasSize, i, cnt + 1);
      if (sumOfCost > sumOfGas) {
        failed := 1;
      } else {
        assert PrefixSafe(gas, cost, gasSize, i, cnt + 1);
        cnt := cnt + 1;
      }
    }

    if (cnt == gasSize) {
      assert PrefixSafe(gas, cost, gasSize, i, gasSize);
      assert GasFeasible(gas, cost, gasSize, i);
      result := i;
      return;
    } else {
      assert failed == 1;
      assert FirstFailure(gas, cost, gasSize, i, cnt);
      assert EliminatedPrefix(gas, cost, gasSize, i + cnt + 1);
      i := i + cnt + 1;
    }
  }
  assert (forall s: int :: 0 <= s && s < gasSize ==>
    !GasFeasible(gas, cost, gasSize, s));
  result := -1;
}
