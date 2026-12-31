/* Find the nearest interval starting at or after each endpoint. */
#include <stdlib.h>
int *findRightInterval(int **intervals, int intervalsSize, int *intervalsColSize,
                       int *returnSize) {
    int *next = malloc(2000001 * sizeof(int));
    int *answer = malloc(intervalsSize * sizeof(int));
    for (int i = 0; i <= 2000000; i++)
        next[i] = -1;
    for (int i = 0; i < intervalsSize; i++)
        next[intervals[i][0] + 1000000] = i;
    for (int i = 1999999; i >= 0; i--)
        if (next[i] < 0)
            next[i] = next[i + 1];
    for (int i = 0; i < intervalsSize; i++)
        answer[i] = next[intervals[i][1] + 1000000];
    free(next);
    *returnSize = intervalsSize;
    return answer;
}
