/* Reshape a matrix in row-major order. */
#include <stdlib.h>
int **matrixReshape(int **mat, int matSize, int *matColSize, int r, int c,
                    int *returnSize, int **returnColumnSizes) {
    int width = matColSize[0];
    if (r * c != matSize * width) {
        r = matSize;
        c = width;
    }
    int **out = malloc(r * sizeof(int *));
    int *sizes = malloc(r * sizeof(int));
    for (int i = 0; i < r; i++) {
        sizes[i] = c;
        out[i] = malloc(c * sizeof(int));
        for (int j = 0; j < c; j++) {
            int k = i * c + j;
            out[i][j] = mat[k / width][k % width];
        }
    }
    *returnSize = r;
    *returnColumnSizes = sizes;
    return out;
}
