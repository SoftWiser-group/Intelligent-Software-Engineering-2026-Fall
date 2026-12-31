/* Select the k values closest to a target. */
#include <stdlib.h>
int *findClosestElements(int *arr, int arrSize, int k, int x, int *returnSize) {
    int begin = 0, end = arrSize - k;
    while (begin < end) {
        int mid = (begin + end) / 2;
        if (x - arr[mid] > arr[mid + k] - x)
            begin = mid + 1;
        else
            end = mid;
    }
    int *out = malloc(k * sizeof(int));
    *returnSize = k;
    for (int i = 0; i < k; i++)
        out[i] = arr[begin + i];
    return out;
}
