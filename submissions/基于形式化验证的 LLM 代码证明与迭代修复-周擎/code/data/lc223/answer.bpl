// Verify the union area of two rectangles.

function IntMin(x: int, y: int) returns (int) {
  if x <= y then x else y
}
function IntMax(x: int, y: int) returns (int) {
  if x >= y then x else y
}
function Nonnegative(x: int) returns (int) {
  if x >= 0 then x else 0
}

procedure computeArea(ax1: int, ay1: int, ax2: int, ay2: int,
                      bx1: int, by1: int, bx2: int, by2: int)
  returns (result: int)
  requires -10000 <= ax1 && ax1 <= ax2 && ax2 <= 10000;
  requires -10000 <= ay1 && ay1 <= ay2 && ay2 <= 10000;
  requires -10000 <= bx1 && bx1 <= bx2 && bx2 <= 10000;
  requires -10000 <= by1 && by1 <= by2 && by2 <= 10000;
  ensures result == (ax2 - ax1) * (ay2 - ay1) +
    (bx2 - bx1) * (by2 - by1) -
    Nonnegative(IntMin(ax2, bx2) - IntMax(ax1, bx1)) *
    Nonnegative(IntMin(ay2, by2) - IntMax(ay1, by1));
{
  var area1: int;
  var area2: int;
  var overlapWidth: int;
  var overlapHeight: int;
  var overlapArea: int;
  var positiveWidth: int;
  var positiveHeight: int;

  area1 := (ax2 - ax1) * (ay2 - ay1);
  area2 := (bx2 - bx1) * (by2 - by1);
  overlapWidth := IntMin(ax2, bx2) - IntMax(ax1, bx1);
  overlapHeight := IntMin(ay2, by2) - IntMax(ay1, by1);
  positiveWidth := Nonnegative(overlapWidth);
  positiveHeight := Nonnegative(overlapHeight);
  overlapArea := positiveWidth * positiveHeight;
  result := area1 + area2 - overlapArea;
}
