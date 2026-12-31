/* Check whether the last codeword has one bit. */
int isOneBitCharacter(int *bits, int bitsSize) {
    int i = 0;
    while (i < bitsSize - 1)
        i += 1 + bits[i];
    return i == bitsSize - 1;
}
