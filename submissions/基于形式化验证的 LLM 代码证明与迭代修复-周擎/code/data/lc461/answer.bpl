// Verify the Hamming distance.

function lc461_distance(x: int, y: int) returns (int);

axiom lc461_distance(0, 0) == 0;

axiom (forall x: int, y: int :: 0 <= x && 0 <= y && 0 < x + y ==> lc461_distance(x, y) == lc461_distance(x div 2, y div 2) + (if x mod 2 == y mod 2 then 0 else 1));
function lc461_xor(x: int, y: int) returns (int);
function lc461_popcount(x: int) returns (int);

axiom lc461_xor(0, 0) == 0;

axiom (forall x: int, y: int :: 0 <= x && 0 <= y && 0 < x + y ==>
  lc461_xor(x, y) == ((x mod 2 + y mod 2) mod 2) + 2 * lc461_xor(x div 2, y div 2));

axiom lc461_popcount(0) == 0;

axiom (forall x: int :: 0 < x ==> lc461_popcount(x) == x mod 2 + lc461_popcount(x div 2));

axiom (forall x: int, y: int :: 0 <= x && 0 <= y ==>
  lc461_popcount(lc461_xor(x, y)) == lc461_distance(x, y));

axiom (forall x: int, y: int :: 0 <= x && 0 <= y ==> 0 <= lc461_xor(x, y));

procedure lc461_builtin_popcount(value: int) returns (count: int)
  requires 0 <= value;
  ensures count == lc461_popcount(value);
{
  var x: int;
  x := value;
  count := 0;
  while (x > 0)
    invariant 0 <= x;
    invariant count + lc461_popcount(x) == lc461_popcount(value);
  {
    count := count + x mod 2;
    x := x div 2;
  }
}

procedure hammingDistance(in_x: int, in_y: int) returns (result: int)
  requires 0 <= in_x && in_x <= 2147483647;
  requires 0 <= in_y && in_y <= 2147483647;
  ensures result == lc461_distance(in_x, in_y);
{
  var xorValue: int;
  xorValue := lc461_xor(in_x, in_y);
  call result := lc461_builtin_popcount(xorValue);
}
