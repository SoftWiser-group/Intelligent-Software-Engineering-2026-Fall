// Verify whether the matchsticks can form a square.

function lc473_side_sum(sticks: [int]int, side_of: [int]int, side: int, k: int) returns (int);

axiom (forall sticks: [int]int, side_of: [int]int, side: int :: lc473_side_sum(sticks, side_of, side, 0) == 0);

axiom (forall sticks: [int]int, side_of: [int]int, side: int, k: int :: 0 < k ==> lc473_side_sum(sticks, side_of, side, k) == lc473_side_sum(sticks, side_of, side, k - 1) + (if side_of[k - 1] == side then sticks[k - 1] else 0));
function lc473_total(sticks: [int]int, k: int) returns (int);

axiom (forall s: [int]int :: lc473_total(s, 0) == 0);

axiom (forall s: [int]int, k: int :: 0 < k ==> lc473_total(s, k) == lc473_total(s, k - 1) + s[k - 1]);
function lc473_sorted(original: [int]int, n: int, p: int) returns (int);

axiom (forall a: [int]int, n: int ::
  lc473_total((lambda p: int :: lc473_sorted(a, n, p)), n) == lc473_total(a, n));
function lc473_possible(sticks: [int]int, n: int, index: int, edges: [int]int, len: int) returns (bool);
function lc473_any_side(sticks: [int]int, n: int, index: int, edges: [int]int, len: int, upto: int) returns (bool);

axiom (forall s: [int]int, n: int, edges: [int]int, len: int ::
  lc473_possible(s, n, n, edges, len));

axiom (forall s: [int]int, n: int, index: int, edges: [int]int, len: int ::
  !lc473_any_side(s, n, index, edges, len, 0));

axiom (forall s: [int]int, n: int, index: int, edges: [int]int, len: int, upto: int ::
  0 <= upto && upto < 4 ==>
  (lc473_any_side(s, n, index, edges, len, upto + 1) <==>
   lc473_any_side(s, n, index, edges, len, upto) ||
   (edges[upto] + s[index] <= len &&
    lc473_possible(s, n, index + 1, edges[upto := edges[upto] + s[index]], len))));

axiom (forall s: [int]int, n: int, index: int, edges: [int]int, len: int :: 0 <= index && index < n ==>
  (lc473_possible(s, n, index, edges, len) <==> lc473_any_side(s, n, index, edges, len, 4)));
function lc473_square(sticks: [int]int, n: int) returns (bool) {
  (exists side_of: [int]int :: (forall i: int :: 0 <= i && i < n ==> 0 <= side_of[i] && side_of[i] < 4) &&
    lc473_side_sum(sticks, side_of, 0, n) == lc473_side_sum(sticks, side_of, 1, n) &&
    lc473_side_sum(sticks, side_of, 1, n) == lc473_side_sum(sticks, side_of, 2, n) &&
    lc473_side_sum(sticks, side_of, 2, n) == lc473_side_sum(sticks, side_of, 3, n))
}

axiom (forall original: [int]int, sorted: [int]int, n: int, len: int, zero: [int]int ::
  len * 4 == lc473_total(original, n) &&
  (forall p: int :: 0 <= p && p < n ==> sorted[p] == lc473_sorted(original, n, p)) &&
  (forall side: int :: 0 <= side && side < 4 ==> zero[side] == 0) ==>
  (lc473_possible(sorted, n, 0, zero, len) <==> lc473_square(original, n)));

axiom (forall sticks: [int]int, n: int :: lc473_square(sticks, n) ==> lc473_total(sticks, n) mod 4 == 0);

procedure lc473_qsort(sticks: [int]int, n: int) returns (sorted: [int]int)
  requires 0 <= n;
  ensures (forall p: int :: 0 <= p && p < n ==> sorted[p] == lc473_sorted(sticks, n, p));
{
  var p: int; p := 0;
  while (p < n)
    invariant 0 <= p && p <= n;
    invariant (forall q: int :: 0 <= q && q < p ==> sorted[q] == lc473_sorted(sticks, n, q));
  { sorted[p] := lc473_sorted(sticks, n, p); p := p + 1; }
}

procedure dfs(sticks: [int]int, n: int, index: int, edgesIn: [int]int, len: int)
  returns (result: int, edgesOut: [int]int)
  requires 0 <= index && index <= n;
  ensures result == 0 || result == 1;
  ensures (result == 1) <==> lc473_possible(sticks, n, index, edgesIn, len);
{
  var edges: [int]int; var i: int; var child: int; var childEdges: [int]int;
  edges := edgesIn;
  if (index == n) { result := 1; edgesOut := edges; return; }
  i := 0; result := 0;
  while (i < 4)
    invariant 0 <= i && i <= 4;
    invariant (result == 1) <==> lc473_any_side(sticks, n, index, edgesIn, len, i);
    invariant edges == edgesIn;
  {
    edges[i] := edges[i] + sticks[index];
    if (edges[i] <= len) {
      call child, childEdges := dfs(sticks, n, index + 1, edges, len);
      if (child == 1) { result := 1; edgesOut := childEdges; return; }
    }
    edges[i] := edges[i] - sticks[index];
    i := i + 1;
  }
  edgesOut := edges;
}

procedure makesquare(in_matchsticks: [int]int, in_matchsticksSize: int) returns (result: int)
  requires 1 <= in_matchsticksSize && in_matchsticksSize <= 15;
  requires (forall i: int :: 0 <= i && i < in_matchsticksSize ==> 1 <= in_matchsticks[i] && in_matchsticks[i] <= 100000000);
  ensures result == 0 || result == 1;
  ensures (result == 1) <==> (exists side_of: [int]int :: (forall i: int :: 0 <= i && i < in_matchsticksSize ==> 0 <= side_of[i] && side_of[i] < 4) && lc473_side_sum(in_matchsticks, side_of, 0, in_matchsticksSize) == lc473_side_sum(in_matchsticks, side_of, 1, in_matchsticksSize) && lc473_side_sum(in_matchsticks, side_of, 1, in_matchsticksSize) == lc473_side_sum(in_matchsticks, side_of, 2, in_matchsticksSize) && lc473_side_sum(in_matchsticks, side_of, 2, in_matchsticksSize) == lc473_side_sum(in_matchsticks, side_of, 3, in_matchsticksSize));
{
  var totalLen: int; var i: int; var sorted: [int]int; var edges: [int]int; var finalEdges: [int]int;
  totalLen := 0; i := 0;
  while (i < in_matchsticksSize)
    invariant 0 <= i && i <= in_matchsticksSize;
    invariant totalLen == lc473_total(in_matchsticks, i);
  { totalLen := totalLen + in_matchsticks[i]; i := i + 1; }
  if (totalLen mod 4 != 0) { result := 0; return; }
  assert totalLen == 4 * (totalLen div 4);
  call sorted := lc473_qsort(in_matchsticks, in_matchsticksSize);
  edges := (lambda side: int :: 0);
  call result, finalEdges := dfs(sorted, in_matchsticksSize, 0, edges, totalLen div 4);
  assert (result == 1) <==> lc473_square(in_matchsticks, in_matchsticksSize);
}
