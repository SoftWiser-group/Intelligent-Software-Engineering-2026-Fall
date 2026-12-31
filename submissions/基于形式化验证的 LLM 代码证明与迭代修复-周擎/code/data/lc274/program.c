/* Compute the h-index from citation counts. */
int hIndex(int *citations, int citationsSize) {
    int count[1001];
    for (int i = 0; i <= 1000; i++)
        count[i] = 0;
    for (int i = 0; i < citationsSize; i++)
        count[citations[i]]++;
    int total = 0;
    for (int h = 1000; h > 0; h--) {
        total += count[h];
        if (total >= h)
            return h;
    }
    return 0;
}
