/* Compute the h-index from sorted citation counts. */
int hIndex(int *citations, int citationsSize) {
    int begin = 0, end = citationsSize;
    while (begin < end) {
        int pivot = (begin + end) / 2;
        if (citations[pivot] >= citationsSize - pivot)
            end = pivot;
        else
            begin = pivot + 1;
    }
    return citationsSize - begin;
}
