/* Compute the integer square root. */
int mySqrt(int x) {
    int left = 0, right = 46341;
    while (right - left > 1) {
        int m = left + (right - left) / 2;
        if (m * m > x)
            right = m;
        else
            left = m;
    }
    return left;
}
