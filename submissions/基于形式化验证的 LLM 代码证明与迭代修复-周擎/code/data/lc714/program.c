/* Maximize stock profit after transaction fees. */
int maxProfit(int *prices, int pricesSize, int fee) {
    int cash = 0, holding = -prices[0];
    for (int i = 1; i < pricesSize; i++) {
        int buy = cash - prices[i], sell = holding + prices[i] - fee;
        if (buy > holding)
            holding = buy;
        if (sell > cash)
            cash = sell;
    }
    return cash;
}
