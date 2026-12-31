/* Count arithmetic subarrays. */
int numberOfArithmeticSlices(int *nums, int numsSize) {
    int run = 0, answer = 0;
    for (int i = 2; i < numsSize; i++) {
        if (nums[i] + nums[i - 2] == 2 * nums[i - 1])
            run++;
        else
            run = 0;
        answer += run;
    }
    return answer;
}
