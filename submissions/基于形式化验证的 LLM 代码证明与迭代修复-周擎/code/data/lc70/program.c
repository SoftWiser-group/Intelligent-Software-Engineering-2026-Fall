/* Count ways to climb stairs in steps of one or two. */
int climbStairs(int n) {
    int a = 1, b = 1;
    for (int i = 2; i <= n; ++i) {
        int next = b + a;
        a = b;
        b = next;
    }
    return b;
}
