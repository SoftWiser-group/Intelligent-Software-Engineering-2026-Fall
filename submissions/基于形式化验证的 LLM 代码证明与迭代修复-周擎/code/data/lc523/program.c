/* Detect a subarray of length at least two with sum divisible by k. */
int checkSubarraySum(int *nums, int numsSize, int k) {
    int first[262147], key[262147];
    for (int i = 0; i < 262147; i++)
        first[i] = -1;
    int sum = 0;
    for (int end = 0; end <= numsSize; end++) {
        if (end > 0)
            sum += nums[end - 1];
        int residue = sum % k;
        int slot = residue % 262147;
        while (first[slot] >= 0 && key[slot] != residue)
            slot = (slot + 1) % 262147;
        if (first[slot] < 0) {
            first[slot] = end;
            key[slot] = residue;
        } else if (end - first[slot] >= 2)
            return 1;
    }
    return 0;
}
