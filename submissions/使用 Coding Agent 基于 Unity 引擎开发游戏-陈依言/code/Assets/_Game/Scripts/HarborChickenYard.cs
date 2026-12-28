using System;
using UnityEngine;

namespace SproutHarbor
{
    internal sealed class HarborChickenYard
    {
        static readonly Vector3 Location = new(-6.76f, 0, -2.42f);
        static readonly Vector3[] NestSlots =
        {
            new(.026f, .026f, -.10f), new(-.071f, .023f, .06f), new(.073f, .022f, .11f)
        };

        readonly struct Joint
        {
            internal readonly Transform Node;
            internal readonly Vector3 Rest;
            readonly Quaternion rotation;

            internal Joint(Transform node)
            {
                Node = node;
                Rest = node.localPosition;
                rotation = node.localRotation;
            }

            internal void Pose(Vector3 offset, Vector3 euler)
            {
                Node.localPosition = Rest + offset;
                Node.localRotation = rotation * Quaternion.Euler(euler);
            }
        }

        readonly Transform yard, hen, feed, nest, beak;
        readonly Joint body, head, leftFoot, rightFoot, leftWing, rightWing, tail;
        readonly GameObject[] eggs;
        readonly HarborHenRoutine routine;
        readonly bool vibeGait = HarborGame.Arg("-harbor-hen-gait") == "vibe";
        bool raining, cared;
        float gaitWeight, idleClock, tuck, attentionYaw;

        internal Vector3 Access => Location + new Vector3(1.65f, 0, -.43f);
        internal Vector3 HenPosition => hen.position;
        internal Vector3 NestCenter => nest.position + Vector3.up * .074f;
        internal Vector3 ViewCenter => Location + new Vector3(.03f, .58f, .05f);
        internal float HeadAttention => attentionYaw;
        internal float PeckGap => Vector3.Distance(beak.position, yard.TransformPoint(routine.PeckTarget));
        internal Vector3 LeftFootPosition => leftFoot.Node.position;
        internal Vector3 RightFootPosition => rightFoot.Node.position;
        internal HarborHenRoutine Routine => routine;
        internal int VisibleEggs { get; private set; }
        internal bool FeedVisible => feed.gameObject.activeSelf;

        internal HarborChickenYard(HarborWorld world, Transform parent)
        {
            yard = new GameObject("小麦的鸡舍").transform;
            yard.SetParent(parent, false);
            yard.position = Location;
            var coop = world.Model("RanchCoop", Vector3.zero, parent: yard);
            feed = Part(coop, "CoopGrain");
            nest = Part(coop, "CoopNest");
            hen = world.Model("RanchHen", HarborHenRoutine.Perch, yaw: -37, parent: yard);
            body = new Joint(Part(hen, "HenBody"));
            head = new Joint(Part(hen, "HenHead"));
            beak = Part(hen, "HenBeakTip");
            leftFoot = new Joint(Part(hen, "HenLeftFoot"));
            rightFoot = new Joint(Part(hen, "HenRightFoot"));
            leftWing = new Joint(Part(hen, "HenLeftWing"));
            rightWing = new Joint(Part(hen, "HenRightWing"));
            tail = new Joint(Part(hen, "HenTail"));

            var catalog = RanchCatalog.Current;
            routine = new HarborHenRoutine(catalog.foragePoints);
            var trayPosition = yard.InverseTransformPoint(nest.position);
            eggs = new GameObject[catalog.nestCapacity];
            for (int i = 0; i < eggs.Length; i++)
                eggs[i] = world.Model(catalog.egg.produceModel, trayPosition + NestSlots[i], .87f,
                    yaw: i * 34, parent: yard).gameObject;

            AddRail(yard, "South rail", new(0, .27f, -1.08f), new(3.24f, .54f, .10f));
            AddRail(yard, "North rail", new(0, .27f, 1.15f), new(3.24f, .54f, .10f));
            AddRail(yard, "West rail", new(-1.57f, .27f, .036f), new(.10f, .54f, 2.27f));
            AddRail(yard, "East rail", new(1.57f, .27f, .036f), new(.10f, .54f, 2.27f));
        }

        static Transform Part(Transform parent, string name)
        {
            foreach (var node in parent.GetComponentsInChildren<Transform>(true))
                if (node.name == name) return node;
            throw new InvalidOperationException("Missing chicken yard model node " + name);
        }

        static void AddRail(Transform parent, string name, Vector3 center, Vector3 size)
        {
            var node = new GameObject(name, typeof(BoxCollider));
            node.transform.SetParent(parent, false);
            node.transform.localPosition = center;
            node.GetComponent<BoxCollider>().size = size;
        }

        internal bool CanReach(Vector3 position) =>
            position.x >= Access.x && (position - Access).sqrMagnitude < 1.4f * 1.4f;

        HenPlace Destination(bool roost)
        {
            if (roost) return HenPlace.Coop;
            if (raining) return HenPlace.Shelter;
            return cared ? HenPlace.Pasture : HenPlace.Perch;
        }

        internal void Refresh(FarmState farm)
        {
            raining = farm.IsRainy;
            cared = farm.HenCaredToday;
            routine.Choose(Destination(farm.HenShouldRoost));
            hen.localPosition = routine.Position;
            VisibleEggs = farm.NestEggs;
            for (int i = 0; i < eggs.Length; i++)
                eggs[i].SetActive(i < VisibleEggs);
            feed.gameObject.SetActive(raining && cared);
        }

        internal void Tick(float dt, bool roost, Vector3 player)
        {
            dt = Mathf.Min(dt, .05f);
            routine.Choose(Destination(roost));
            routine.Tick(dt);
            idleClock += dt;
            float speed = dt > .00001f ? routine.Travel / dt : 0f;
            gaitWeight = Mathf.MoveTowards(gaitWeight, Mathf.Clamp01(speed / .32f), dt * 7f);
            tuck = Mathf.MoveTowards(tuck, routine.Tucking ? 1f : 0f, dt * 5.8f);
            var left = FootSample(false);
            var right = FootSample(true);
            hen.SetLocalPositionAndRotation(routine.Position, Quaternion.LookRotation(-routine.Facing));

            float peck = routine.Peck(cared);
            var relative = HarborHenRoutine.Flat(yard.InverseTransformPoint(player) - routine.Position);
            float look = 0f;
            if (routine.AtStop && !roost && !raining && relative.sqrMagnitude < 1.38f * 1.38f)
                look = Mathf.Clamp(Vector3.SignedAngle(routine.Facing, relative, Vector3.up), -36f, 36f);
            attentionYaw = Mathf.MoveTowards(attentionYaw, look * (1f - peck), 125f * dt);

            float bounce = (left.Lift + right.Lift) * .24f * gaitWeight;
            float sway = (left.Forward - right.Forward) * 30f * gaitWeight;
            float breath = .007f * Mathf.Sin(idleClock * (routine.Roosted ? 2.3f : 4.2f));
            float chest = bounce + breath - .031f * peck - .054f * tuck;
            body.Pose(Vector3.up * chest, new Vector3(-8f * peck, 0, sway));
            PoseHead(chest, sway, peck);

            float wingLift = bounce * 440f + 9f * peck + 1.3f * Mathf.Sin(idleClock * 4.2f);
            PoseWing(leftWing, chest, wingLift);
            PoseWing(rightWing, chest, wingLift);
            tail.Pose(Vector3.up * chest, new Vector3(5f * peck + sway - 9f * tuck, 0, sway * .5f));
            PoseFoot(leftFoot, left);
            PoseFoot(rightFoot, right);
        }

        HenFootPose FootSample(bool right) => vibeGait ? VibeHenGait.Sample(routine.Walked, right)
            : SpecHenGait.Sample(routine.Walked, right);

        void PoseHead(float chest, float sway, float peck)
        {
            var parent = head.Node.parent;
            float reachDown = raining ? .078f : .140f;
            var offset = new Vector3(0, chest - reachDown * peck - .071f * tuck,
                -.028f * peck + .055f * tuck);
            head.Pose(parent.InverseTransformVector(hen.TransformVector(offset)), Vector3.zero);
            var attitude = Quaternion.Euler(-9f * tuck, attentionYaw, -sway * .4f);
            head.Node.rotation = (hen.rotation * attitude * Quaternion.Inverse(hen.rotation)) * head.Node.rotation;

            if (peck <= 0f) return;
            var target = yard.TransformPoint(routine.PeckTarget);
            var hinge = head.Node.position;
            var aim = Quaternion.FromToRotation(beak.position - hinge, target - hinge);
            head.Node.rotation = Quaternion.Slerp(Quaternion.identity, aim, peck) * head.Node.rotation;
            float contact = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(.65f, .96f, peck));
            head.Node.position += Vector3.ClampMagnitude(target - beak.position, .102f) * contact;
        }

        void PoseWing(Joint wing, float height, float lift)
        {
            var localSide = Mathf.Sign(hen.InverseTransformPoint(wing.Node.parent.TransformPoint(wing.Rest)).x);
            wing.Pose(Vector3.up * height, new Vector3(0, localSide * lift * .45f, localSide * (lift - 7f * tuck)));
        }

        void PoseFoot(Joint foot, HenFootPose sample)
        {
            var original = foot.Node.parent.TransformPoint(foot.Rest);
            var advance = -hen.forward * (sample.Forward * gaitWeight);
            var footInYard = yard.InverseTransformPoint(original + advance);
            var tread = HarborHenRoutine.FloorHeight(footInYard) - routine.Position.y;
            var raised = yard.up * (tread + sample.Lift * gaitWeight);
            var local = foot.Node.parent.InverseTransformVector(advance + raised);
            foot.Pose(local, new Vector3(sample.Pitch * gaitWeight, 0, 0));
        }
    }
}
