// Verify the integer square root.

procedure mySqrt(x: int) returns (result: int)
  requires x >= 0;
  requires 0 <= x && x <= 2147483647;
  ensures result >= 0;
  ensures result * result <= x && x < (result + 1) * (result + 1);
{
  var left: int;
  var right: int;
  var m: int;

  left := 0;
  if (46340 < x) {
    right := 46341;
  } else {
    right := x + 1;
  }
  assert left * left <= x;
  assert right * right > x;

  while (left + 1 < right)
    invariant 0 <= left && left < right;
    invariant right <= 46341;
    invariant left * left <= x;
    invariant right * right > x;
  {
    m := (left + right) div 2;
    assert left < m && m < right;
    assert 0 <= m && m <= 46340;
    if (m * m <= x) {
      left := m;
    } else {
      right := m;
    }
  }
  assert right == left + 1;
  result := left;
}
