using System;
using UnityEngine;

namespace SproutHarbor
{
    internal sealed class HarborPasture
    {
        readonly struct Joint
        {
            internal readonly Transform Node;
            readonly Vector3 restPosition;
            readonly Quaternion restRotation;

            internal Joint(Transform node)
            {
                Node = node;
                restPosition = node.localPosition;
                restRotation = node.localRotation;
            }

            internal void Pose(Transform motor, Vector3 offset, Vector3 angles)
            {
                var parent = Node.parent;
                Node.localPosition = restPosition + parent.InverseTransformVector(motor.TransformVector(offset));
                var turn = motor.rotation * Quaternion.Euler(angles) * Quaternion.Inverse(motor.rotation);
                Node.rotation = turn * parent.rotation * restRotation;
            }
        }

        static readonly float[] FootPhases = { 0f, .50f, .72f, .22f };
        readonly HarborWorld world;
        readonly Transform root, plot;
        readonly Joint[] legs = new Joint[4];
        Transform yard, motor, hay;
        GameObject[] bottles;
        Joint body, head, tail, leftEar, rightEar;
        Vector3 position, velocity, facing = new Vector3(.85f, 0, -.52f).normalized;
        float clock, walked, gait, lookYaw, chew, milkGesture, standUntil;
        int pastureIndex, lastDay = -1;
        string lastFeed;
        bool wasAtGrass;

        internal PastureProfile Profile { get; }
        internal Vector3 Access => root.TransformPoint(Profile.access);
        internal bool IsBuilt => yard && yard.gameObject.activeSelf;
        internal Vector3 CowPosition => IsBuilt ? motor.position : root.position;
        internal Vector3 ViewCenter => IsBuilt ? CowPosition + Vector3.up * .65f
            : root.TransformPoint(new Vector3(.90f, .58f, .57f));
        internal int VisibleMilk { get; private set; }
        internal bool HayVisible => hay && hay.gameObject.activeInHierarchy;
        internal float Walked => walked;

        internal HarborPasture(HarborWorld world, Transform parent, PastureProfile profile)
        {
            this.world = world;
            Profile = profile;
            root = new GameObject(profile.name + "的牧棚").transform;
            root.SetParent(parent, false);
            root.position = profile.position;
            plot = world.Model(profile.plotModel, Vector3.zero, parent: root);
        }

        internal bool CanReach(Vector3 player, Vector3 forward)
        {
            Vector3 p = player - Access;
            p.y = 0;
            return p.x >= -.17f && p.sqrMagnitude < 1.23f * 1.23f && Vector3.Dot(forward, -p) >= -.035f;
        }

        void BuildView()
        {
            yard = new GameObject("Dairy yard").transform;
            yard.SetParent(root, false);
            var shelter = world.Model(Profile.barnModel, Vector3.zero, parent: yard);
            hay = Part(shelter, "PastureHay");
            motor = new GameObject("Cow motor").transform;
            motor.SetParent(yard, false);
            var cow = world.Model(Profile.animal, Vector3.zero, yaw: 180, parent: motor);
            body = new Joint(Part(cow, "CowBody"));
            head = new Joint(Part(cow, "CowHead"));
            tail = new Joint(Part(cow, "CowTail"));
            leftEar = new Joint(Part(cow, "CowEarL"));
            rightEar = new Joint(Part(cow, "CowEarR"));
            legs[0] = new Joint(Part(cow, "CowFrontL"));
            legs[1] = new Joint(Part(cow, "CowFrontR"));
            legs[2] = new Joint(Part(cow, "CowBackL"));
            legs[3] = new Joint(Part(cow, "CowBackR"));
            world.CharacterLines.Register(cow);

            bottles = new GameObject[Profile.milkCapacity];
            for (int i = 0; i < bottles.Length; i++)
            {
                var offset = Vector3.forward * (.214f * (i - (bottles.Length - 1) * .5f));
                bottles[i] = world.Model(Profile.product.produceModel, Profile.milkShelf + offset, .87f,
                    yaw: 66, parent: yard).gameObject;
            }

            Rail("Pasture south rail", new(0, .27f, -1.22f), new(3.64f, .54f, .12f));
            Rail("Pasture north rail", new(0, .27f, 1.22f), new(3.64f, .54f, .12f));
            Rail("Pasture west rail", new(-1.78f, .27f, 0), new(.12f, .54f, 2.44f));
            Rail("Pasture gate", new(1.78f, .27f, 0), new(.12f, .54f, 2.44f));
        }

        static Transform Part(Transform model, string name)
        {
            foreach (var node in model.GetComponentsInChildren<Transform>(true))
                if (node.name == name) return node;
            throw new InvalidOperationException("Missing pasture model joint " + name);
        }

        void Rail(string name, Vector3 center, Vector3 size)
        {
            var rail = new GameObject(name, typeof(BoxCollider));
            rail.transform.SetParent(yard, false);
            rail.transform.localPosition = center;
            rail.GetComponent<BoxCollider>().size = size;
        }

        internal void Refresh(FarmState farm)
        {
            var memory = farm.Pasture(Profile);
            bool built = memory.built;
            if (built && !yard) BuildView();
            bool wasBuilt = IsBuilt;
            plot.gameObject.SetActive(!built);
            if (yard) yard.gameObject.SetActive(built);
            VisibleMilk = built ? memory.ready : 0;
            if (!built) return;

            for (int i = 0; i < bottles.Length; i++) bottles[i].SetActive(i < VisibleMilk);
            hay.gameObject.SetActive(memory.lastCare == farm.day && memory.feed == "hay");
            if (wasBuilt && lastDay == farm.day) return;

            lastDay = farm.day;
            pastureIndex = 0;
            lastFeed = memory.feed;
            velocity = Vector3.zero;
            gait = chew = milkGesture = 0f;
            position = Sheltered(farm) ? Profile.shelter : Profile.waiting;
            wasAtGrass = false;
            ApplyRoot();
        }

        bool Sheltered(FarmState farm) =>
            farm.IsRainy || FarmClock.Dawn + farm.minutesSinceDawn >= Profile.shelterMinute;

        internal void ShowMilking() => milkGesture = .72f;

        internal void Tick(FarmState farm, Vector3 player, float time)
        {
            if (!IsBuilt) return;
            float dt = Mathf.Min(time, .05f);
            if (dt <= 0f) return;
            clock += dt;
            milkGesture = Mathf.Max(0, milkGesture-dt);
            var memory = farm.Pasture(Profile);
            if (lastFeed != memory.feed)
            {
                lastFeed = memory.feed;
                chew = 1.65f;
            }
            chew = Mathf.Max(0, chew-dt);

            bool sheltered = Sheltered(farm);
            var feed = Array.Find(Profile.feeds, choice => choice.id == memory.feed);
            bool grazing = !sheltered && memory.lastCare == farm.day && feed != null && feed.pasture;
            var target = sheltered ? Profile.shelter : grazing ? Profile.grass[pastureIndex] : Profile.waiting;
            // Keep the route from the lower pasture clear of the trough by the barn door.
            if (sheltered && position.x > -.36f && position.z < .33f) target = Profile.waiting;
            var offset = target-position;
            bool atGoal = offset.sqrMagnitude < .068f * .068f;
            if (grazing && atGoal && !wasAtGrass)
            {
                standUntil = clock + 3.1f + pastureIndex*.37f;
                wasAtGrass = true;
            }
            if (grazing && atGoal && clock >= standUntil && milkGesture <= 0f)
            {
                pastureIndex = (pastureIndex+1) % Profile.grass.Length;
                wasAtGrass = false;
                offset = Profile.grass[pastureIndex]-position;
                atGoal = false;
            }
            if (!grazing) wasAtGrass = false;

            velocity = milkGesture > 0f ? Vector3.zero : ResidentMoveSpec.Step(velocity, offset, dt, .71f);
            float travel = velocity.magnitude * dt;
            position += velocity*dt;
            walked += travel;
            Vector3 direction = travel > .001f ? velocity.normalized : sheltered
                ? new Vector3(.90f,0,-.44f).normalized : facing;
            facing = Vector3.RotateTowards(facing, direction, 2.45f*dt, 0f);
            gait = Mathf.MoveTowards(gait, Mathf.Clamp01(travel / (dt*.58f)), 5.4f*dt);
            ApplyRoot();
            Pose(player, grazing && atGoal, sheltered, dt);
        }

        void ApplyRoot()
        {
            float deck = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(-.63f,-.92f,position.x));
            motor.localPosition = position + Vector3.up * (.066f*deck);
            motor.localRotation = Quaternion.LookRotation(facing);
        }

        void Pose(Vector3 player, bool grazing, bool sheltered, float dt)
        {
            float steps = walked/.46f;
            float breath = Mathf.Sin(clock*2.6f);
            float sway = Mathf.Sin(steps*Mathf.PI*2f);
            float grazeTarget = grazing ? .75f + .22f * Mathf.Sin(clock*2.7f) : 0f;
            float jaw = chew > 0 ? .028f * Mathf.Sin(clock*15f) : 0f;
            float milk = milkGesture > 0 ? Mathf.Sin((.72f-milkGesture)*Mathf.PI/.72f) : 0f;
            body.Pose(motor, Vector3.up*(.010f*breath+.023f*Mathf.Abs(sway)*gait), new(.6f*breath,0,2.2f*sway*gait));
            var toward = player-motor.position;
            toward.y = 0;
            float attention = !grazing && toward.sqrMagnitude<2.85f*2.85f && gait<.15f
                ? Mathf.Clamp(Vector3.SignedAngle(facing,toward,Vector3.up),-41f,41f) : 0f;
            lookYaw = Mathf.MoveTowards(lookYaw, attention, 105f*dt);
            head.Pose(motor, new(0,.013f*breath-.108f*grazeTarget+.025f*milk,
                .057f*grazeTarget+jaw), new(26f*grazeTarget-7f*milk, lookYaw, sway*gait*1.2f));
            tail.Pose(motor, Vector3.up*(.007f*breath), new(2f*breath, 22f*Mathf.Sin(clock*2.2f), 5f*sway*gait));
            float ears = Mathf.Pow(Mathf.Max(0, Mathf.Sin(clock*1.9f)), 9) * (sheltered ? 10f : 16f);
            leftEar.Pose(motor, Vector3.zero, new(ears,0,breath*3f));
            rightEar.Pose(motor, Vector3.zero, new(-ears*.62f,0,-breath*3f));

            for (int i = 0; i < legs.Length; i++)
            {
                float phase = Mathf.Repeat(steps + FootPhases[i],1f);
                float swing = Mathf.Clamp01((phase-.63f)/.37f);
                float stride = phase < .63f ? Mathf.Lerp(.133f,-.133f,phase/.63f)
                    : Mathf.Lerp(-.133f,.133f,Mathf.SmoothStep(0,1,swing));
                float lift = Mathf.Sin(swing*Mathf.PI)*.084f;
                legs[i].Pose(motor,new(0,lift*gait,stride*gait),
                    new(22f*stride*gait + (i==2 ? milk*4f : 0f),0,0));
            }
        }
    }

    public sealed partial class HarborWorld
    {
        HarborPasture[] dairyYards;
        internal System.Collections.Generic.IReadOnlyList<HarborPasture> DairyYards => dairyYards;

        void BuildPastures()
        {
            var pens = PastureCatalog.Current.Pens;
            dairyYards = new HarborPasture[pens.Length];
            for (int i = 0; i < pens.Length; i++) dairyYards[i] = new HarborPasture(this, root, pens[i]);
        }

        void RefreshPastures(FarmState farm)
        {
            foreach (var pen in dairyYards) pen.Refresh(farm);
        }

        internal void TickPastures(FarmState farm, Vector3 player, float dt)
        {
            foreach (var pen in dairyYards) pen.Tick(farm, player, dt);
        }

        internal HarborPasture PastureInReach(Vector3 player, Vector3 forward)
        {
            foreach (var pen in dairyYards)
                if (pen.CanReach(player, forward)) return pen;
            return null;
        }
    }
}
