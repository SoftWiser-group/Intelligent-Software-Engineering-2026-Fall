/* Count subarrays with sums in a given range. */
int countRangeSum(int *nums, int numsSize, int lower, int upper) {
    long long sums[100001], buffer[100001];
    sums[0] = 0;
    for (int i = 0; i < numsSize; i++)
        sums[i + 1] = sums[i] + nums[i];
    int count = 0, n = numsSize + 1;
    for (int step = 1; step < n; step *= 2) {
        for (int start = 0; start + step < n; start += 2 * step) {
            int middle = start + step, stop = middle + step;
            if (stop > n)
                stop = n;
            int a = middle, b = middle;
            for (int i = start; i < middle; i++) {
                while (a < stop && sums[a] - sums[i] < lower)
                    a++;
                while (b < stop && sums[b] - sums[i] <= upper)
                    b++;
                count += b - a;
            }
            int l = start, r = middle;
            for (int i = start; i < stop; i++) {
                if (r == stop || (l < middle && sums[l] <= sums[r])) {
                    buffer[i] = sums[l];
                    l++;
                } else {
                    buffer[i] = sums[r];
                    r++;
                }
            }
            for (int i = start; i < stop; i++)
                sums[i] = buffer[i];
        }
    }
    return count;
}
