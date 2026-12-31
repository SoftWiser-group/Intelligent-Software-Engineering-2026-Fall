/* Find the kth smallest entry in a multiplication table. */
int findKthNumber(int m, int n, int k) {
    int low = 1, high = m * n;
    while (low < high) {
        int v = low + (high - low) / 2;
        int count = 0;
        for (int row = 1; row <= m; row++) {
            int last = v / row;
            if (last > n)
                last = n;
            count += last;
        }
        if (count < k)
            low = v + 1;
        else
            high = v;
    }
    return low;
}
