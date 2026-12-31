/* Reverse the decimal digits of a signed integer. */
int reverse(int x) {
    int rev = 0;
    while (x) {
        int d = x % 10;
        if (rev > 214748364 || rev < -214748364)
            return 0;
        if ((rev == 214748364 && d > 7) || (rev == -214748364 && d < -8))
            return 0;
        rev = 10 * rev + d;
        x = x / 10;
    }
    return rev;
}
