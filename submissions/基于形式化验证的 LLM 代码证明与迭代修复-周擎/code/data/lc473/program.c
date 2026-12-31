/* Check whether all matchsticks can form a square. */
int makesquare(int *matchsticks, int matchsticksSize) {
    int sum = 0, states = 1;
    for (int i = 0; i < matchsticksSize; i++) {
        sum += matchsticks[i];
        states *= 2;
    }
    if (sum % 4 != 0)
        return 0;
    int side = sum / 4;
    int remainder[32768];
    remainder[0] = 0;
    for (int mask = 1; mask < states; mask++) {
        remainder[mask] = -1;
        int bit = 1;
        for (int j = 0; j < matchsticksSize; j++) {
            if (mask / bit % 2 == 1 && remainder[mask - bit] >= 0) {
                int length = remainder[mask - bit] + matchsticks[j];
                if (length <= side) {
                    remainder[mask] = length % side;
                    break;
                }
            }
            bit *= 2;
        }
    }
    return remainder[states - 1] == 0;
}
