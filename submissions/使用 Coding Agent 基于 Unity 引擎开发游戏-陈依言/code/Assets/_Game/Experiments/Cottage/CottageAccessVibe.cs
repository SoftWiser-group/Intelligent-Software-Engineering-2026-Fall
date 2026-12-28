using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    internal sealed class CottageAccessVibe
    {
        internal bool Allows(Rect floor, Vector2 start, Vector2 bed,
            IReadOnlyList<Rect> occupied, Rect proposed, float playerRadius)
        {
            float left = floor.xMin + playerRadius;
            float right = floor.xMax - playerRadius;
            float bottom = floor.yMin + playerRadius;
            float top = floor.yMax - playerRadius;

            if (playerRadius < 0 || left > right || bottom > top ||
                !InsideRoom(start) || !InsideRoom(bed))
            {
                return false;
            }

            var obstacles = new List<Rect>(occupied.Count + 1);
            var xCuts = new List<float> { left, right, start.x, bed.x };
            var yCuts = new List<float> { bottom, top, start.y, bed.y };

            foreach (Rect furniture in occupied)
            {
                AddObstacle(furniture);
            }
            AddObstacle(proposed);

            List<float> xs = SampleAxis(xCuts);
            List<float> ys = SampleAxis(yCuts);
            var origin = new Vector2Int(xs.BinarySearch(start.x), ys.BinarySearch(start.y));
            var target = new Vector2Int(xs.BinarySearch(bed.x), ys.BinarySearch(bed.y));
            var visited = new bool[xs.Count, ys.Count];
            var open = new Queue<Vector2Int>();

            Visit(origin.x, origin.y);
            while (open.Count > 0)
            {
                Vector2Int point = open.Dequeue();
                if (point == target)
                {
                    return true;
                }

                Visit(point.x - 1, point.y);
                Visit(point.x + 1, point.y);
                Visit(point.x, point.y - 1);
                Visit(point.x, point.y + 1);
            }
            return false;

            bool InsideRoom(Vector2 point)
            {
                return point.x >= left && point.x <= right &&
                    point.y >= bottom && point.y <= top;
            }

            void AddObstacle(Rect furniture)
            {
                // Use a square around the player so clearance holds at furniture corners.
                Rect obstacle = Rect.MinMaxRect(
                    furniture.xMin - playerRadius, furniture.yMin - playerRadius,
                    furniture.xMax + playerRadius, furniture.yMax + playerRadius);
                if (obstacle.xMax < left || obstacle.xMin > right ||
                    obstacle.yMax < bottom || obstacle.yMin > top)
                {
                    return;
                }

                obstacles.Add(obstacle);
                xCuts.Add(Mathf.Clamp(obstacle.xMin, left, right));
                xCuts.Add(Mathf.Clamp(obstacle.xMax, left, right));
                yCuts.Add(Mathf.Clamp(obstacle.yMin, bottom, top));
                yCuts.Add(Mathf.Clamp(obstacle.yMax, bottom, top));
            }

            void Visit(int x, int y)
            {
                if (x < 0 || x >= xs.Count || y < 0 || y >= ys.Count || visited[x, y])
                {
                    return;
                }
                visited[x, y] = true;
                foreach (Rect obstacle in obstacles)
                {
                    if (xs[x] >= obstacle.xMin && xs[x] <= obstacle.xMax &&
                        ys[y] >= obstacle.yMin && ys[y] <= obstacle.yMax)
                    {
                        return;
                    }
                }

                open.Enqueue(new Vector2Int(x, y));
            }
        }

        private static List<float> SampleAxis(List<float> cuts)
        {
            // Obstacle boundaries and one point in each gap capture the walkable connections.
            cuts.Sort();
            var samples = new List<float>(cuts.Count * 2) { cuts[0] };
            float previous = cuts[0];
            foreach (float cut in cuts)
            {
                if (cut <= previous)
                {
                    continue;
                }

                float midpoint = previous + (cut - previous) * 0.5f;
                if (midpoint > previous && midpoint < cut)
                {
                    samples.Add(midpoint);
                }
                samples.Add(cut);
                previous = cut;
            }
            return samples;
        }
    }
}
