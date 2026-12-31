/* Check whether n flowers fit without adjacent plantings. */
int canPlaceFlowers(int *flowerbed, int flowerbedSize, int n) {
    int occupied = 0, available = 0;
    for (int i = 0; i < flowerbedSize; i++) {
        int next = i + 1 < flowerbedSize ? flowerbed[i + 1] : 0;
        if (occupied == 0 && flowerbed[i] == 0 && next == 0) {
            available++;
            occupied = 1;
        } else
            occupied = flowerbed[i];
    }
    return available >= n;
}
