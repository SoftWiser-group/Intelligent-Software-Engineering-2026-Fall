/* Minimize additions needed to cover all subset sums through n. */
int minPatches(int *nums, int numsSize, int n) {
    long long gap = 1;
    int i = 0, patches = 0;
    while (gap <= n) {
        if (i < numsSize && nums[i] <= gap) {
            gap += nums[i];
            i++;
        } else {
            gap *= 2;
            patches++;
        }
    }
    return patches;
}
