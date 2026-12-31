/* Count ordered sums that reach the target. */
int combinationSum4(int *nums, int numsSize, int target) {
    int ways[1001];
    ways[0] = 1;
    for (int total = 1; total <= target; total++) {
        int count = 0;
        for (int j = 0; j < numsSize; j++) {
            if (nums[j] <= total) {
                int add = ways[total - nums[j]];
                if (count > 2147483647 - add)
                    count = 2147483647;
                else
                    count += add;
            }
        }
        ways[total] = count;
    }
    return ways[target];
}
