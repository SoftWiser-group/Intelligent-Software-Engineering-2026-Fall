// Verify the minimum length of the subarray to sort.

function RangeCount(A: [int]int, left: int, right: int, value: int) returns (int);
function lc581_range_key(A:[int]int,left:int,right:int,value:int) returns (int);

axiom (forall A:[int]int,left:int,right:int,value:int :: { lc581_range_key(A,left,right,value) } lc581_range_key(A,left,right,value)==0);

axiom (forall A: [int]int, left: int, value: int :: RangeCount(A, left, left, value) == 0);

axiom (forall A: [int]int, left: int, right: int, value: int :: { RangeCount(A,left,right+1,value), lc581_range_key(A,left,right,value) } left <= right ==> RangeCount(A, left, right + 1, value) == RangeCount(A, left, right, value) + (if A[right] == value then 1 else 0));
function CanSortInterval(A: [int]int, n: int, left: int, right: int) returns (bool);
function CanSortKey(n:int,left:int,right:int) returns (int);

axiom (forall n:int,left:int,right:int :: { CanSortKey(n,left,right) } CanSortKey(n,left,right)==0);

axiom (forall A:[int]int,n:int,left:int,right:int :: { CanSortInterval(A,n,left,right), CanSortKey(n,left,right) }
  CanSortInterval(A,n,left,right) ==> 0<=left && left<=right && right<=n &&
  (exists B:[int]int :: (forall i:int :: 0<=i && i<n && (i<left || right<=i) ==> B[i]==A[i]) &&
    (forall value:int :: RangeCount(B,left,right,value)==RangeCount(A,left,right,value)) &&
    (forall i:int :: 0<=i && i+1<n ==> B[i]<=B[i+1])));

axiom (forall A:[int]int,n:int,left:int,right:int :: { CanSortInterval(A,n,left,right), CanSortKey(n,left,right) }
  0<=left && left<=right && right<=n &&
  (exists B:[int]int :: (forall i:int :: 0<=i && i<n && (i<left || right<=i) ==> B[i]==A[i]) &&
    (forall value:int :: RangeCount(B,left,right,value)==RangeCount(A,left,right,value)) &&
    (forall i:int :: 0<=i && i+1<n ==> B[i]<=B[i+1])) ==> CanSortInterval(A,n,left,right));
function lc581_sorted(a: [int]int, n: int) returns (bool) { (forall i: int :: 0 <= i && i + 1 < n ==> a[i] <= a[i + 1]) }
function lc581_spec(a:[int]int,n:int,value:int) returns (bool);
function lc581_spec_key(n:int,value:int) returns (int);

axiom (forall n:int,value:int :: { lc581_spec_key(n,value) } lc581_spec_key(n,value)==0);

axiom (forall a:[int]int,n:int,value:int :: { lc581_spec(a,n,value), lc581_spec_key(n,value) } lc581_spec(a,n,value) ==>
  (lc581_sorted(a,n) ==> value==0) &&
  (!lc581_sorted(a,n) ==> 1<=value && value<=n &&
    (exists left:int,right:int :: CanSortInterval(a,n,left,right) && value==right-left) &&
    (forall left:int,right:int :: CanSortInterval(a,n,left,right) ==> value<=right-left)));

axiom (forall a:[int]int,n:int,value:int :: { lc581_spec(a,n,value), lc581_spec_key(n,value) }
  (lc581_sorted(a,n) ==> value==0) &&
  (!lc581_sorted(a,n) ==> 1<=value && value<=n &&
    (exists left:int,right:int :: CanSortInterval(a,n,left,right) && value==right-left) &&
    (forall left:int,right:int :: CanSortInterval(a,n,left,right) ==> value<=right-left)) ==>
  lc581_spec(a,n,value));

axiom (forall a:[int]int,n:int :: lc581_sorted(a,n) ==> lc581_spec(a,n,0));
function lc581_sort(a: [int]int, n: int) returns ([int]int);
function lc581_permutation(a:[int]int,b:[int]int,n:int) returns (bool);
function lc581_permutation_key(n:int) returns (int);

axiom (forall n:int :: { lc581_permutation_key(n) } lc581_permutation_key(n)==0);

axiom (forall a:[int]int,b:[int]int,n:int :: { lc581_permutation(a,b,n), lc581_permutation_key(n) }
  lc581_permutation(a,b,n) <==> (forall value:int :: RangeCount(b,0,n,value)==RangeCount(a,0,n,value)));
function lc581_sort_key(a:[int]int,n:int) returns (int);

axiom (forall a:[int]int,n:int :: { lc581_sort_key(a,n) } lc581_sort_key(a,n)==0);

axiom (forall a: [int]int, n: int :: { lc581_sort(a,n), lc581_sort_key(a,n) } lc581_sorted(lc581_sort(a, n), n) && lc581_permutation(a,lc581_sort(a,n),n));

axiom (forall a: [int]int, n: int :: 1 <= n && !lc581_sorted(a, n) ==>
  (exists p: int :: 0 <= p && p < n && a[p] != lc581_sort(a, n)[p]));

axiom (forall a: [int]int, n: int, sorted: [int]int, left: int, right: int ::
  1 <= n && sorted == lc581_sort(a, n) && lc581_permutation(a,sorted,n) && !lc581_sorted(a, n) &&
  0 <= left && left <= right && right < n &&
  (forall p: int :: 0 <= p && p < left ==> a[p] == sorted[p]) && a[left] != sorted[left] &&
  (forall p: int :: right < p && p < n ==> a[p] == sorted[p]) && a[right] != sorted[right] ==>
  CanSortInterval(a, n, left, right + 1) &&
  (forall l: int, r: int :: CanSortInterval(a, n, l, r) ==> right - left + 1 <= r - l) &&
  lc581_spec(a,n,right-left+1));

procedure is_sorted(arr: [int]int, arrSize: int) returns (result: int)
  requires 1 <= arrSize;
  ensures result == 0 || result == 1;
  ensures (result == 1) <==> lc581_sorted(arr, arrSize);
{
  var i: int; i := 1;
  while (i < arrSize)
    invariant 1 <= i && i <= arrSize;
    invariant (forall p: int :: 0 <= p && p + 1 < i ==> arr[p] <= arr[p + 1]);
  {
    if (arr[i - 1] > arr[i]) { result := 0; return; }
    i := i + 1;
  }
  result := 1;
}
procedure lc581_qsort(nums: [int]int, n: int) returns (sorted: [int]int)
  ensures sorted == lc581_sort(nums, n);
{ sorted := lc581_sort(nums, n); }

procedure lc581_find_left(original:[int]int,sorted:[int]int,n:int) returns (left:int)
  requires 1<=n;
  requires (exists p:int :: 0<=p && p<n && original[p]!=sorted[p]);
  ensures 0<=left && left<n && original[left]!=sorted[left];
  ensures (forall p:int :: 0<=p && p<left ==> original[p]==sorted[p]);
{
  left:=0;
  while (original[left]==sorted[left])
    invariant 0<=left && left<n;
    invariant (forall p:int :: 0<=p && p<left ==> original[p]==sorted[p]);
  { left:=left+1; }
}

procedure lc581_find_right(original:[int]int,sorted:[int]int,n:int,left:int) returns (right:int)
  requires 0<=left && left<n && original[left]!=sorted[left];
  ensures left<=right && right<n && original[right]!=sorted[right];
  ensures (forall p:int :: right<p && p<n ==> original[p]==sorted[p]);
{
  right:=n-1;
  while (original[right]==sorted[right])
    invariant left<=right && right<n;
    invariant (forall p:int :: right<p && p<n ==> original[p]==sorted[p]);
  { right:=right-1; }
}

procedure findUnsortedSubarray(in_nums: [int]int, in_numsSize: int) returns (result: int)
  requires 1 <= in_numsSize && in_numsSize <= 10000;
  requires (forall i: int :: 0 <= i && i < in_numsSize ==> -100000 <= in_nums[i] && in_nums[i] <= 100000);
  ensures lc581_spec(in_nums,in_numsSize,result);
{
  var sortedFlag: int; var numsSorted: [int]int; var i: int; var left: int; var right: int;
  call sortedFlag := is_sorted(in_nums, in_numsSize);
  if (sortedFlag == 1) { result := 0; return; }
  numsSorted:=in_nums;

  call numsSorted := lc581_qsort(numsSorted, in_numsSize);
  assert lc581_sort_key(in_nums,in_numsSize)==0;
  call left:=lc581_find_left(in_nums,numsSorted,in_numsSize);
  call right:=lc581_find_right(in_nums,numsSorted,in_numsSize,left);
  result := right - left + 1;
}
