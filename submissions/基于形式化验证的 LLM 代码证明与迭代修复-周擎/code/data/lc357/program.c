/* Count numbers with distinct decimal digits. */
int countNumbersWithUniqueDigits(int n) {
    int total = 1, exact = 9;
    for (int length = 1; length <= n; length++) {
        total += exact;
        exact *= 10 - length;
    }
    return total;
}
