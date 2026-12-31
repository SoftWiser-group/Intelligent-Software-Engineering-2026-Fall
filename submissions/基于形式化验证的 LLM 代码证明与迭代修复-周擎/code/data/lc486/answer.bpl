// Verify the first player's optimal outcome.

function lc486_advantage(a: [int]int, left: int, right: int) returns (int);
function lc486_advantage_gate(a: [int]int, left: int, right: int) returns (bool);

axiom (forall a: [int]int, left: int, right: int :: left > right ==> lc486_advantage(a, left, right) == 0);

axiom (forall a: [int]int, left: int, right: int ::
  { lc486_advantage(a, left, right), lc486_advantage_gate(a, left, right) }
  left <= right ==> lc486_advantage(a, left, right) == (if a[left] - lc486_advantage(a, left + 1, right) >= a[right] - lc486_advantage(a, left, right - 1) then a[left] - lc486_advantage(a, left + 1, right) else a[right] - lc486_advantage(a, left, right - 1)));
function lc486_total(a: [int]int, start: int, end: int, turn: int) returns (int);
function lc486_key(start: int, end: int, turn: int) returns (int);

axiom (forall start: int, end: int, turn: int :: { lc486_key(start, end, turn) } lc486_key(start, end, turn) == 0);

axiom (forall a: [int]int, p: int, turn: int ::
  (turn == 1 || turn == -1) ==> lc486_total(a, p, p, turn) == a[p] * turn);

axiom (forall a: [int]int, start: int, end: int, turn: int ::
  { lc486_total(a, start, end, turn), lc486_key(start, end, turn) }
  start < end && (turn == 1 || turn == -1) ==>
  lc486_total(a, start, end, turn) ==
    (if (a[start] * turn + lc486_total(a, start + 1, end, -turn)) * turn >=
        (a[end] * turn + lc486_total(a, start, end - 1, -turn)) * turn
     then (a[start] * turn + lc486_total(a, start + 1, end, -turn))
     else (a[end] * turn + lc486_total(a, start, end - 1, -turn))));

axiom (forall a: [int]int, start: int, end: int :: start <= end ==>
  lc486_total(a, start, end, 1) == lc486_advantage(a, start, end));

procedure total(nums: [int]int, start: int, end: int, turn: int) returns (score: int)
  requires start <= end;
  requires turn == 1 || turn == -1;
  ensures score == lc486_total(nums, start, end, turn);
{
  var scoreStart: int;
  var scoreEnd: int;
  var sub: int;
  if (start == end) {
    score := nums[start] * turn;
    return;
  }
  assert lc486_key(start, end, turn) == 0;
  call sub := total(nums, start + 1, end, -turn);
  scoreStart := nums[start] * turn + sub;
  call sub := total(nums, start, end - 1, -turn);
  scoreEnd := nums[end] * turn + sub;
  if (scoreStart * turn >= scoreEnd * turn) {
    score := scoreStart * turn * turn;
  } else {
    score := scoreEnd * turn * turn;
  }
}

procedure predictTheWinner(in_nums: [int]int, in_numsSize: int) returns (result: int)
  requires 1 <= in_numsSize && in_numsSize <= 20;
  requires (forall i: int :: 0 <= i && i < in_numsSize ==> 0 <= in_nums[i] && in_nums[i] <= 10000000);
  ensures result == 0 || result == 1;
  ensures (result == 1) <==> lc486_advantage(in_nums, 0, in_numsSize - 1) >= 0;
{
  var score: int;
  call score := total(in_nums, 0, in_numsSize - 1, 1);
  if (score >= 0) { result := 1; } else { result := 0; }
}
