/* Find the shortest subarray length with sum at least the target. */
int minSubArrayLen(int target, int *nums, int numsSize) {
    int start = 0, total = 0, best = numsSize + 1;
    for (int end = 0; end < numsSize; ++end) {
        total += nums[end];
        while (total >= target) {
            int len = end - start + 1;
            if (len < best)
                best = len;
            total -= nums[start];
            start++;
        }
    }
    return best > numsSize ? 0 : best;
}
