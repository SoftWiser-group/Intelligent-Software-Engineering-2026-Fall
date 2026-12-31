/* Minimize the largest sum across k contiguous partitions. */
int splitArray(int *nums, int numsSize, int k) {
    int lo = 0, hi = 0;
    for (int i = 0; i < numsSize; i++) {
        if (nums[i] > lo)
            lo = nums[i];
        hi += nums[i];
    }
    while (lo < hi) {
        int bound = lo + (hi - lo) / 2;
        int pieces = 1, sum = 0;
        for (int i = 0; i < numsSize; i++) {
            if (sum + nums[i] > bound) {
                pieces++;
                sum = 0;
            }
            sum += nums[i];
        }
        if (pieces > k)
            lo = bound + 1;
        else
            hi = bound;
    }
    return lo;
}
