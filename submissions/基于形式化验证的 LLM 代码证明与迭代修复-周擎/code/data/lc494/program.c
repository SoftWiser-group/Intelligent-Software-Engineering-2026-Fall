/* Count sign assignments that yield the target sum. */
int findTargetSumWays(int *nums, int numsSize, int target) {
    int total = 0;
    for (int i = 0; i < numsSize; i++)
        total += nums[i];
    if (target > total || target < -total || (target + total) % 2 != 0)
        return 0;
    int want = (target + total) / 2;
    int ways[1001];
    ways[0] = 1;
    for (int j = 1; j <= want; j++)
        ways[j] = 0;
    for (int i = 0; i < numsSize; i++) {
        for (int j = want; j >= nums[i]; j--)
            ways[j] += ways[j - nums[i]];
    }
    return ways[want];
}
