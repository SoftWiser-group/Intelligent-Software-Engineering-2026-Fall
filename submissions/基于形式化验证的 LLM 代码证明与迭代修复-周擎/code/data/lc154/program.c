/* Find the minimum in a rotated array with duplicates. */
int findMin(int *nums, int numsSize) {
    int l = 0, r = numsSize - 1;
    while (l < r) {
        if (nums[l] < nums[r])
            return nums[l];
        int k = (l + r) / 2;
        int diff = nums[k] - nums[r];
        if (!diff)
            r--;
        else if (diff > 0)
            l = k + 1;
        else
            r = k;
    }
    return nums[l];
}
