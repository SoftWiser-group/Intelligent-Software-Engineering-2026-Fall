using UnityEngine;

namespace SproutHarbor
{
    internal enum HenPlace { Perch, Pasture, Shelter, Coop }

    internal sealed class HarborHenRoutine
    {
        internal static readonly Vector3 Perch = new(.11f, 0, -.20f);
        internal static readonly Vector3 Shelter = new(.12f, 0, -.055f);
        static readonly Vector3 Trough = new(.38f, .175f, .28f);
        static readonly Vector3 PastureGate = new(.72f, 0, -.55f);
        static readonly Vector3 SouthPassage = new(.08f, 0, -.63f);
        static readonly Vector3 RampFoot = new(-.73f, 0, -.49f);
        static readonly Vector3 Threshold = new(-.73f, 0, .144f);
        static readonly Vector3 Roost = new(-.73f, 0, .665f);
        static readonly Vector3 PorchFacing = new Vector3(.48f, 0, -.82f).normalized;
        const float WalkSpeed = .72f;
        const float Acceleration = 2.6f;

        readonly Vector3[] foragePoints;
        readonly Vector3[] route = new Vector3[7];
        int cursor, count, forageIndex;
        bool initialized;
        float stopTime, speed;

        internal HenPlace Place { get; private set; }
        internal Vector3 Position { get; private set; }
        internal Vector3 Facing { get; private set; } = PorchFacing;
        internal float Walked { get; private set; }
        internal float Travel { get; private set; }
        internal bool AtStop => cursor == count;
        internal bool Roosted => Place == HenPlace.Coop && AtStop;
        internal bool Tucking => OnRamp(Position) && Position.z > .007f;
        internal int ForageIndex => forageIndex;
        internal Vector3 PeckTarget => Place == HenPlace.Shelter ? Trough
            : Position + Facing * .375f + Vector3.up * .041f;

        internal HarborHenRoutine(Vector3[] stops) => foragePoints = stops;

        internal void Choose(HenPlace next)
        {
            if (!initialized)
            {
                initialized = true;
                Position = next switch
                {
                    HenPlace.Coop => Roost,
                    HenPlace.Shelter => Shelter,
                    _ => Perch
                };
                Position = OnFloor(Position);
                Facing = next == HenPlace.Coop ? Vector3.forward : PorchFacing;
                if (next != HenPlace.Pasture)
                {
                    Place = next;
                    return;
                }
            }
            else if (Place == next) return;

            Place = next;
            cursor = count = 0;
            stopTime = 0f;
            bool onRamp = OnRamp(Position);
            bool inPasture = Position.x > .64f;
            if (Place == HenPlace.Coop)
            {
                if (!onRamp)
                {
                    if (inPasture) Add(PastureGate);
                    else if (Position.z >= Threshold.z) Add(Perch);
                    Add(SouthPassage);
                    Add(RampFoot);
                }
                if (Position.z <= Threshold.z || !onRamp) Add(Threshold);
                Add(Roost);
                return;
            }

            if (onRamp)
            {
                if (Position.z > Threshold.z) Add(Threshold);
                Add(RampFoot);
                Add(SouthPassage);
            }
            if (Place == HenPlace.Pasture)
            {
                if (!inPasture)
                {
                    if (Position.z > -.10f) Add(Perch);
                    Add(PastureGate);
                }
                Add(foragePoints[forageIndex]);
            }
            else
            {
                if (inPasture) Add(PastureGate);
                Add(Perch);
                if (Place == HenPlace.Shelter) Add(Shelter);
            }
        }

        void Add(Vector3 point)
        {
            var previous = count == 0 ? Position : route[count - 1];
            if (Flat(point - previous).sqrMagnitude >= .0001f)
                route[count++] = point;
        }

        internal void Tick(float dt)
        {
            Travel = 0;
            if (AtStop)
            {
                speed = 0;
                stopTime += dt;
                if (Place == HenPlace.Pasture && stopTime >= 2.32f)
                {
                    forageIndex = (forageIndex + 1) % foragePoints.Length;
                    cursor = count = 0;
                    Add(foragePoints[forageIndex]);
                    stopTime = 0f;
                }
                else if (Place == HenPlace.Shelter)
                    Turn(Trough - Position, dt);
                else if (Place == HenPlace.Perch)
                    Turn(PorchFacing, dt);
                return;
            }

            var delta = Flat(route[cursor] - Position);
            float distance = delta.magnitude;
            if (distance < .001f)
            {
                Position = OnFloor(route[cursor++]);
                stopTime = 0f;
                return;
            }

            var direction = delta / distance;
            Turn(direction, dt);
            if (Vector3.Dot(direction, Facing) < .978f)
            {
                speed = 0f;
                return;
            }

            float targetSpeed = Mathf.Min(WalkSpeed, Mathf.Sqrt(2f * Acceleration * distance));
            speed = Mathf.MoveTowards(speed, targetSpeed, dt * Acceleration);
            Travel = Mathf.Min(distance, speed * dt);
            Walked += Travel;
            Position = OnFloor(Position + direction * Travel);
            if (distance - Travel <= .001f)
            {
                Position = OnFloor(route[cursor++]);
                stopTime = 0f;
            }
        }

        void Turn(Vector3 direction, float dt)
        {
            direction = Flat(direction);
            if (direction.sqrMagnitude > .0001f)
                Facing = Vector3.RotateTowards(Facing, direction.normalized, 8f * dt, 0f);
        }

        internal float Peck(bool fed)
        {
            if (!AtStop) return 0f;
            if (Place == HenPlace.Pasture)
                return Mathf.Max(PeckAt(stopTime, .31f, .47f), PeckAt(stopTime, .96f, .51f));
            if (Place == HenPlace.Shelter && fed)
                return PeckAt(Mathf.Repeat(stopTime, 1.69f), .28f, .64f);
            return 0f;
        }

        static float PeckAt(float time, float start, float length)
        {
            float t = Mathf.Clamp01((time - start) / length);
            return Mathf.Sin(Mathf.PI * t) * Mathf.Sin(Mathf.PI * t);
        }

        internal static Vector3 Flat(Vector3 v) => new(v.x, 0, v.z);
        static bool OnRamp(Vector3 p) => Mathf.Abs(p.x - RampFoot.x) <= .29f && p.z >= RampFoot.z;

        internal static float FloorHeight(Vector3 p)
        {
            if (!OnRamp(p)) return 0f;
            if (p.z >= .105f) return .395f;
            int tread = Mathf.FloorToInt((p.z + .438f) / .072f);
            return tread < 0 ? 0f : .0845f + Mathf.Min(tread, 7) * .041f;
        }

        static Vector3 OnFloor(Vector3 p)
        {
            if (!OnRamp(p)) return Flat(p);
            // Ease the body along the slope while each foot samples its actual tread.
            p.y = p.z < -.40f ? .0845f * Mathf.InverseLerp(-.47f, -.40f, p.z)
                : Mathf.Lerp(.0845f, .395f, Mathf.InverseLerp(-.40f, .105f, p.z));
            return p;
        }
    }
}
