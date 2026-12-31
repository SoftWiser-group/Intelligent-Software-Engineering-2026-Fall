/* Find the minimum cost to climb the stairs. */
int minCostClimbingStairs(int *cost, int costSize) {
    int two = 0, one = 0;
    for (int top = 2; top <= costSize; top++) {
        int jump = two + cost[top - 2];
        int walk = one + cost[top - 1];
        two = one;
        one = jump < walk ? jump : walk;
    }
    return one;
}
