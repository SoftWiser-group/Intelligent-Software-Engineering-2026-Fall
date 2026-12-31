/* Search a sorted matrix for a target. */
int searchMatrix(int **matrix, int matrixSize, int *matrixColSize, int target) {
    int cols = matrixColSize[0], l = 0, r = matrixSize * cols;
    while (l < r) {
        int k = (l + r) / 2;
        int v = matrix[k / cols][k % cols];
        if (v == target)
            return 1;
        if (v < target)
            l = k + 1;
        else
            r = k;
    }
    return 0;
}
