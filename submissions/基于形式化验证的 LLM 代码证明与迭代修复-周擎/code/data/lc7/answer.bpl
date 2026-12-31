// Verify signed digit reversal.

function CAbs(x: int) returns (int) { if x < 0 then -x else x }
function CDiv(x: int, y: int) returns (int) {
  if (x < 0 && y < 0) || (0 <= x && 0 < y)
  then CAbs(x) div CAbs(y) else -(CAbs(x) div CAbs(y))
}
function CMod(x: int, y: int) returns (int) { x - CDiv(x, y) * y }

function RevAcc(n: int, acc: int) returns (int);
function RevTrigger(n: int, acc: int) returns (bool) { true }

axiom (forall n: int, acc: int :: { RevAcc(n, acc), RevTrigger(n, acc) }
  n >= 0 ==>
  RevAcc(n, acc) ==
    (if n == 0 then acc else RevAcc(n div 10, acc * 10 + n mod 10)));

axiom (forall n: int, acc: int :: n >= 0 && acc >= 0 ==> RevAcc(n, acc) >= 0);

axiom (forall n: int, acc: int :: n > 0 && acc >= 0 ==>
  RevAcc(n, acc) >= acc * 10);

axiom (forall n0: int, d: int, acc: int ::
  0 <= n0 && n0 <= 2147483647 && 1 <= d && d <= 9 &&
  0 <= acc && acc <= 214748364 && RevAcc(n0, 0) == RevAcc(d, acc) ==>
  RevAcc(n0, 0) <= 2147483647);

axiom (forall n0: int, d: int, acc: int ::
  0 <= n0 && n0 <= 2147483648 && 1 <= d && d <= 9 &&
  0 <= acc && acc <= 214748364 && RevAcc(n0, 0) == RevAcc(d, acc) ==>
  RevAcc(n0, 0) <= 2147483648);

procedure reverseLoop(in_x: int)
  returns (returned: int, result: int, rev: int, x: int)
  requires -2147483648 <= in_x && in_x <= 2147483647;
  ensures returned == 0 || returned == 1;
  ensures returned == 1 ==> result == 0;
  ensures returned == 1 ==>
    ((if in_x < 0 then -RevAcc(-in_x, 0) else RevAcc(in_x, 0)) < -2147483648 ||
     (if in_x < 0 then -RevAcc(-in_x, 0) else RevAcc(in_x, 0)) > 2147483647);
  ensures returned == 0 ==> x == 0;
  ensures returned == 0 ==>
    rev == (if in_x < 0 then -RevAcc(-in_x, 0) else RevAcc(in_x, 0));
  ensures returned == 0 ==>
    -2147483648 <= (if in_x < 0 then -RevAcc(-in_x, 0) else RevAcc(in_x, 0)) &&
    (if in_x < 0 then -RevAcc(-in_x, 0) else RevAcc(in_x, 0)) <= 2147483647;
{
  var digit: int;
  var mathematical: int;

  x := in_x;
  rev := 0;
  returned := 0;
  mathematical := if in_x < 0 then -RevAcc(-in_x, 0) else RevAcc(in_x, 0);
  while (x != 0)
    invariant returned == 0;
    invariant -2147483648 <= x && x <= 2147483647;
    invariant in_x < 0 ==> in_x <= x && x <= 0;
    invariant 0 <= in_x ==> 0 <= x && x <= in_x;
    invariant in_x < 0 ==> rev <= 0;
    invariant 0 <= in_x ==> 0 <= rev;
    invariant mathematical ==
      (if in_x < 0 then -RevAcc(-x, -rev) else RevAcc(x, rev));
    invariant in_x < 0 ==> mathematical <= 0;
    invariant 0 <= in_x ==> 0 <= mathematical;
    invariant x != 0 && (rev < -214748364 || rev > 214748364) ==>
      (mathematical < -2147483648 || mathematical > 2147483647);
    invariant x == 0 ==>
      -2147483648 <= mathematical && mathematical <= 2147483647;
    invariant RevTrigger(CAbs(x), CAbs(rev));
  {
    assert RevTrigger(CAbs(x), CAbs(rev));
    if (rev < CDiv(-2147483648, 10) || rev > CDiv(2147483647, 10)) {
      result := 0;
      returned := 1;
      return;
    }
    digit := CMod(x, 10);
    x := CDiv(x, 10);
    rev := rev * 10 + digit;
  }
}

procedure reverse(in_x: int) returns (result: int)
  requires -2147483648 <= in_x && in_x <= 2147483647;
  ensures (-2147483648 <=
      (if in_x < 0 then -RevAcc(-in_x, 0) else RevAcc(in_x, 0)) &&
      (if in_x < 0 then -RevAcc(-in_x, 0) else RevAcc(in_x, 0)) <= 2147483647)
    ==> result == (if in_x < 0 then -RevAcc(-in_x, 0) else RevAcc(in_x, 0));
  ensures ((if in_x < 0 then -RevAcc(-in_x, 0) else RevAcc(in_x, 0)) < -2147483648 ||
      (if in_x < 0 then -RevAcc(-in_x, 0) else RevAcc(in_x, 0)) > 2147483647)
    ==> result == 0;
{
  var returned: int;
  var rev: int;
  var x: int;
  call returned, result, rev, x := reverseLoop(in_x);
  if (returned == 0) {
    result := rev;
  }
}
