using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    internal static class SpecShelterProbe
    {
        private const int SampleCount = 64;
        private const float MinPositiveDistance = 0.0001f;
        private const float GoldenAngle = 2.39996323f;

        private static readonly Vector3[] UpperHemisphereSamples = CreateSamples();

        internal static Vector4 Evaluate(Vector3 point, IReadOnlyList<HarborSkyOccluder> blockers)
        {
            if (blockers == null || blockers.Count == 0)
                return Vector4.zero;

            float blockedWeight = 0f;
            Vector3 blockedMoment = Vector3.zero;
            float inverseSampleCount = 1f / SampleCount;

            for (int sampleIndex = 0; sampleIndex < UpperHemisphereSamples.Length; sampleIndex++)
            {
                Vector3 direction = UpperHemisphereSamples[sampleIndex];
                bool blocked = false;

                for (int blockerIndex = 0; blockerIndex < blockers.Count; blockerIndex++)
                {
                    HarborSkyOccluder blocker = blockers[blockerIndex];
                    if (IntersectsForward(point, direction, blocker.Min, blocker.Max))
                    {
                        blocked = true;
                        break;
                    }
                }

                if (blocked)
                {
                    blockedWeight += inverseSampleCount;
                    blockedMoment += direction * inverseSampleCount;
                }
            }

            return new Vector4(
                blockedWeight * 0.5f,
                blockedMoment.x,
                blockedMoment.y,
                blockedMoment.z);
        }

        private static Vector3[] CreateSamples()
        {
            var samples = new Vector3[SampleCount];
            for (int i = 0; i < SampleCount; i++)
            {
                // Uniform height gives equal solid angle; the golden angle stratifies azimuth.
                float height = (i + 0.5f) / SampleCount;
                float radial = Mathf.Sqrt(1f - height * height);
                float angle = i * GoldenAngle;
                float cosine = Mathf.Cos(angle);
                float sine = Mathf.Sin(angle);
                samples[i] = new Vector3(radial * cosine, height, radial * sine);
            }

            return samples;
        }

        private static bool IntersectsForward(Vector3 origin, Vector3 direction, Vector3 min, Vector3 max)
        {
            float nearDistance = float.NegativeInfinity;
            float farDistance = float.PositiveInfinity;

            if (!ClipAxis(origin.x, direction.x, min.x, max.x, ref nearDistance, ref farDistance) ||
                !ClipAxis(origin.y, direction.y, min.y, max.y, ref nearDistance, ref farDistance) ||
                !ClipAxis(origin.z, direction.z, min.z, max.z, ref nearDistance, ref farDistance))
                return false;

            return farDistance > MinPositiveDistance &&
                   farDistance >= Mathf.Max(nearDistance, MinPositiveDistance);
        }

        private static bool ClipAxis(
            float origin,
            float direction,
            float min,
            float max,
            ref float nearDistance,
            ref float farDistance)
        {
            if (Mathf.Abs(direction) < 1e-8f)
                return origin >= min && origin <= max;

            float first = (min - origin) / direction;
            float second = (max - origin) / direction;
            if (first > second)
            {
                float swap = first;
                first = second;
                second = swap;
            }

            nearDistance = Mathf.Max(nearDistance, first);
            farDistance = Mathf.Min(farDistance, second);
            return farDistance >= nearDistance;
        }
    }
}
