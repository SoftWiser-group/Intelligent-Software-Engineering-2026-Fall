/* Find the minimum in a rotated array of distinct values. */
int findMin(int *nums, int numsSize) {
    int low = 0, high = numsSize - 1;
    while (low < high) {
        int index = (low + high) / 2;
        if (nums[index] > nums[numsSize - 1])
            low = index + 1;
        else
            high = index;
    }
    return nums[low];
}
