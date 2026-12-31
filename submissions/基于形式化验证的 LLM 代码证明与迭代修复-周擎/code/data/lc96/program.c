/* Count distinct binary search tree shapes. */
int numTrees(int n) {
    int ways[20];
    ways[0] = 1;
    for (int size = 1; size <= n; size++) {
        int count = 0;
        for (int left = 0; left < size; left++)
            count += ways[left] * ways[size - left - 1];
        ways[size] = count;
    }
    return ways[n];
}
