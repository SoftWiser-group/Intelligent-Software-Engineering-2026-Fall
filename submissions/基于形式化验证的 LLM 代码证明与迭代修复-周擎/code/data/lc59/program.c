/* Fill a square matrix in clockwise spiral order. */
#include <stdlib.h>
int **generateMatrix(int n, int *returnSize, int **returnColumnSizes) {
    int **out = malloc(n * sizeof(int *));
    int *widths = malloc(n * sizeof(int));
    *returnSize = n;
    for (int r = 0; r < n; ++r) {
        widths[r] = n;
        out[r] = malloc(n * sizeof(int));
    }
    int k = 1;
    for (int a = 0; 2 * a < n; a++) {
        int b = n - a - 1;
        if (a == b)
            out[a][a] = k;
        for (int i = a; i < b; i++)
            out[a][i] = k++;
        for (int i = a; i < b; i++)
            out[i][b] = k++;
        for (int i = b; i > a; i--)
            out[b][i] = k++;
        for (int i = b; i > a; i--)
            out[i][a] = k++;
    }
    *returnColumnSizes = widths;
    return out;
}
