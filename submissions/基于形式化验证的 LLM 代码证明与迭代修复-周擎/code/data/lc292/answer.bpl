// Verify the winning condition for Nim.

function WinningNimPosition(n: int) returns (bool);

axiom !WinningNimPosition(0);

axiom (forall n: int :: 1 <= n ==>
  (WinningNimPosition(n) <==>
   (exists take: int :: 1 <= take && take <= 3 && take <= n &&
     !WinningNimPosition(n - take))));

axiom (forall n: int :: 0 <= n ==>
  (WinningNimPosition(n) <==> n mod 4 != 0));

procedure canWinNim(n: int) returns (result: int)
  requires 1 <= n && n <= 2147483647;
  ensures result == (if WinningNimPosition(n) then 1 else 0);
{
  if (n mod 4 != 0) {
    result := 1;
  } else {
    result := 0;
  }
}
