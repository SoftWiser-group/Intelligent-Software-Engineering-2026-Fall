/* Detect equal values at most k indices apart. */
int containsNearbyDuplicate(int *nums, int numsSize, int k) {
    for (int i = 1; i < numsSize; i++) {
        int first = i > k ? i - k : 0;
        for (int j = first; j < i; j++)
            if (nums[j] == nums[i])
                return 1;
    }
    return 0;
}
