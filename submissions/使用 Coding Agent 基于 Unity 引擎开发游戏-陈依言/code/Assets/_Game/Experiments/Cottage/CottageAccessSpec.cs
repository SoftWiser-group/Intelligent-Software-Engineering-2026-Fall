using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    internal sealed class CottageAccessSpec
    {
        private const double MaxStep = 0.14;
        private const int MaxNodes = 1_000_000;
        private static readonly int[] OffsetX = { 1, -1, 0, 0 };
        private static readonly int[] OffsetY = { 0, 0, 1, -1 };

        private Rect[] obstacles = Array.Empty<Rect>();
        private byte[] visited = Array.Empty<byte>();
        private int[] queue = Array.Empty<int>();

        internal bool Allows(Rect floor, Vector2 start, Vector2 bed, IReadOnlyList<Rect> occupied, Rect proposed, float playerRadius)
        {
            if (!ValidRect(floor) || !ValidRect(proposed) || occupied == null ||
                !Finite(playerRadius) || playerRadius < 0 ||
                !Finite(start.x) || !Finite(start.y) || !Finite(bed.x) || !Finite(bed.y))
            {
                return false;
            }

            double left = (double)floor.xMin + playerRadius;
            double right = (double)floor.xMax - playerRadius;
            double bottom = (double)floor.yMin + playerRadius;
            double top = (double)floor.yMax - playerRadius;
            if (left > right || bottom > top ||
                !InBounds(start) || !InBounds(bed))
            {
                return false;
            }

            int obstacleCount = occupied.Count + 1;
            if (obstacleCount <= 0)
                return false;

            if (obstacles.Length < obstacleCount)
                Array.Resize(ref obstacles, Math.Max(obstacleCount, obstacles.Length * 2));

            for (int i = 0; i < obstacleCount - 1; i++)
            {
                Rect obstacle = occupied[i];
                if (!ValidRect(obstacle))
                    return false;

                obstacles[i] = obstacle;
            }
            obstacles[obstacleCount - 1] = proposed;

            if (Clear(start.x, start.y, bed.x, bed.y, playerRadius, obstacleCount))
                return true;

            if (!Clear(start.x, start.y, start.x, start.y, playerRadius, obstacleCount) ||
                !Clear(bed.x, bed.y, bed.x, bed.y, playerRadius, obstacleCount))
            {
                return false;
            }

            double columns = Math.Ceiling((right - left) / MaxStep) + 1;
            double rows = Math.Ceiling((top - bottom) / MaxStep) + 1;
            if (columns * rows > MaxNodes)
                return false;

            int width = (int)columns;
            int height = (int)rows;
            double stepX = width == 1 ? 0 : (right - left) / (width - 1);
            double stepY = height == 1 ? 0 : (top - bottom) / (height - 1);
            int nodeCount = width * height;
            if (visited.Length < nodeCount)
            {
                int capacity = Math.Max(nodeCount, Math.Min(MaxNodes, visited.Length * 2));
                Array.Resize(ref visited, capacity);
                Array.Resize(ref queue, capacity);
            }
            Array.Clear(visited, 0, nodeCount);

            // Connect each endpoint to the corners of its grid cell using real swept segments.
            int startX = CellIndex(start.x, left, stepX, width);
            int startY = CellIndex(start.y, bottom, stepY, height);
            int bedX = CellIndex(bed.x, left, stepX, width);
            int bedY = CellIndex(bed.y, bottom, stepY, height);
            int tail = 0;
            for (int y = startY; y <= Math.Min(startY + 1, height - 1); y++)
            {
                for (int x = startX; x <= Math.Min(startX + 1, width - 1); x++)
                {
                    if (Clear(start.x, start.y, NodeX(x), NodeY(y), playerRadius, obstacleCount))
                        Enqueue(x, y);
                }
            }

            for (int head = 0; head < tail; head++)
            {
                int current = queue[head];
                int x = current % width;
                int y = current / width;
                double currentX = NodeX(x);
                double currentY = NodeY(y);
                if (x >= bedX && x <= bedX + 1 && y >= bedY && y <= bedY + 1 &&
                    Clear(currentX, currentY, bed.x, bed.y, playerRadius, obstacleCount))
                {
                    return true;
                }

                for (int direction = 0; direction < OffsetX.Length; direction++)
                {
                    int nextX = x + OffsetX[direction];
                    int nextY = y + OffsetY[direction];
                    if (nextX < 0 || nextX >= width || nextY < 0 || nextY >= height)
                        continue;

                    if (visited[nextY * width + nextX] == 0 &&
                        Clear(currentX, currentY, NodeX(nextX), NodeY(nextY), playerRadius, obstacleCount))
                    {
                        Enqueue(nextX, nextY);
                    }
                }
            }

            return false;

            bool InBounds(Vector2 point) =>
                point.x >= left && point.x <= right && point.y >= bottom && point.y <= top;

            double NodeX(int x) => x == width - 1 ? right : left + x * stepX;
            double NodeY(int y) => y == height - 1 ? top : bottom + y * stepY;

            void Enqueue(int x, int y)
            {
                int index = y * width + x;
                visited[index] = 1;
                queue[tail++] = index;
            }
        }

        private bool Clear(double ax, double ay, double bx, double by, double radius, int obstacleCount)
        {
            double minX = Math.Min(ax, bx);
            double maxX = Math.Max(ax, bx);
            double minY = Math.Min(ay, by);
            double maxY = Math.Max(ay, by);
            double dx = bx - ax;
            double dy = by - ay;
            double lengthSquared = dx * dx + dy * dy;
            double radiusSquared = radius * radius;

            for (int i = 0; i < obstacleCount; i++)
            {
                Rect obstacle = obstacles[i];
                double left = obstacle.xMin;
                double right = obstacle.xMax;
                double bottom = obstacle.yMin;
                double top = obstacle.yMax;
                if (maxX < left - radius || minX > right + radius ||
                    maxY < bottom - radius || minY > top + radius)
                {
                    continue;
                }

                // A rectangle swept by a disc is the union of two strips and four corner discs.
                if (HitsBox(left - radius, right + radius, bottom, top) ||
                    HitsBox(left, right, bottom - radius, top + radius) ||
                    HitsCorner(left, bottom) || HitsCorner(left, top) ||
                    HitsCorner(right, bottom) || HitsCorner(right, top))
                {
                    return false;
                }
            }

            return true;

            bool HitsBox(double left, double right, double bottom, double top)
            {
                double enter = 0;
                double exit = 1;
                return ClipAxis(ax, dx, left, right, ref enter, ref exit) &&
                       ClipAxis(ay, dy, bottom, top, ref enter, ref exit);
            }

            bool HitsCorner(double x, double y)
            {
                double t = lengthSquared == 0
                    ? 0
                    : Math.Max(0, Math.Min(1, ((x - ax) * dx + (y - ay) * dy) / lengthSquared));
                double offsetX = ax + t * dx - x;
                double offsetY = ay + t * dy - y;
                return offsetX * offsetX + offsetY * offsetY <= radiusSquared;
            }
        }

        private static bool ClipAxis(double origin, double direction, double low, double high, ref double enter, ref double exit)
        {
            if (direction == 0)
                return origin >= low && origin <= high;

            double first = (low - origin) / direction;
            double second = (high - origin) / direction;
            enter = Math.Max(enter, Math.Min(first, second));
            exit = Math.Min(exit, Math.Max(first, second));
            return enter <= exit;
        }

        private static int CellIndex(double point, double origin, double step, int count) =>
            count == 1 ? 0 : Math.Min(count - 2, (int)Math.Floor((point - origin) / step));

        private static bool ValidRect(Rect rect) =>
            Finite(rect.x) && Finite(rect.y) && Finite(rect.width) && Finite(rect.height) &&
            rect.width >= 0 && rect.height >= 0 && Finite(rect.xMax) && Finite(rect.yMax);

        private static bool Finite(float value) => !float.IsNaN(value) && !float.IsInfinity(value);
    }
}
