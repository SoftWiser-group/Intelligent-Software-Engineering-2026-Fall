/* Find the minimum path sum through a triangle. */
int minimumTotal(int **triangle, int triangleSize, int *triangleColSize) {
    int best[200];
    int last = triangleSize - 1;
    for (int j = 0; j <= last; j++)
        best[j] = triangle[last][j];
    for (int i = last - 1; i >= 0; i--) {
        for (int j = 0; j <= i; j++) {
            int next = best[j] < best[j + 1] ? best[j] : best[j + 1];
            best[j] = triangle[i][j] + next;
        }
    }
    return best[0];
}
