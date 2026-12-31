/* Find the longest strictly increasing run. */
int findLengthOfLcis(int *nums, int numsSize) {
    int best = 1, run = 1;
    for (int i = 1; i < numsSize; i++) {
        if (nums[i] > nums[i - 1])
            run++;
        else
            run = 1;
        if (run > best)
            best = run;
    }
    return best;
}
