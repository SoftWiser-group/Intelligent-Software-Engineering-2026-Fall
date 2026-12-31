/* Answer inclusive range sum queries. */
#include <stdlib.h>
int *numArraySumRange(int *nums, int numsSize, int **queries, int queriesSize,
                      int *queriesColSize, int *returnSize) {
    int prefix[10001];
    prefix[0] = 0;
    for (int i = 0; i < numsSize; i++)
        prefix[i + 1] = prefix[i] + nums[i];
    int *out = malloc(queriesSize * sizeof(int));
    for (int i = 0; i < queriesSize; i++) {
        int left = queries[i][0], right = queries[i][1];
        out[i] = prefix[right + 1] - prefix[left];
    }
    *returnSize = queriesSize;
    return out;
}
