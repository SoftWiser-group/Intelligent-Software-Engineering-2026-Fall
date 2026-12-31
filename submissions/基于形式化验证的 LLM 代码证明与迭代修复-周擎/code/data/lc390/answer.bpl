// Verify the survivor of alternating elimination rounds.

function lc390_last(n: int) returns (int);

axiom lc390_last(1) == 1;

axiom (forall n: int :: 2 <= n ==> lc390_last(n) == 2 * (1 + n div 2 - lc390_last(n div 2)));

function lc390_state(n: int, round: int, first: int, count: int, step: int) returns (bool);

axiom (forall n: int :: 1 <= n ==> lc390_state(n, 0, 1, n, 1));

axiom (forall n: int, r: int, first: int, count: int, step: int ::
  lc390_state(n, r, first, count, step) && 1 < count && r mod 2 == 0 ==>
  lc390_state(n, r + 1, first + step, count div 2, step * 2));

axiom (forall n: int, r: int, first: int, count: int, step: int ::
  lc390_state(n, r, first, count, step) && 1 < count && r mod 2 != 0 ==>
  lc390_state(n, r + 1, (if count mod 2 == 0 then first else first + step), count div 2, step * 2));

axiom (forall n: int, r: int, first: int, step: int ::
  1 <= n && lc390_state(n, r, first, 1, step) ==> first == lc390_last(n));

procedure lastRemaining(in_n: int) returns (result: int)
  requires 1 <= in_n && in_n <= 1000000000;
  ensures result == lc390_last(in_n);
{
  var a1: int;
  var k: int;
  var cnt: int;
  var step: int;
  a1 := 1;
  k := 0;
  cnt := in_n;
  step := 1;
  while (cnt > 1)
    invariant 1 <= cnt;
    invariant 0 <= k;
    invariant 1 <= step;
    invariant lc390_state(in_n, k, a1, cnt, step);
  {
    if (k mod 2 == 0) {
      a1 := a1 + step;
    } else {
      if (cnt mod 2 == 0) {
        a1 := a1;
      } else {
        a1 := a1 + step;
      }
    }
    k := k + 1;
    cnt := cnt div 2;
    step := step * 2;
  }
  result := a1;
}
