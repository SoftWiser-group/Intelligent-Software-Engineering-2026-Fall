// Verify the maximum container area.

function Area(height: [int]int, i: int, j: int) returns (int) {
  (j - i) * (if height[i] <= height[j] then height[i] else height[j])
}

procedure maxArea(height: [int]int, heightSize: int) returns (result: int)
  requires 2 <= heightSize && heightSize <= 100000;
  requires (forall k: int :: 0 <= k && k < heightSize ==>
    0 <= height[k] && height[k] <= 10000);
  ensures (forall i: int, j: int :: 0 <= i && i < j && j < heightSize ==>
    result >= Area(height, i, j));
  ensures (exists i: int, j: int :: 0 <= i && i < j && j < heightSize &&
    result == Area(height, i, j));
{
  var ans: int;
  var left: int;
  var right: int;
  var area: int;

  ans := 0;
  left := 0;
  right := heightSize - 1;
  while (left < right)
    invariant 0 <= left && left <= right && right < heightSize;
    invariant 0 <= ans;
    invariant (forall i: int, j: int ::
      0 <= i && i < j && j < heightSize && (i < left || right < j) ==>
      ans >= Area(height, i, j));
    invariant (left == 0 && right == heightSize - 1 && ans == 0) ||
      (exists i: int, j: int :: 0 <= i && i < j && j < heightSize &&
        ans == Area(height, i, j));
  {
    area := Area(height, left, right);
    if (area > ans) {
      ans := area;
    }
    if (height[left] < height[right]) {
      left := left + 1;
    } else {
      right := right - 1;
    }
  }
  result := ans;
}
