/* Detect a 132 pattern. */
int find132pattern(int *nums, int numsSize) {
    int stack[20000], top = 0, third = -1000000001;
    for (int i = numsSize - 1; i >= 0; i--) {
        if (nums[i] < third)
            return 1;
        while (top > 0 && stack[top - 1] < nums[i]) {
            top--;
            third = stack[top];
        }
        stack[top] = nums[i];
        top++;
    }
    return 0;
}
