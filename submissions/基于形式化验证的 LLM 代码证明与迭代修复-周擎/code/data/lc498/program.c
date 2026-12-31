/* Traverse a matrix in alternating diagonal order. */
#include <stdlib.h>
int *findDiagonalOrder(int **mat, int matSize, int *matColSize, int *returnSize) {
    int cols = matColSize[0], pos = 0;
    *returnSize = matSize * cols;
    int *out = malloc(matSize * cols * sizeof(int));
    for (int d = 0; d < matSize + cols - 1; d++) {
        int first = d < cols ? 0 : d - cols + 1;
        int last = d < matSize ? d : matSize - 1;
        for (int k = first; k <= last; k++) {
            int r = d % 2 == 0 ? last - k + first : k;
            out[pos] = mat[r][d - r];
            pos++;
        }
    }
    return out;
}
