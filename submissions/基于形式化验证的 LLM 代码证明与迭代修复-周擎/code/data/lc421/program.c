/* Find the maximum XOR of two array values. */
#include <stdlib.h>
int findMaximumXor(int *nums, int numsSize) {
    int *edges = malloc((62 * numsSize + 2) * sizeof(int));
    int nodes = 1, best = 0;
    edges[0] = 0;
    edges[1] = 0;
    for (int i = 0; i < numsSize; i++) {
        int p = 0, q = 0, score = 0;
        for (int mask = 1073741824; mask > 0; mask /= 2) {
            int bit = nums[i] / mask % 2;
            int slot = 2 * p + bit;
            if (edges[slot] == 0) {
                edges[slot] = nodes;
                edges[2 * nodes] = 0;
                edges[2 * nodes + 1] = 0;
                nodes++;
            }
            p = edges[slot];
            int opposite = edges[2 * q + 1 - bit];
            if (opposite != 0) {
                q = opposite;
                score += mask;
            } else
                q = edges[2 * q + bit];
        }
        if (score > best)
            best = score;
    }
    free(edges);
    return best;
}
