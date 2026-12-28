using UnityEngine;

namespace SproutHarbor
{
    internal static class ResidentMove
    {
        internal static Vector3 Limit(Vector3 next, Vector3 direction, float maxSpeed, float forwardLimit)
        {
            next = Vector3.ClampMagnitude(next, maxSpeed);
            float excess = Vector3.Dot(next, direction) - forwardLimit;
            return excess > 0 ? next - direction * excess : next;
        }
    }

    internal static class ResidentMoveVibe
    {
        const float Acceleration = 2.8f;
        const float Braking = 4f;
        const float ArrivalRadius = .015f;

        internal static Vector3 Step(Vector3 velocity, Vector3 targetOffset, float dt, float maxSpeed)
        {
            velocity.y = targetOffset.y = 0;
            if (maxSpeed <= 0) return Vector3.zero;
            if (dt <= 0) return Vector3.ClampMagnitude(velocity, maxSpeed);

            float distance = targetOffset.magnitude;
            if (distance <= ArrivalRadius) return Vector3.zero;
            var direction = targetOffset / distance;

            // Leave space for this update and the braking distance that follows it.
            float brakingStep = Braking * dt;
            float brakingSpeed = (2 * Braking * distance) /
                (Mathf.Sqrt(brakingStep * brakingStep + 2 * Braking * distance) + brakingStep);
            var desiredVelocity = direction * Mathf.Min(maxSpeed, brakingSpeed);
            float rate = Vector3.Dot(velocity, desiredVelocity - velocity) < 0 ? Braking : Acceleration;
            var next = Vector3.MoveTowards(velocity, desiredVelocity, rate * dt);
            return ResidentMove.Limit(next, direction, maxSpeed, distance / dt);
        }
    }

    internal static class ResidentMoveSpec
    {
        const float ArrivalRadius = .045f;
        const float Acceleration = 2.2f;
        const float Braking = 3.4f;

        internal static Vector3 Step(Vector3 velocity, Vector3 targetOffset, float dt, float maxSpeed)
        {
            velocity.y = targetOffset.y = 0;
            dt = Mathf.Clamp(dt, 0, .06f);
            if (dt == 0) return velocity;

            float distance = targetOffset.magnitude;
            if (maxSpeed <= 0 || distance <= ArrivalRadius) return Vector3.zero;

            var direction = targetOffset / distance;
            float remaining = distance - ArrivalRadius;
            float desired = Mathf.Min(maxSpeed, Mathf.Sqrt(2 * Braking * remaining));
            float rate = velocity.sqrMagnitude > desired * desired || Vector3.Dot(velocity, direction) < 0
                ? Braking : Acceleration;
            var next = Vector3.MoveTowards(velocity, direction * desired, rate * dt);
            return ResidentMove.Limit(next, direction, maxSpeed, remaining / dt);
        }
    }
}
