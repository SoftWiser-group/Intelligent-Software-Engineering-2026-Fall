// Verify the divisibility test for subarray sums.

function PrefixSum(A: [int]int, n: int) returns (int);
function lc523_prefix_key(A:[int]int,n:int) returns (int);

axiom (forall A:[int]int,n:int :: { lc523_prefix_key(A,n) } lc523_prefix_key(A,n)==0);

axiom (forall A: [int]int :: PrefixSum(A, 0) == 0);

axiom (forall A: [int]int, n: int :: { PrefixSum(A,n+1), lc523_prefix_key(A,n) } 0 <= n ==> PrefixSum(A, n + 1) == PrefixSum(A, n) + A[n]);
function lc523_state(a: [int]int, n: int, k: int, i: int, remainder: int,
                     present: [int]bool, first: [int]int) returns (bool);
function lc523_key(i:int,remainder:int) returns (int);

axiom (forall i:int,remainder:int :: { lc523_key(i,remainder) } lc523_key(i,remainder)==0);
function lc523_has_subarray(a:[int]int,n:int,k:int) returns (bool);

axiom (forall a:[int]int,n:int,k:int :: lc523_has_subarray(a,n,k) <==>
  (exists left:int,right:int :: 0<=left && left+2<=right && right<=n && (PrefixSum(a,right)-PrefixSum(a,left)) mod k==0));

axiom (forall a:[int]int,n:int,k:int :: n<2 ==> !lc523_has_subarray(a,n,k));

axiom (forall a: [int]int, n: int, k: int, present: [int]bool, first: [int]int ::
  present[0] && first[0] == -1 && (forall r: int :: r != 0 ==> !present[r]) ==>
  lc523_state(a, n, k, 0, 0, present, first));

axiom (forall a: [int]int, n: int, k: int, i: int, rem: int, present: [int]bool, first: [int]int ::
  lc523_state(a, n, k, i, rem, present, first) && i < n &&
  present[(rem + a[i]) mod k] && i - first[(rem + a[i]) mod k] >= 2 ==>
  lc523_has_subarray(a,n,k));

axiom (forall a: [int]int, n: int, k: int, i: int, rem: int, present: [int]bool, first: [int]int ::
  { lc523_state(a,n,k,i,rem,present,first), lc523_key(i,rem) }
  lc523_state(a, n, k, i, rem, present, first) && i < n && present[(rem + a[i]) mod k] &&
  i - first[(rem + a[i]) mod k] < 2 ==>
  lc523_state(a, n, k, i + 1, (rem + a[i]) mod k, present, first));

axiom (forall a: [int]int, n: int, k: int, i: int, rem: int, present: [int]bool, first: [int]int ::
  { lc523_state(a,n,k,i,rem,present,first), lc523_key(i,rem) }
  lc523_state(a, n, k, i, rem, present, first) && i < n && !present[(rem + a[i]) mod k] ==>
  lc523_state(a, n, k, i + 1, (rem + a[i]) mod k,
    present[(rem + a[i]) mod k := true], first[(rem + a[i]) mod k := i]));

axiom (forall a: [int]int, n: int, k: int, rem: int, present: [int]bool, first: [int]int ::
  lc523_state(a, n, k, n, rem, present, first) ==>
  !lc523_has_subarray(a,n,k));

procedure checkSubarraySum(in_nums: [int]int, in_numsSize: int, in_k: int) returns (result: int)
  requires 1 <= in_numsSize && in_numsSize <= 100000;
  requires (forall i: int :: 0 <= i && i < in_numsSize ==> 0 <= in_nums[i] && in_nums[i] <= 1000000000);
  requires 0 <= PrefixSum(in_nums, in_numsSize) && PrefixSum(in_nums, in_numsSize) <= 2147483647;
  requires 1 <= in_k && in_k <= 2147483647;
  ensures result == (if lc523_has_subarray(in_nums,in_numsSize,in_k) then 1 else 0);
{
  var m: int; var present: [int]bool; var first: [int]int;
  var remainder: int; var i: int; var prevIndex: int;
  m := in_numsSize;
  if (m < 2) { result := 0; return; }
  present := (lambda r: int :: false); present[0] := true; first[0] := -1;
  remainder := 0; i := 0;
  while (i < m)
    invariant 0 <= i && i <= m;
    invariant lc523_state(in_nums, m, in_k, i, remainder, present, first);
  {
    assert lc523_key(i,remainder)==0;
    remainder := (remainder + in_nums[i]) mod in_k;
    if (present[remainder]) {
      prevIndex := first[remainder];
      if (i - prevIndex >= 2) { result := 1; return; }
    } else {
      present[remainder] := true; first[remainder] := i;
    }
    i := i + 1;
  }
  result := 0;
}
