/* Compute the decimal digital root. */
int addDigits(int num) {
    int sum = 0;
    while (num > 0) {
        sum += num % 10;
        num /= 10;
        if (sum > 9)
            sum -= 9;
    }
    return sum;
}
