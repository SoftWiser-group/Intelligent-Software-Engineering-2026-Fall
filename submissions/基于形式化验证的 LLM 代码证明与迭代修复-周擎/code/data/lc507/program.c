/* Check whether an integer is perfect. */
int checkPerfectNumber(int num) {
    if (num < 2)
        return 0;
    int sum = 1;
    for (int d = 2; d * d <= num; d++) {
        if (num % d == 0) {
            sum += d;
            if (num / d != d)
                sum += num / d;
        }
    }
    return sum == num;
}
