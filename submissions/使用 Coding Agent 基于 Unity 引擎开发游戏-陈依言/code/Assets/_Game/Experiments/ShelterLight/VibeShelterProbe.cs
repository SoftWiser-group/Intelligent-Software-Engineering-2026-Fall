using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    internal static class VibeShelterProbe
    {
        private const int DirectionCount = 64;
        private const int SpatialSampleCount = 7;
        private const float SpatialRadius = 0.14f;
        private const float RayEpsilon = 0.002f;

        // Fibonacci samples cover the upper hemisphere uniformly in solid angle.
        // Spatial jitter averages the hard box edges into a stable, natural transition.
        internal static Vector4 Evaluate(Vector3 point, IReadOnlyList<HarborSkyOccluder> blockers)
        {
            if (blockers == null || blockers.Count == 0)
                return Vector4.zero;

            var normalMatrix = new double[4, 4];
            var rhs = new double[4];
            var totalLoss = 0.0;

            for (var i = 0; i < DirectionCount; i++)
            {
                var direction = UpperHemisphereDirection(i, DirectionCount);
                var basis = new[] { 1.0, (double)direction.x, (double)direction.y, (double)direction.z };

                for (var row = 0; row < 4; row++)
                    for (var column = 0; column < 4; column++)
                        normalMatrix[row, column] += basis[row] * basis[column];

                var occludedSamples = 0;
                for (var sample = 0; sample < SpatialSampleCount; sample++)
                {
                    var samplePoint = point + SpatialOffset(sample);
                    if (IsOccluded(samplePoint, direction, blockers))
                        occludedSamples++;
                }

                var loss = (double)occludedSamples / SpatialSampleCount;
                totalLoss += loss;
                for (var row = 0; row < 4; row++)
                    rhs[row] += basis[row] * loss;
            }

            if (!Solve(normalMatrix, rhs, out var coefficients))
                return Vector4.zero;

            var averageLoss = Mathf.Clamp01((float)(totalLoss / DirectionCount));
            return new Vector4(
                averageLoss,
                (float)coefficients[1],
                (float)coefficients[2],
                (float)coefficients[3]);
        }

        private static Vector3 UpperHemisphereDirection(int index, int count)
        {
            var y = (index + 0.5f) / count;
            var radius = Mathf.Sqrt(Mathf.Max(0f, 1f - y * y));
            var angle = index * 2.39996323f;
            return new Vector3(Mathf.Cos(angle) * radius, y, Mathf.Sin(angle) * radius);
        }

        private static Vector3 SpatialOffset(int index)
        {
            if (index == 0)
                return Vector3.zero;

            var angle = (index - 1) * 2.39996323f;
            var radius = SpatialRadius * Mathf.Sqrt((index - 0.5f) / (SpatialSampleCount - 0.5f));
            return new Vector3(Mathf.Cos(angle) * radius, 0f, Mathf.Sin(angle) * radius);
        }

        private static bool IsOccluded(Vector3 origin, Vector3 direction, IReadOnlyList<HarborSkyOccluder> blockers)
        {
            origin += direction * RayEpsilon;
            for (var i = 0; i < blockers.Count; i++)
            {
                var blocker = blockers[i];
                if (RayIntersectsBox(origin, direction, blocker.Min, blocker.Max))
                    return true;
            }

            return false;
        }

        private static bool RayIntersectsBox(Vector3 origin, Vector3 direction, Vector3 min, Vector3 max)
        {
            var near = 0f;
            var far = float.PositiveInfinity;

            if (!ClipAxis(origin.x, direction.x, min.x, max.x, ref near, ref far) ||
                !ClipAxis(origin.y, direction.y, min.y, max.y, ref near, ref far) ||
                !ClipAxis(origin.z, direction.z, min.z, max.z, ref near, ref far))
                return false;

            return far > RayEpsilon && near <= far;
        }

        private static bool ClipAxis(float origin, float direction, float min, float max, ref float near, ref float far)
        {
            if (Mathf.Abs(direction) < 1e-6f)
                return origin >= min && origin <= max;

            var first = (min - origin) / direction;
            var second = (max - origin) / direction;
            if (first > second)
            {
                var swap = first;
                first = second;
                second = swap;
            }

            near = Mathf.Max(near, first);
            far = Mathf.Min(far, second);
            return near <= far;
        }

        private static bool Solve(double[,] matrix, double[] vector, out double[] result)
        {
            const int size = 4;
            result = new double[size];
            var augmented = new double[size, size + 1];

            for (var row = 0; row < size; row++)
            {
                for (var column = 0; column < size; column++)
                    augmented[row, column] = matrix[row, column];
                augmented[row, size] = vector[row];
            }

            for (var pivot = 0; pivot < size; pivot++)
            {
                var bestRow = pivot;
                for (var row = pivot + 1; row < size; row++)
                    if (Math.Abs(augmented[row, pivot]) > Math.Abs(augmented[bestRow, pivot]))
                        bestRow = row;

                if (Math.Abs(augmented[bestRow, pivot]) < 1e-10)
                    return false;

                if (bestRow != pivot)
                    for (var column = pivot; column <= size; column++)
                    {
                        var swap = augmented[pivot, column];
                        augmented[pivot, column] = augmented[bestRow, column];
                        augmented[bestRow, column] = swap;
                    }

                var divisor = augmented[pivot, pivot];
                for (var column = pivot; column <= size; column++)
                    augmented[pivot, column] /= divisor;

                for (var row = 0; row < size; row++)
                {
                    if (row == pivot)
                        continue;

                    var factor = augmented[row, pivot];
                    for (var column = pivot; column <= size; column++)
                        augmented[row, column] -= factor * augmented[pivot, column];
                }
            }

            for (var row = 0; row < size; row++)
                result[row] = augmented[row, size];
            return true;
        }
    }
}
