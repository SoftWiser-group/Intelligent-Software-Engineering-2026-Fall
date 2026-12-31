/* Find a feasible starting station for a circular route. */
int canCompleteCircuit(int *gas, int gasSize, int *cost, int costSize) {
    int start = 0, total = 0, tank = 0;
    for (int i = 0; i < gasSize; i++) {
        int delta = gas[i] - cost[i];
        total += delta;
        tank += delta;
        if (tank < 0) {
            start = i + 1;
            tank = 0;
        }
    }
    if (total < 0)
        return -1;
    return start;
}
