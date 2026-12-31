/* Find the first and last occurrences of a target. */
#include <stdlib.h>
int *searchRange(int *nums, int numsSize, int target, int *returnSize) {
    int *pair = malloc(2 * sizeof(int));
    *returnSize = 2;
    for (int edge = 0; edge < 2; ++edge) {
        int begin = 0, end = numsSize;
        while (begin < end) {
            int k = (begin + end) / 2;
            if (nums[k] < target || (edge == 1 && nums[k] == target))
                begin = k + 1;
            else
                end = k;
        }
        pair[edge] = begin - edge;
    }
    if (pair[0] > pair[1]) {
        pair[0] = -1;
        pair[1] = -1;
    }
    return pair;
}
