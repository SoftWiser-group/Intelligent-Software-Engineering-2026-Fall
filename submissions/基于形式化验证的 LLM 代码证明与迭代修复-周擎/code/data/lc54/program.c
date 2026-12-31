/* Read a matrix in clockwise spiral order. */
#include <stdlib.h>
int *spiralOrder(int **matrix, int matrixSize, int *matrixColSize, int *returnSize) {
    int h = matrixSize, w = matrixColSize[0];
    *returnSize = h * w;
    int *out = malloc(h * w * sizeof(int));
    int k = 0;
    for (int d = 0; d * 2 < h && d * 2 < w; ++d) {
        int bottom = h - d - 1, last = w - d - 1;
        for (int j = d; j <= last; ++j)
            out[k++] = matrix[d][j];
        for (int i = d + 1; i <= bottom; ++i)
            out[k++] = matrix[i][last];
        if (bottom > d)
            for (int j = last - 1; j >= d; --j)
                out[k++] = matrix[bottom][j];
        if (last > d)
            for (int i = bottom - 1; i > d; --i)
                out[k++] = matrix[i][d];
    }
    return out;
}
