/* List integers in lexicographic order. */
#include <stdlib.h>
int *lexicalOrder(int n, int *returnSize) {
    int *out = malloc(n * sizeof(int));
    *returnSize = n;
    int x = 1;
    for (int i = 0; i < n; i++) {
        out[i] = x;
        if (x * 10 <= n)
            x *= 10;
        else {
            while (x % 10 == 9 || x >= n)
                x /= 10;
            x++;
        }
    }
    return out;
}
