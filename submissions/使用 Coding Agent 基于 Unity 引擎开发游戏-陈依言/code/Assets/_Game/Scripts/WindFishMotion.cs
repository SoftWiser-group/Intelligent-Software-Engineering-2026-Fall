using System;
using UnityEngine;

namespace SproutHarbor
{
    internal struct WindFishPose
    {
        internal float Body, Tail, BodyVelocity, TailVelocity;
    }

    // Closed-form damped oscillator for a target held constant during this step.
    internal readonly struct WindFishSpring
    {
        readonly double frequencySquared, decayRate, dampedFrequency;

        internal WindFishSpring(double frequency, double damping)
        {
            frequencySquared = frequency * frequency;
            decayRate = frequency * damping;
            dampedFrequency = frequency * Math.Sqrt(1 - damping * damping);
        }

        internal void Advance(ref float angle, ref float speed, float target, float dt)
        {
            double error = angle - target;
            double decay = Math.Exp(-decayRate * dt);
            double phase = dampedFrequency * dt;
            double cosine = Math.Cos(phase);
            double sine = Math.Sin(phase) / dampedFrequency;
            angle = target + (float)(decay * (error * cosine + (speed + decayRate * error) * sine));
            speed = (float)(decay * (speed * cosine - (decayRate * speed + frequencySquared * error) * sine));
        }
    }

    internal static class WindFishVibe
    {
        static readonly WindFishSpring Body = new(6, .65);
        static readonly WindFishSpring Tail = new(10, .48);

        internal static int Substeps(float dt) => Math.Min(32, (int)Math.Ceiling(dt * 90.0));

        internal static void Step(ref WindFishPose pose, float gust, float dt)
        {
            if (!float.IsFinite(dt) || dt <= 0) return;
            float wind = Math.Clamp(gust, -1, 1);
            float bodyTarget = wind * (10f + 18f * Math.Abs(wind));
            int steps = Substeps(dt);
            float stepTime = dt / steps;

            for (int step = 0; step < steps; step++)
            {
                Body.Advance(ref pose.Body, ref pose.BodyVelocity, bodyTarget, stepTime);
                float hingeDrive = .18f * pose.Body - .22f * pose.BodyVelocity;
                float tailTarget = 34f * (float)Math.Tanh(hingeDrive / 34f);
                Tail.Advance(ref pose.Tail, ref pose.TailVelocity, tailTarget, stepTime);
            }
        }
    }

    internal static class WindFishSpec
    {
        static readonly WindFishSpring Body = new(9, .78);
        static readonly WindFishSpring Tail = new(13, .84);

        internal static void Step(ref WindFishPose pose, float gust, float dt)
        {
            dt = Math.Clamp(dt, 0, .06f);
            if (!(dt > 0)) return;
            gust = Math.Clamp(gust, -1, 1);
            Body.Advance(ref pose.Body, ref pose.BodyVelocity, 23f * gust, dt);
            Limit(ref pose.Body, ref pose.BodyVelocity, 30);
            float tailTarget = Math.Clamp(9f * gust - .08f * pose.BodyVelocity, -16, 16);
            Tail.Advance(ref pose.Tail, ref pose.TailVelocity, tailTarget, dt);
            Limit(ref pose.Tail, ref pose.TailVelocity, 20);
        }

        static void Limit(ref float angle, ref float speed, float limit)
        {
            angle = Math.Clamp(angle, -limit, limit);
            if ((angle == limit && speed > 0) || (angle == -limit && speed < 0)) speed = 0;
        }
    }

    internal sealed class WindFishMotion : MonoBehaviour
    {
        Transform hinge;
        WindFishPose pose;
        bool vibe;
        internal WindFishPose Pose => pose;
        internal Transform Hinge => hinge;

        internal void Bind(Transform tail)
        {
            hinge = tail;
            vibe = HarborGame.Arg("-harbor-windfish") == "vibe";
        }

        void LateUpdate()
        {
            float wind = Shader.GetGlobalFloat(HarborSceneLooks.BorderWind);
            Step(Gust(Time.time, transform.position, wind), Mathf.Min(Time.deltaTime, .06f));
        }

        internal static float Gust(float seconds, Vector3 point, float wind)
        {
            float phase = point.x * .39f + point.z * .21f;
            return wind * (.39f * Mathf.Sin(seconds * 1.38f + phase) +
                .15f * Mathf.Sin(seconds * 4.17f + phase));
        }

        internal void Step(float gust, float delta)
        {
            if (vibe) WindFishVibe.Step(ref pose, gust, delta);
            else WindFishSpec.Step(ref pose, gust, delta);
            transform.localRotation = Quaternion.Euler(pose.Body * .21f, pose.Body, pose.Body * .33f);
            hinge.localRotation = Quaternion.Euler(0, pose.Tail, 0);
        }
    }
}
