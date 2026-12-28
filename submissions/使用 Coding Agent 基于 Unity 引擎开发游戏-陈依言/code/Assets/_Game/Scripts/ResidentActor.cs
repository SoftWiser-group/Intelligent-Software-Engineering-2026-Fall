using System;
using UnityEngine;

namespace SproutHarbor
{
    internal sealed class ResidentActor
    {
        const float ArrivedRadius = .066f;
        const float FootCycle = .49f;
        const float StanceFraction = .58f;

        readonly struct Joint
        {
            internal readonly Transform Node;
            readonly Vector3 rest;
            readonly Quaternion rotation;

            internal Joint(Transform node)
            {
                Node = node;
                rest = node.localPosition;
                rotation = node.localRotation;
            }

            internal void Set(Vector3 offset, Vector3 angles)
            {
                Node.localPosition = rest + offset;
                Node.localRotation = rotation * Quaternion.Euler(angles);
            }
        }

        readonly CharacterController motor;
        readonly Joint body, head, armLeft, armRight, footLeft, footRight, tail;
        readonly bool useVibe;
        Vector3 velocity;
        float strideDistance, gaitWeight, idleTime, headYaw, waveTime;
        int node, next;
        bool initialized;

        internal ResidentProfile Profile { get; }
        internal ResidentStop Stop { get; private set; }
        internal Transform Visual { get; }
        internal Transform MotorRoot => motor.transform;
        internal Vector3 Position => motor.transform.position;
        internal Vector3 ViewCenter => Position + Vector3.up * .79f;
        internal int Node => node;
        internal bool Walking => next != node;
        internal float Speed => velocity.magnitude;

        internal ResidentActor(HarborWorld world, Transform parent, ResidentProfile profile, bool vibe)
        {
            Profile = profile;
            useVibe = vibe;
            var root = new GameObject(profile.name, typeof(CharacterController));
            root.transform.SetParent(parent, false);
            motor = root.GetComponent<CharacterController>();
            motor.center = Vector3.up * .63f;
            motor.height = 1.26f;
            motor.radius = .20f;
            motor.stepOffset = .11f;
            motor.skinWidth = .020f;
            motor.minMoveDistance = 0;
            Visual = world.Model(profile.model, Vector3.zero, yaw: 180, parent: root.transform);
            world.CharacterLines.Register(Visual);

            var joints = Visual.GetComponentsInChildren<Transform>(true);
            Joint Bind(string role)
            {
                var transform = Array.Find(joints, child => child.name == profile.model + role);
                if (!transform) throw new InvalidOperationException("Missing resident joint " + profile.model + role);
                return new Joint(transform);
            }

            body = Bind("Body");
            head = Bind("Head");
            armLeft = Bind("ArmL");
            armRight = Bind("ArmR");
            footLeft = Bind("FootL");
            footRight = Bind("FootR");
            tail = Bind("Tail");
        }

        internal void Refresh(FarmState farm, bool reset)
        {
            Stop = Profile.StopFor(farm);
            if (initialized && !reset) return;
            initialized = true;
            node = next = Stop.node;
            velocity = Vector3.zero;
            gaitWeight = headYaw = waveTime = 0;
            motor.enabled = false;
            motor.transform.SetPositionAndRotation(Profile.route[node] + Vector3.up * .075f,
                Quaternion.Euler(0, Stop.yaw, 0));
            motor.enabled = true;
        }

        internal void Wave() => waveTime = .90f;

        internal void Tick(FarmState farm, Vector3 player, bool conversing, float elapsed)
        {
            if (!initialized || elapsed <= 0) return;
            float dt = Mathf.Min(elapsed, .06f);
            Stop = Profile.StopFor(farm);
            if (next == node && next != Stop.node) next += Math.Sign(Stop.node - node);

            var root = motor.transform;
            Vector3 offset = Flat(Profile.route[next] - root.position);
            if (offset.sqrMagnitude <= ArrivedRadius * ArrivedRadius)
            {
                node = next;
                offset = Vector3.zero;
            }
            var toPlayer = Flat(player - root.position);
            bool yielding = toPlayer.sqrMagnitude < .64f &&
                Vector3.Dot(toPlayer, offset) > 0;
            Vector3 start = root.position;
            Vector3 request = conversing || yielding || !Walking ? Vector3.zero :
                useVibe ? ResidentMoveVibe.Step(velocity, offset, dt, Profile.walkingSpeed) :
                ResidentMoveSpec.Step(velocity, offset, dt, Profile.walkingSpeed);

            motor.Move((request + Vector3.down * 1.05f) * dt);
            Vector3 travelled = Flat(root.position - start);
            velocity = travelled / dt;
            if (travelled.sqrMagnitude > .000001f)
                root.rotation = Quaternion.RotateTowards(root.rotation, Quaternion.LookRotation(travelled), 220 * dt);
            else if ((conversing || yielding) && toPlayer.sqrMagnitude > .0001f)
                root.rotation = Quaternion.RotateTowards(root.rotation, Quaternion.LookRotation(toPlayer), 155 * dt);
            else if (!Walking && toPlayer.sqrMagnitude > 1.5f * 1.5f)
                root.rotation = Quaternion.RotateTowards(root.rotation, Quaternion.Euler(0, Stop.yaw, 0), 105 * dt);

            strideDistance = Mathf.Repeat(strideDistance + travelled.magnitude, FootCycle);
            gaitWeight = Mathf.MoveTowards(gaitWeight, Mathf.Clamp01(Speed / .81f), dt * 6f);
            idleTime += dt;
            waveTime = Mathf.Max(0, waveTime - dt);
            float look = toPlayer.sqrMagnitude < 1.58f * 1.58f && toPlayer.sqrMagnitude > .0001f
                ? Mathf.Clamp(Vector3.SignedAngle(root.forward, toPlayer, Vector3.up), -38f, 38f) : 0;
            headYaw = Mathf.MoveTowards(headYaw, look, 128 * dt);
            Pose();
        }

        void Pose()
        {
            float phase = strideDistance / FootCycle;
            float spring = Mathf.Sin(2 * Mathf.PI * phase);
            float bodyLift = .021f * Mathf.Abs(spring) * gaitWeight + .007f * Mathf.Sin(idleTime * 3.1f);
            float roll = 3.3f * spring * gaitWeight;
            var lift = Vector3.up * bodyLift;
            body.Set(lift, new Vector3(0, 0, roll));
            head.Set(lift, new Vector3(-.5f + 1.35f * Mathf.Sin(idleTime * 1.8f), headYaw, -.48f * roll));

            armLeft.Set(lift, new Vector3(21 * spring * gaitWeight, 0, -4));
            float waving = Mathf.Sin(waveTime / .90f * Mathf.PI);
            armRight.Set(lift, new Vector3(-21 * spring * gaitWeight - 17 * waving,
                0, 5 + waving * (112 + 11 * Mathf.Sin(waveTime * 22))));
            tail.Set(lift, new Vector3(4 * Mathf.Sin(idleTime * 2.1f), 13 * spring * gaitWeight, -.25f * roll));
            PoseFoot(footLeft, phase);
            PoseFoot(footRight, Mathf.Repeat(phase + .5f, 1));
        }

        void PoseFoot(Joint foot, float phase)
        {
            float halfTravel = FootCycle * StanceFraction * .5f;
            float swing = Mathf.InverseLerp(StanceFraction, 1, phase);
            float localZ = Mathf.Lerp(-halfTravel, halfTravel, phase / StanceFraction);
            float height = 0;
            if (swing > 0)
            {
                localZ = Mathf.SmoothStep(halfTravel, -halfTravel, swing);
                height = .078f * Mathf.Sin(Mathf.PI * swing);
            }
            foot.Set(new Vector3(0, height, localZ) * gaitWeight,
                new Vector3(-12f * Mathf.Sin(Mathf.PI * swing) * gaitWeight, 0, 0));
        }

        static Vector3 Flat(Vector3 point) => new(point.x, 0, point.z);
    }
}
