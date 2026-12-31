/* Calculate the volume of trapped rainwater. */
int trap(int *height, int heightSize) {
    int l = 0, r = heightSize - 1, water = 0, level = 0;
    while (l < r) {
        int bar;
        if (height[l] < height[r]) {
            bar = height[l];
            l++;
        } else {
            bar = height[r];
            r--;
        }
        if (level < bar)
            level = bar;
        water += level - bar;
    }
    return water;
}
