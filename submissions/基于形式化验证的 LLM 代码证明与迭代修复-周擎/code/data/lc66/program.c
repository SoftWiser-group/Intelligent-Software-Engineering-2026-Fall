/* Increment a decimal digit array. */
#include <stdlib.h>
int *plusOne(int *digits, int digitsSize, int *returnSize) {
    int extra = 1;
    for (int i = 0; i < digitsSize; i++)
        if (digits[i] != 9)
            extra = 0;
    *returnSize = digitsSize + extra;
    int *out = malloc(*returnSize * sizeof(int));
    int carry = 1;
    for (int i = digitsSize - 1; i >= 0; i--) {
        int d = digits[i] + carry;
        out[i + extra] = d % 10;
        carry = d / 10;
    }
    if (extra)
        out[0] = carry;
    return out;
}
