/* Find the longest run of ones. */
int findMaxConsecutiveOnes(int *nums, int numsSize) {
    int start = 0, longest = 0;
    for (int i = 0; i < numsSize; i++) {
        if (nums[i] == 0)
            start = i + 1;
        int current = i - start + 1;
        if (current > longest)
            longest = current;
    }
    return longest;
}
