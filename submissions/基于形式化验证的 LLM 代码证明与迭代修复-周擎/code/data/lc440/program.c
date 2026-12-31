/* Find the kth integer in lexicographic order. */
int findKthNumber(int n, int k) {
    long long prefix = 1;
    int skip = k - 1;
    while (skip > 0) {
        long long a = prefix, b = prefix + 1, size = 0, stop = (long long)n + 1;
        while (a < stop) {
            long long limit = b < stop ? b : stop;
            size += limit - a;
            a *= 10;
            b *= 10;
        }
        if (size <= skip) {
            skip -= size;
            prefix++;
        } else {
            prefix *= 10;
            skip--;
        }
    }
    return (int)prefix;
}
