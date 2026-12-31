/* Check whether one change can make the array nondecreasing. */
int checkPossibility(int *nums, int numsSize) {
    int changes = 0;
    for (int i = 1; i < numsSize; i++) {
        if (nums[i] < nums[i - 1]) {
            changes++;
            if (changes > 1)
                return 0;
            if (i >= 2 && nums[i] < nums[i - 2])
                nums[i] = nums[i - 1];
            else
                nums[i - 1] = nums[i];
        }
    }
    return 1;
}
