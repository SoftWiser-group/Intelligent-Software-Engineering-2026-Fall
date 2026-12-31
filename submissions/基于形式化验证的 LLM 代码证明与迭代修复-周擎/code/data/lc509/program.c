/* Compute the nth Fibonacci number. */
int fib(int n) {
    int current = 0, next = 1;
    for (int i = 0; i < n; i++) {
        int sum = current + next;
        current = next;
        next = sum;
    }
    return current;
}
