/* List missing integers from one to n. */
#include <stdlib.h>
int *findDisappearedNumbers(int *nums, int numsSize, int *returnSize) {
    int *out = malloc(numsSize * sizeof(int));
    int seen[100001];
    for (int i = 1; i <= numsSize; i++)
        seen[i] = 0;
    for (int i = 0; i < numsSize; i++)
        seen[nums[i]] = 1;
    int n = 0;
    for (int i = 1; i <= numsSize; i++)
        if (!seen[i]) {
            out[n] = i;
            n++;
        }
    *returnSize = n;
    return out;
}
