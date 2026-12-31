/* Maximize the distance between values from different arrays. */
int maxDistance(int **arrays, int arraysSize, int *arraysColSize) {
    int low = arrays[0][0], high = arrays[0][arraysColSize[0] - 1], best = 0;
    for (int i = 1; i < arraysSize; i++) {
        int a = arrays[i][0], b = arrays[i][arraysColSize[i] - 1];
        if (b - low > best)
            best = b - low;
        if (high - a > best)
            best = high - a;
        if (low > a)
            low = a;
        if (high < b)
            high = b;
    }
    return best;
}
