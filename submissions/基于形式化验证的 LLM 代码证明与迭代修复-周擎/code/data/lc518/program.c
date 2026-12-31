/* Count coin combinations for a given amount. */
int change(int amount, int *coins, int coinsSize) {
    int ways[5001];
    ways[0] = 1;
    for (int i = 1; i <= amount; i++)
        ways[i] = 0;
    for (int j = 0; j < coinsSize; j++) {
        int coin = coins[j];
        for (int t = coin; t <= amount; t++) {
            int extra = ways[t - coin];
            if (ways[t] > 2147483647 - extra)
                ways[t] = 2147483647;
            else
                ways[t] += extra;
        }
    }
    return ways[amount];
}
