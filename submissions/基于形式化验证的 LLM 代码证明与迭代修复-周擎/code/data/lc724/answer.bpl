// Verify the first index with equal side sums.

function IntRangeSum(a: [int]int, lo: int, hi: int) returns (int);

axiom (forall a: [int]int, lo: int, hi: int :: hi <= lo ==> IntRangeSum(a,lo,hi)==0);

axiom (forall a: [int]int, lo: int, hi: int :: lo < hi ==> IntRangeSum(a,lo,hi)==a[lo]+IntRangeSum(a,lo+1,hi));

axiom (forall a: [int]int, lo: int, mid: int, hi: int :: lo<=mid && mid<=hi ==>
  IntRangeSum(a,lo,hi)==IntRangeSum(a,lo,mid)+IntRangeSum(a,mid,hi));
procedure pivotIndex(nums: [int]int, numsSize: int) returns (result: int)
  requires 1 <= numsSize && numsSize <= 10000;
  requires (forall i: int :: 0 <= i && i < numsSize ==> -1000 <= nums[i] && nums[i] <= 1000);
  ensures -1 <= result && result < numsSize;
  ensures result==-1 ==> (forall i: int :: 0<=i && i<numsSize ==> IntRangeSum(nums,0,i)!=IntRangeSum(nums,i+1,numsSize));
  ensures 0<=result ==> IntRangeSum(nums,0,result)==IntRangeSum(nums,result+1,numsSize);
  ensures 0<=result ==> (forall i: int :: 0<=i && i<result ==> IntRangeSum(nums,0,i)!=IntRangeSum(nums,i+1,numsSize));
{
  var total: int; var sum: int; var i: int;
  total := 0; i := 0;
  while (i < numsSize)
    invariant 0<=i && i<=numsSize;
    invariant total==IntRangeSum(nums,0,i);
  {
    total := total+nums[i];
    i := i+1;
  }
  sum := 0; i := 0;
  while (i < numsSize)
    invariant 0<=i && i<=numsSize;
    invariant total==IntRangeSum(nums,0,numsSize);
    invariant sum==IntRangeSum(nums,0,i);
    invariant (forall j: int :: 0<=j && j<i ==> IntRangeSum(nums,0,j)!=IntRangeSum(nums,j+1,numsSize));
  {
    if (2*sum+nums[i] == total) {
      result := i;
      return;
    }
    sum := sum+nums[i];
    i := i+1;
  }
  result := -1;
}
