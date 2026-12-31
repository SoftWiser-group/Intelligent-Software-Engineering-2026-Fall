/* Maximize the sum of nonadjacent values in a circular array. */
int rob(int *nums, int numsSize) {
    if (numsSize == 1)
        return nums[0];
    int best = 0;
    for (int start = 0; start < 2; start++) {
        int older = 0, latest = 0;
        for (int i = start; i < numsSize - 1 + start; i++) {
            int pick = older + nums[i];
            older = latest;
            if (pick > latest)
                latest = pick;
        }
        if (latest > best)
            best = latest;
    }
    return best;
}
