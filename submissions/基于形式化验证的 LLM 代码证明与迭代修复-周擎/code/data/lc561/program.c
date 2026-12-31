/* Maximize the sum of pairwise minima. */
int arrayPairSum(int *nums, int numsSize) {
    int counts[20001];
    for (int i = 0; i <= 20000; i++)
        counts[i] = 0;
    for (int i = 0; i < numsSize; i++)
        counts[nums[i] + 10000]++;
    int skip = 0, total = 0;
    for (int j = 0; j <= 20000; j++) {
        total += ((counts[j] + 1 - skip) / 2) * (j - 10000);
        skip = (skip + counts[j]) % 2;
    }
    return total;
}
