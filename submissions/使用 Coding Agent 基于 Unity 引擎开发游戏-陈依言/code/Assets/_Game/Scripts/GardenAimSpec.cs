using System;
using UnityEngine;

namespace SproutHarbor
{
    internal static class GardenAimSpec
    {
        const float GridSpacing = .28f;
        const float MaxDistance = .32f;
        const int CandidateCount = 5;

        internal static bool TryAim(Vector3 pointer, Predicate<Vector3> canPlace, out Vector3 position)
        {
            double gridX = Math.Round(pointer.x / GridSpacing, MidpointRounding.AwayFromZero);
            double gridZ = Math.Round(pointer.z / GridSpacing, MidpointRounding.AwayFromZero);
            position = new Vector3((float)(gridX * GridSpacing), 0, (float)(gridZ * GridSpacing));

            double maxDistanceSquared = (double)MaxDistance * MaxDistance;
            int checkedMask = 0;
            for (int attempt = 0; attempt < CandidateCount; attempt++)
            {
                int bestIndex = -1;
                double bestDistanceSquared = maxDistanceSquared;
                Vector3 bestPosition = default;
                for (int index = 0; index < CandidateCount; index++)
                {
                    if ((checkedMask & (1 << index)) != 0) continue;

                    // Ties inherit ascending grid X, then ascending grid Z.
                    (int offsetX, int offsetZ) = index switch
                    {
                        0 => (-1, 0),
                        1 => (0, -1),
                        2 => (0, 0),
                        3 => (0, 1),
                        _ => (1, 0)
                    };
                    var candidate = new Vector3(
                        (float)((gridX + offsetX) * GridSpacing), 0, (float)((gridZ + offsetZ) * GridSpacing));
                    double dx = (double)candidate.x - pointer.x;
                    double dz = (double)candidate.z - pointer.z;
                    double distanceSquared = dx * dx + dz * dz;
                    if (distanceSquared <= bestDistanceSquared &&
                        (bestIndex < 0 || distanceSquared < bestDistanceSquared))
                    {
                        bestIndex = index;
                        bestDistanceSquared = distanceSquared;
                        bestPosition = candidate;
                    }
                }

                if (bestIndex < 0) break;
                checkedMask |= 1 << bestIndex;
                if (!canPlace(bestPosition)) continue;
                position = bestPosition;
                return true;
            }
            return false;
        }
    }
}
