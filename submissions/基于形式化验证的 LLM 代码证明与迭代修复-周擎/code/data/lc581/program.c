/* Find the shortest subarray that needs sorting. */
int findUnsortedSubarray(int *nums, int numsSize) {
    int high = nums[0], right = -1;
    for (int i = 1; i < numsSize; i++) {
        if (nums[i] < high)
            right = i;
        else
            high = nums[i];
    }
    if (right < 0)
        return 0;
    int low = nums[numsSize - 1], left = right;
    for (int i = numsSize - 2; i >= 0; i--) {
        if (nums[i] > low)
            left = i;
        else
            low = nums[i];
    }
    return right - left + 1;
}
