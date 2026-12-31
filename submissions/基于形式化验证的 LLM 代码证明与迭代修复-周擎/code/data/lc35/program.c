/* Find the sorted insertion index. */
int searchInsert(int *nums, int numsSize, int target) {
    int left = 0, right = numsSize - 1, ans = numsSize;
    while (left <= right) {
        int pivot = (left + right) / 2;
        if (nums[pivot] < target)
            left = pivot + 1;
        else {
            ans = pivot;
            right = pivot - 1;
        }
    }
    return ans;
}
