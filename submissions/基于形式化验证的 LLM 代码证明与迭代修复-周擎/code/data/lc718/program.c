/* Find the longest common subarray length. */
int findLength(int *nums1, int nums1Size, int *nums2, int nums2Size) {
    int suffix[1001], best = 0;
    for (int j = 0; j <= nums2Size; j++)
        suffix[j] = 0;
    for (int i = 0; i < nums1Size; i++) {
        for (int j = nums2Size; j > 0; j--) {
            if (nums1[i] == nums2[j - 1])
                suffix[j] = suffix[j - 1] + 1;
            else
                suffix[j] = 0;
            if (suffix[j] > best)
                best = suffix[j];
        }
    }
    return best;
}
