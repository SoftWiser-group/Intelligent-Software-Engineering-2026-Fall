/* Check whether an integer is a power of four. */
int isPowerOfFour(int n) {
    while (n > 1) {
        if (n % 4 != 0)
            return 0;
        n /= 4;
    }
    return n == 1;
}
