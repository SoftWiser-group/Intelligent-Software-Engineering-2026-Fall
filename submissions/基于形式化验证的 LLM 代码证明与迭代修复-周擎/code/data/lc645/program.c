/* Find the duplicate and missing values. */
#include <stdlib.h>
int *findErrorNums(int *nums, int numsSize, int *returnSize) {
    int count[10001];
    for (int i = 1; i <= numsSize; i++)
        count[i] = 0;
    for (int i = 0; i < numsSize; i++)
        count[nums[i]]++;
    int *out = malloc(2 * sizeof(int));
    for (int i = 1; i <= numsSize; i++) {
        if (count[i] == 2)
            out[0] = i;
        if (count[i] == 0)
            out[1] = i;
    }
    *returnSize = 2;
    return out;
}
