/* Compute the perimeter of an island. */
int islandPerimeter(int **grid, int gridSize, int *gridColSize) {
    int edges = 0;
    for (int r = 0; r < gridSize; r++) {
        for (int c = 0; c < gridColSize[0]; c++) {
            if (grid[r][c]) {
                edges += 4;
                if (r > 0 && grid[r - 1][c])
                    edges -= 2;
                if (c > 0 && grid[r][c - 1])
                    edges -= 2;
            }
        }
    }
    return edges;
}
