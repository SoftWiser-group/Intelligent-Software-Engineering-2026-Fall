/* Check whether an integer is a sum of two squares. */
int judgeSquareSum(int c) {
    int a = 0, b = 46340;
    while (a <= b) {
        int remain = c - a * a;
        if (b * b == remain)
            return 1;
        if (b * b > remain)
            b--;
        else
            a++;
    }
    return 0;
}
