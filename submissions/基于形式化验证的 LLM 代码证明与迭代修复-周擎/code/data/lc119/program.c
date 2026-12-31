/* Generate one row of Pascal's triangle. */
#include <stdlib.h>
int *getRow(int rowIndex, int *returnSize) {
    *returnSize = rowIndex + 1;
    int *a = malloc((rowIndex + 1) * sizeof(int));
    a[0] = 1;
    for (int i = 1; i <= rowIndex; i++) {
        a[i] = 1;
        for (int j = i - 1; j > 0; j--)
            a[j] += a[j - 1];
    }
    return a;
}
