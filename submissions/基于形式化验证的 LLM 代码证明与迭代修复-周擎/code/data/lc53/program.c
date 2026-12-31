/* Find the maximum subarray sum. */
int maxSubArray(int *nums, int numsSize) {
    int pre = 0, maxAns = nums[0];
    for (int i = 0; i < numsSize; ++i) {
        if (pre < 0)
            pre = 0;
        pre += nums[i];
        if (pre > maxAns)
            maxAns = pre;
    }
    return maxAns;
}
