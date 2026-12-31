/* Detect duplicate values. */
int containsDuplicate(int *nums, int numsSize) {
    for (int i = 1; i < numsSize; ++i) {
        for (int j = 0; j < i; ++j)
            if (nums[i] == nums[j])
                return 1;
    }
    return 0;
}
