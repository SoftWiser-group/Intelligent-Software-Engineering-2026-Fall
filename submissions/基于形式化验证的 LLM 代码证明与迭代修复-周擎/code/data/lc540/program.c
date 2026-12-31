/* Find the unpaired element in a sorted array. */
int singleNonDuplicate(int *nums, int numsSize) {
    int lo = 0, hi = numsSize - 1;
    while (lo < hi) {
        int even = 2 * ((lo + hi) / 4);
        if (nums[even] == nums[even + 1])
            lo = even + 2;
        else
            hi = even;
    }
    return nums[lo];
}
