/* Maximize stock profit with at most two trades. */
int maxProfit(int *prices, int pricesSize) {
    int buy1 = -prices[0], buy2 = buy1, sell1 = 0, sell2 = 0;
    for (int i = 1; i < pricesSize; i++) {
        int p = prices[i];
        if (sell2 < buy2 + p)
            sell2 = buy2 + p;
        if (buy2 < sell1 - p)
            buy2 = sell1 - p;
        if (sell1 < buy1 + p)
            sell1 = buy1 + p;
        if (buy1 < -p)
            buy1 = -p;
    }
    return sell2;
}
