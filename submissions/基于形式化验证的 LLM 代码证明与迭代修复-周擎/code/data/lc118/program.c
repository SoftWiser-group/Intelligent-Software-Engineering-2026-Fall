/* Generate the first rows of Pascal's triangle. */
#include <stdlib.h>
int **generate(int numRows, int *returnSize, int **returnColumnSizes) {
    int **rows = malloc(numRows * sizeof(int *));
    int *sizes = malloc(numRows * sizeof(int));
    *returnSize = numRows;
    for (int n = 0; n < numRows; n++) {
        sizes[n] = n + 1;
        rows[n] = malloc(sizes[n] * sizeof(int));
        for (int k = 0; k <= n; k++) {
            if (k == 0 || k == n)
                rows[n][k] = 1;
            else
                rows[n][k] = rows[n - 1][k - 1] + rows[n - 1][k];
        }
    }
    *returnColumnSizes = sizes;
    return rows;
}
