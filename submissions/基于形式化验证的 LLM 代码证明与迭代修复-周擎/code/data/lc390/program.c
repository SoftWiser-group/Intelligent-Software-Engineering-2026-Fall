/* Find the survivor of alternating elimination rounds. */
int lastRemaining(int n) {
    int head = 1, stride = 1, forward = 1;
    while (n > 1) {
        if (forward || n % 2 == 1)
            head += stride;
        n /= 2;
        stride *= 2;
        forward = 1 - forward;
    }
    return head;
}
