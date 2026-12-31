/* Detect a strictly increasing subsequence of length three. */
int increasingTriplet(int *nums, int numsSize) {
    int smallest = 2147483647, second = 2147483647;
    for (int i = 0; i < numsSize; i++) {
        int x = nums[i];
        if (x <= smallest)
            smallest = x;
        else if (x <= second)
            second = x;
        else
            return 1;
    }
    return 0;
}
