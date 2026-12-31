/* Maximize the area between two bars. */
int maxArea(int *height, int heightSize) {
    int left = 0, right = heightSize - 1, ans = 0;
    while (right > left) {
        int h = height[left] < height[right] ? height[left] : height[right];
        int capacity = h * (right - left);
        if (capacity > ans)
            ans = capacity;
        if (height[left] >= height[right])
            --right;
        else
            ++left;
    }
    return ans;
}
