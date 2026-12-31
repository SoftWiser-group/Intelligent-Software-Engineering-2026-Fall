/* Check whether the first player can win or tie. */
int predictTheWinner(int *nums, int numsSize) {
    int gain[20];
    for (int i = numsSize - 1; i >= 0; i--) {
        gain[i] = nums[i];
        for (int j = i + 1; j < numsSize; j++) {
            int a = nums[i] - gain[j];
            int b = nums[j] - gain[j - 1];
            gain[j] = a > b ? a : b;
        }
    }
    return gain[numsSize - 1] >= 0;
}
