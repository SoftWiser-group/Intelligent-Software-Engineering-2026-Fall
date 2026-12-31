/* Count set bits for each integer from zero to n. */
#include <stdlib.h>
int *countBits(int n, int *returnSize) {
    int *counts = malloc((n + 1) * sizeof(int));
    *returnSize = n + 1;
    counts[0] = 0;
    for (int i = 1; i <= n; i++)
        counts[i] = counts[i / 2] + i % 2;
    return counts;
}
