/* Check whether jumps can reach the last index. */
int canJump(int *nums, int numsSize) {
    int mx = 0;
    for (int i = 0; i < numsSize; ++i) {
        if (mx < i)
            return 0;
        int reach = i + nums[i];
        if (mx < reach)
            mx = reach;
    }
    return 1;
}
