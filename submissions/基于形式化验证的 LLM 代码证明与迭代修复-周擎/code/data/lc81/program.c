/* Search a rotated array with duplicates. */
int search(int *nums, int numsSize, int target) {
    int start = 0, end = numsSize - 1;
    while (start <= end) {
        int m = (start + end) / 2;
        int value = nums[m];
        if (value == target)
            return 1;
        if (value == nums[end]) {
            --end;
        } else if (value < nums[end]) {
            if (target > value && target <= nums[end])
                start = m + 1;
            else
                end = m - 1;
        } else {
            if (target < value && target >= nums[start])
                end = m - 1;
            else
                start = m + 1;
        }
    }
    return 0;
}
