/* List self-dividing numbers in a range. */
#include <stdlib.h>
int *selfDividingNumbers(int left, int right, int *returnSize) {
    int *values = malloc((right - left + 1) * sizeof(int));
    int count = 0;
    for (int n = left; n <= right; n++) {
        int rest = n;
        while (rest > 0) {
            int digit = rest % 10;
            if (digit == 0 || n % digit != 0)
                break;
            rest /= 10;
        }
        if (rest == 0) {
            values[count] = n;
            count++;
        }
    }
    *returnSize = count;
    return values;
}
