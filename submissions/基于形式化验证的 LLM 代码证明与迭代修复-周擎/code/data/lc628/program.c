/* Find the maximum product of three array elements. */
int maximumProduct(int *nums, int numsSize) {
    int a = -1001, b = -1001, c = -1001, x = 1001, y = 1001;
    for (int i = 0; i < numsSize; i++) {
        int v = nums[i];
        if (v > a) {
            c = b;
            b = a;
            a = v;
        } else if (v > b) {
            c = b;
            b = v;
        } else if (v > c)
            c = v;
        if (v < x) {
            y = x;
            x = v;
        } else if (v < y)
            y = v;
    }
    int p = a * b * c, q = a * x * y;
    return p > q ? p : q;
}
