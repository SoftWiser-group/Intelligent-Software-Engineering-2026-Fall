using System;
using UnityEngine;

namespace SproutHarbor
{
    internal static class GardenAimVibe
    {
        const float GridStep = .25f;
        const float AssistRadius = .30f;

        internal static bool TryAim(Vector3 pointer, Predicate<Vector3> canPlace, out Vector3 position)
        {
            var snapped = new Vector3(
                Mathf.Round(pointer.x / GridStep) * GridStep,
                pointer.y,
                Mathf.Round(pointer.z / GridStep) * GridStep);

            position = snapped;
            if (canPlace(snapped)) return true;

            bool found = false;
            float bestDistanceSquared = AssistRadius * AssistRadius;
            for (int x = -1; x <= 1; x++)
            {
                for (int z = -1; z <= 1; z++)
                {
                    if (x == 0 && z == 0) continue;
                    var candidate = new Vector3(snapped.x + x * GridStep, pointer.y, snapped.z + z * GridStep);
                    float dx = candidate.x - pointer.x;
                    float dz = candidate.z - pointer.z;
                    float distanceSquared = dx * dx + dz * dz;

                    if (distanceSquared > bestDistanceSquared ||
                        (found && distanceSquared == bestDistanceSquared) ||
                        !canPlace(candidate)) continue;

                    position = candidate;
                    bestDistanceSquared = distanceSquared;
                    found = true;
                }
            }

            return found;
        }
    }
}
