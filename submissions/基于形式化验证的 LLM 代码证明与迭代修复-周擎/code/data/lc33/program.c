/* Locate a target in a rotated sorted array. */
int search(int *nums, int numsSize, int target) {
    int lo = 0, hi = numsSize - 1;
    while (lo <= hi) {
        int mid = lo + (hi - lo) / 2;
        if (nums[mid] == target)
            return mid;
        int moveRight;
        if (nums[lo] <= nums[mid])
            moveRight = target < nums[lo] || target > nums[mid];
        else
            moveRight = target > nums[mid] && target <= nums[hi];
        if (moveRight)
            lo = mid + 1;
        else
            hi = mid - 1;
    }
    return -1;
}
