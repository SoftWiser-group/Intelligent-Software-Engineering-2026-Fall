// Verify flower placement without adjacent plantings.

function lc605_can_plant(bed: [int]int, n: int, wanted: int) returns (bool) {
  (exists planted: [int]int, added: [int]int :: added[0] == 0 &&
    (forall i: int :: 0 <= i && i < n ==> (planted[i] == 0 || planted[i] == 1) &&
      (bed[i] == 1 ==> planted[i] == 1) &&
      added[i + 1] == added[i] + (if bed[i] == 0 && planted[i] == 1 then 1 else 0)) &&
    (forall i: int :: 0 <= i && i + 1 < n ==> !(planted[i] == 1 && planted[i + 1] == 1)) &&
    wanted <= added[n])
}
function lc605_state(bed: [int]int, n: int, i: int, count: int, prev: int) returns (bool);

axiom (forall bed: [int]int, n: int :: lc605_state(bed, n, 0, 0, -1));

axiom (forall bed:[int]int,n:int,i:int,count:int,prev:int :: lc605_state(bed,n,i,count,prev) ==> -1<=prev && prev<i);

axiom (forall bed: [int]int, n: int, i: int, count: int, prev: int ::
  lc605_state(bed, n, i, count, prev) && 0 <= i && i < n && bed[i] == 0 ==>
  lc605_state(bed, n, i + 1, count, prev));

axiom (forall bed: [int]int, n: int, i: int, count: int ::
  lc605_state(bed, n, i, count, -1) && 0 <= i && i < n && bed[i] == 1 ==>
  lc605_state(bed, n, i + 1, count + i div 2, i));

axiom (forall bed: [int]int, n: int, i: int, count: int, prev: int ::
  lc605_state(bed, n, i, count, prev) && 0 <= prev && prev < i && i < n && bed[i] == 1 ==>
  lc605_state(bed, n, i + 1, count + (i - prev - 2) div 2, i));

axiom (forall bed: [int]int, n: int, count: int, prev: int, wanted: int ::
  lc605_state(bed, n, n, count, prev) ==>
  (lc605_can_plant(bed, n, wanted) <==>
   (count + (if prev < 0 then (n + 1) div 2 else (n - prev - 1) div 2) >= wanted)));

procedure canPlaceFlowers(in_flowerbed: [int]int, in_flowerbedSize: int, in_n: int) returns (result: int)
  requires 1 <= in_flowerbedSize && in_flowerbedSize <= 20000;
  requires (forall i: int :: 0 <= i && i < in_flowerbedSize ==> in_flowerbed[i] == 0 || in_flowerbed[i] == 1);
  requires (forall i: int :: 0 <= i && i + 1 < in_flowerbedSize ==> !(in_flowerbed[i] == 1 && in_flowerbed[i + 1] == 1));
  requires 0 <= in_n && in_n <= in_flowerbedSize;
  ensures result == (if lc605_can_plant(in_flowerbed,in_flowerbedSize,in_n) then 1 else 0);
{
  var count: int; var prev: int; var i: int;
  count := 0; prev := -1; i := 0;
  while (i < in_flowerbedSize)
    invariant 0 <= i && i <= in_flowerbedSize;
    invariant lc605_state(in_flowerbed, in_flowerbedSize, i, count, prev);
  {
    if (in_flowerbed[i] == 1) {
      if (prev < 0) { count := count + i div 2; }
      else { count := count + (i - prev - 2) div 2; }
      prev := i;
    }
    i := i + 1;
  }
  if (prev < 0) { count := count + (in_flowerbedSize + 1) div 2; }
  else { count := count + (in_flowerbedSize - prev - 1) div 2; }
  if (count >= in_n) { result := 1; } else { result := 0; }
}
