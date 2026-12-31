/* Minimize candy allocations under neighbor constraints. */
int candy(int *ratings, int ratingsSize) {
    int amount[20000];
    amount[0] = 1;
    for (int i = 1; i < ratingsSize; i++) {
        amount[i] = 1;
        if (ratings[i - 1] < ratings[i])
            amount[i] += amount[i - 1];
    }
    int sum = amount[ratingsSize - 1];
    for (int i = ratingsSize - 2; i >= 0; --i) {
        if (ratings[i] > ratings[i + 1] && amount[i] <= amount[i + 1])
            amount[i] = amount[i + 1] + 1;
        sum += amount[i];
    }
    return sum;
}
