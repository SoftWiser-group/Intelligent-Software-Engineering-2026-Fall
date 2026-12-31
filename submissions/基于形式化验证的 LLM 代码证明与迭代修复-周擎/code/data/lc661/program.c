/* Average each pixel over its clipped 3 by 3 neighborhood. */
#include <stdlib.h>
int **imageSmoother(int **img, int imgSize, int *imgColSize, int *returnSize,
                    int **returnColumnSizes) {
    int cols = imgColSize[0];
    int **out = malloc(imgSize * sizeof(int *));
    int *sizes = malloc(imgSize * sizeof(int));
    for (int r = 0; r < imgSize; r++) {
        sizes[r] = cols;
        out[r] = malloc(cols * sizeof(int));
        for (int c = 0; c < cols; c++) {
            int sum = 0, count = 0;
            for (int i = r - 1; i <= r + 1; i++) {
                for (int j = c - 1; j <= c + 1; j++) {
                    if (i >= 0 && i < imgSize && j >= 0 && j < cols) {
                        sum += img[i][j];
                        count++;
                    }
                }
            }
            out[r][c] = sum / count;
        }
    }
    *returnSize = imgSize;
    *returnColumnSizes = sizes;
    return out;
}
