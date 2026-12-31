/* Maximize stock profit with unlimited trades. */
int maxProfit(int *prices, int pricesSize) {
    int profit = 0;
    for (int i = 1; i < pricesSize; i++) {
        int gain = prices[i] - prices[i - 1];
        if (gain > 0)
            profit += gain;
    }
    return profit;
}
