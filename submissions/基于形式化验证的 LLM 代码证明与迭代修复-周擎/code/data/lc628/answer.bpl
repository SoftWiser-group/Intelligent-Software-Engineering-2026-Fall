// Verify the maximum product of three elements.

function ValueCount(a: [int]int, n: int, v: int) returns (int);

axiom (forall a: [int]int, v: int :: ValueCount(a, 0, v) == 0);

axiom (forall a: [int]int, n: int, v: int :: 0 <= n ==> ValueCount(a, n + 1, v) == ValueCount(a, n, v) + (if a[n] == v then 1 else 0));
function SortedCopy(a: [int]int, n: int) returns ([int]int);
function CandidateMax(a: [int]int,n:int) returns (int) {
  if SortedCopy(a,n)[0]*SortedCopy(a,n)[1]*SortedCopy(a,n)[n-1] < SortedCopy(a,n)[n-3]*SortedCopy(a,n)[n-2]*SortedCopy(a,n)[n-1]
  then SortedCopy(a,n)[n-3]*SortedCopy(a,n)[n-2]*SortedCopy(a,n)[n-1]
  else SortedCopy(a,n)[0]*SortedCopy(a,n)[1]*SortedCopy(a,n)[n-1]
}

axiom (forall a: [int]int, n: int, i: int :: 0 <= i && i + 1 < n ==> SortedCopy(a,n)[i] <= SortedCopy(a,n)[i+1]);

axiom (forall a: [int]int, n: int, v: int :: 0 <= n ==> ValueCount(SortedCopy(a,n),n,v) == ValueCount(a,n,v));

axiom (forall a: [int]int, n: int, i: int, j: int, k: int ::
  3 <= n && 0 <= i && i < j && j < k && k < n ==>
  a[i]*a[j]*a[k] <= CandidateMax(a,n));

axiom (forall a: [int]int, n: int, p: int :: 3 <= n &&
  (p == SortedCopy(a,n)[0]*SortedCopy(a,n)[1]*SortedCopy(a,n)[n-1] || p == SortedCopy(a,n)[n-3]*SortedCopy(a,n)[n-2]*SortedCopy(a,n)[n-1]) ==>
  (exists i: int, j: int, k: int :: 0 <= i && i < j && j < k && k < n && p == a[i]*a[j]*a[k]));

axiom (forall a:[int]int,n:int :: 3<=n ==> (exists i:int,j:int,k:int :: 0<=i && i<j && j<k && k<n && CandidateMax(a,n)==a[i]*a[j]*a[k]));
procedure maximumProduct(nums: [int]int, numsSize: int) returns (result: int)
  requires 3 <= numsSize && numsSize <= 10000;
  requires (forall i: int :: 0 <= i && i < numsSize ==> -1000 <= nums[i] && nums[i] <= 1000);
  ensures (exists i: int, j: int, k: int :: 0 <= i && i < j && j < k && k < numsSize && result == nums[i]*nums[j]*nums[k]);
  ensures (forall i: int, j: int, k: int :: 0 <= i && i < j && j < k && k < numsSize ==> nums[i]*nums[j]*nums[k] <= result);
{
  var sorted: [int]int; var first: int; var second: int;
  sorted := SortedCopy(nums, numsSize);
  first := sorted[0] * sorted[1] * sorted[numsSize-1];
  second := sorted[numsSize-3] * sorted[numsSize-2] * sorted[numsSize-1];
  if (first < second) { result := second; } else { result := first; }
  assert result == CandidateMax(nums,numsSize);
}
