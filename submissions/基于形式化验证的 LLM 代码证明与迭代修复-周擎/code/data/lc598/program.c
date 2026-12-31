/* Count maximal cells after rectangular increments. */
int maxCount(int m, int n, int **ops, int opsSize, int *opsColSize) {
    int rows = m, cols = n;
    for (int i = 0; i < opsSize; i++) {
        if (rows > ops[i][0])
            rows = ops[i][0];
        if (cols > ops[i][1])
            cols = ops[i][1];
    }
    return rows * cols;
}
