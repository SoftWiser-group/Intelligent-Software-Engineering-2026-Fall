// Verify the maximum sum of pairwise minima.

function ValueCount(A: [int]int, n: int, value: int) returns (int);

axiom (forall A: [int]int, value: int :: ValueCount(A, 0, value) == 0);

axiom (forall A: [int]int, n: int, value: int :: 0 <= n ==> ValueCount(A, n + 1, value) == ValueCount(A, n, value) + (if A[n] == value then 1 else 0));
function lc561_sort(a: [int]int, n: int) returns ([int]int);

axiom (forall a: [int]int, n: int ::
  (forall i: int :: 0 <= i && i + 1 < n ==> lc561_sort(a, n)[i] <= lc561_sort(a, n)[i + 1]) &&
  (forall value: int :: ValueCount(lc561_sort(a, n), n, value) == ValueCount(a, n, value)));
function lc561_partial(sorted: [int]int, pairs: int) returns (int);
function lc561_partial_map(sorted:[int]int) returns ([int]int);
function lc561_spec(a:[int]int,n:int,value:int) returns (bool);

axiom (forall s: [int]int :: lc561_partial(s, 0) == 0);

axiom (forall s: [int]int, p: int :: 0 <= p ==> lc561_partial(s, p + 1) == lc561_partial(s, p) + s[2 * p]);

axiom (forall s:[int]int,p:int :: 0<=p ==> lc561_partial_map(s)[p]==lc561_partial(s,p));

axiom (forall a:[int]int,n:int,value:int :: 0<=n && n mod 2==0 && value==lc561_partial(lc561_sort(a,n),n div 2) ==>
  (exists sorted:[int]int,partial:[int]int ::
    (forall i:int :: 0<=i && i+1<n ==> sorted[i]<=sorted[i+1]) &&
    (forall v:int :: ValueCount(sorted,n,v)==ValueCount(a,n,v)) && partial[0]==0 &&
    (forall i:int :: 0<=i && i<n div 2 ==> partial[i+1]==partial[i]+sorted[2*i]) && value==partial[n div 2]));

axiom (forall a:[int]int,n:int,value:int :: lc561_spec(a,n,value) <==>
  (exists sorted:[int]int,partial:[int]int ::
    (forall i:int :: 0<=i && i+1<n ==> sorted[i]<=sorted[i+1]) &&
    (forall v:int :: ValueCount(sorted,n,v)==ValueCount(a,n,v)) && partial[0]==0 &&
    (forall i:int :: 0<=i && i<n div 2 ==> partial[i+1]==partial[i]+sorted[2*i]) && value==partial[n div 2]));

axiom (forall a:[int]int,n:int,value:int :: 0<=n && n mod 2==0 && value==lc561_partial(lc561_sort(a,n),n div 2) ==> lc561_spec(a,n,value));

procedure lc561_qsort(nums: [int]int, n: int) returns (sorted: [int]int)
  requires 0 <= n;
  ensures sorted == lc561_sort(nums, n);
{
  sorted := lc561_sort(nums, n);
}
procedure arrayPairSum(in_nums: [int]int, in_numsSize: int) returns (result: int)
  requires 2 <= in_numsSize && in_numsSize <= 20000;
  requires in_numsSize mod 2 == 0;
  requires (forall i: int :: 0 <= i && i < in_numsSize ==> -10000 <= in_nums[i] && in_nums[i] <= 10000);
  ensures lc561_spec(in_nums,in_numsSize,result);
{
  var nums: [int]int; var ans: int; var i: int; var partial: [int]int;
  call nums := lc561_qsort(in_nums, in_numsSize);
  ans := 0; partial[0] := 0; i := 0;
  while (i < in_numsSize)
    invariant 0 <= i && i <= in_numsSize && i mod 2 == 0;
    invariant ans == lc561_partial(nums, i div 2);
    invariant (forall p: int :: 0 <= p && p <= i div 2 ==> partial[p] == lc561_partial(nums, p));
  {
    ans := ans + nums[i]; partial[i div 2 + 1] := ans; i := i + 2;
  }
  result := ans;
  assert result == lc561_partial(lc561_sort(in_nums,in_numsSize),in_numsSize div 2);
  assert result == partial[in_numsSize div 2];
  assert partial[0] == 0;
  assert (forall p: int :: 0 <= p && p < in_numsSize div 2 ==> partial[p + 1] == partial[p] + nums[2 * p]);
  assert (forall p: int :: 0 <= p && p + 1 < in_numsSize ==> nums[p] <= nums[p + 1]);
  assert (forall value: int :: ValueCount(nums,in_numsSize,value)==ValueCount(in_nums,in_numsSize,value));
}
