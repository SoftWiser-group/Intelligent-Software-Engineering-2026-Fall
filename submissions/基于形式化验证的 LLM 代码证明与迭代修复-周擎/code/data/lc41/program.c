/* Find the smallest missing positive integer. */
int firstMissingPositive(int *nums, int numsSize) {
    int i = 0;
    while (i < numsSize) {
        int v = nums[i];
        if (v > 0 && v <= numsSize && nums[v - 1] != v) {
            nums[i] = nums[v - 1];
            nums[v - 1] = v;
        } else
            ++i;
    }
    for (int k = 0; k < numsSize; k++)
        if (nums[k] != k + 1)
            return k + 1;
    return numsSize + 1;
}
