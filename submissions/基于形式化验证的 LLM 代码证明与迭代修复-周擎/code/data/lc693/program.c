/* Check whether adjacent bits alternate. */
int hasAlternatingBits(int n) {
    int last = n % 2;
    n /= 2;
    while (n > 0) {
        if (n % 2 == last)
            return 0;
        last = n % 2;
        n /= 2;
    }
    return 1;
}
