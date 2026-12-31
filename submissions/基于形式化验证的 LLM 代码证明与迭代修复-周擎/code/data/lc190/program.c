/* Reverse the order of 32 bits. */
int reverseBits(int n) {
    int value = 0;
    for (int i = 0; i < 32; i++) {
        value = 2 * value + n % 2;
        n /= 2;
    }
    return value;
}
