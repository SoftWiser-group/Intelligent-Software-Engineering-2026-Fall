/* Count triples that form valid triangles. */
int triangleNumber(int *nums, int numsSize) {
    for (int i = 1; i < numsSize; i++) {
        int value = nums[i], j = i;
        while (j > 0 && nums[j - 1] > value) {
            nums[j] = nums[j - 1];
            j--;
        }
        nums[j] = value;
    }
    int count = 0;
    for (int k = 2; k < numsSize; k++) {
        int l = 0, r = k - 1;
        while (l < r) {
            if (nums[l] + nums[r] > nums[k]) {
                count += r - l;
                r--;
            } else
                l++;
        }
    }
    return count;
}
