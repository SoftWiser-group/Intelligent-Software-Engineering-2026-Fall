using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SproutHarbor
{
    internal sealed class HarborFishingView : IDisposable
    {
        readonly HarborWorld world;
        readonly Transform root, bobber, shadow;
        readonly LineRenderer line, pulse, wake;
        readonly Material marks;
        readonly Mesh bodyShadow;
        readonly Dictionary<FishingSpecies, Transform> catches = new();
        readonly Vector3[] thread = new Vector3[12];
        readonly Vector3[] circle = new Vector3[36];
        Transform raisedFish;

        internal Vector3 FloatPosition => bobber.position;
        internal bool ShowingFloat => bobber.gameObject.activeInHierarchy;
        internal bool ShowingCatch => raisedFish && raisedFish.gameObject.activeInHierarchy;

        internal HarborFishingView(HarborWorld world, Transform parent)
        {
            this.world = world;
            marks = Resources.Load<Material>("HarborArt/FishingMark");
            if (!marks) throw new InvalidOperationException("Missing fishing mark material.");

            root = new GameObject("Fishing view").transform;
            root.SetParent(parent, false);
            bobber = world.Model("FishingFloat", Vector3.zero, 1.13f, parent: root);
            line = CreateStroke("Fishing line", thread.Length, false);
            pulse = CreateStroke("Float ring", circle.Length, true);
            wake = CreateStroke("Float wake", circle.Length, true);

            var fish = new GameObject("Fish below the surface", typeof(MeshFilter), typeof(MeshRenderer));
            fish.transform.SetParent(root, false);
            shadow = fish.transform;
            bodyShadow = new Mesh { name = "Fish silhouette" };
            bodyShadow.vertices = new Vector3[]
            {
                new(0, 0, .19f), new(-.071f, 0, .062f), new(-.040f, 0, -.078f),
                new(-.057f, 0, -.19f), new(0, 0, -.145f), new(.057f, 0, -.19f),
                new(.040f, 0, -.078f), new(.071f, 0, .062f), new(0, 0, 0)
            };
            bodyShadow.triangles = new[] { 8,0,1, 8,1,2, 8,2,3, 8,3,4, 8,4,5, 8,5,6, 8,6,7, 8,7,0 };
            var edge = new Color32(14, 64, 76, 51);
            bodyShadow.colors32 = new[] { edge, edge, edge, edge, edge, edge, edge, edge, new Color32(15, 65, 77, 117) };
            fish.GetComponent<MeshFilter>().sharedMesh = bodyShadow;
            var renderer = fish.GetComponent<MeshRenderer>();
            renderer.sharedMaterial = marks;
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            renderer.receiveShadows = false;
            Hide();
        }

        LineRenderer CreateStroke(string name, int count, bool loop)
        {
            var node = new GameObject(name, typeof(LineRenderer));
            node.transform.SetParent(root, false);
            var result = node.GetComponent<LineRenderer>();
            result.sharedMaterial = marks;
            result.shadowCastingMode = ShadowCastingMode.Off;
            result.receiveShadows = false;
            result.positionCount = count;
            result.loop = loop;
            result.useWorldSpace = true;
            result.textureMode = LineTextureMode.Stretch;
            result.enabled = false;
            return result;
        }

        void Ring(LineRenderer stroke, Vector3 centre, float age, float duration, float size, Color tint)
        {
            stroke.enabled = age >= 0 && age < duration;
            if (!stroke.enabled) return;
            float t = age / duration;
            float radius = Mathf.Lerp(.10f, size, 1f - (1f - t) * (1f - t));
            float fade = 1f - Mathf.SmoothStep(0, 1, t);
            tint.a *= fade;
            stroke.startColor = stroke.endColor = tint;
            stroke.widthMultiplier = .033f * (.67f + .33f * fade);
            for (int i = 0; i < circle.Length; i++)
            {
                float a = i * (2f * Mathf.PI / circle.Length);
                circle[i] = centre + new Vector3(Mathf.Cos(a), 0, .85f * Mathf.Sin(a)) * radius;
            }
            stroke.SetPositions(circle);
        }

        void Thread(Vector3 tip, Vector3 end, float slack)
        {
            line.enabled = true;
            line.widthMultiplier = .020f;
            line.startColor = new(.53f, .34f, .22f, .87f);
            line.endColor = new(.92f, .86f, .69f, .86f);
            for (int i = 0; i < thread.Length; i++)
            {
                float t = i / (thread.Length - 1f);
                thread[i] = Vector3.Lerp(tip, end, t) - Vector3.up * (4f * t * (1f - t) * slack);
            }
            line.SetPositions(thread);
        }

        internal void Draw(FishingCast cast, Vector3 tip, Vector3 hand, Vector3 facing)
        {
            root.gameObject.SetActive(true);
            Vector3 water = cast.Spot.FloatPoint(world.Bank.WaterHeight);
            Vector3 surface = water + Vector3.up * .022f;
            bool casting = cast.Phase == FishingPhase.Casting;
            bool reeling = cast.Phase == FishingPhase.Reeling;
            bool bite = cast.Phase == FishingPhase.Bite;
            float swim = Mathf.Clamp01(cast.WaterAge / cast.Cadence.BiteAt);
            float nibble = cast.LatestTapAge < .14f ? Mathf.Sin(Mathf.PI * cast.LatestTapAge / .14f) : 0f;
            Vector3 along = (water - cast.Spot.StandingPoint);
            along.y = 0;
            along.Normalize();
            Vector3 side = Vector3.Cross(Vector3.up, along);
            bool incoming = cast.Phase == FishingPhase.Waiting && swim > .12f;
            shadow.gameObject.SetActive(incoming);
            if (incoming)
            {
                shadow.SetPositionAndRotation(surface - Vector3.up * .014f +
                    along * Mathf.Lerp(.92f, .23f, swim) + side * (.21f * Mathf.Sin(swim * 5f)),
                    Quaternion.LookRotation(-along + side * .26f));
            }

            bool flying = cast.Flight > 0;
            bobber.gameObject.SetActive(!reeling && (!casting || flying));
            if (casting)
            {
                pulse.enabled = wake.enabled = false;
                if (!flying) { line.enabled = false; return; }
                float t = cast.Flight;
                bobber.position = Vector3.Lerp(tip, water, t) + Vector3.up * (2.4f * t * (1f - t));
                bobber.rotation = Quaternion.Euler(36f * Mathf.Sin(t * Mathf.PI), 0, -29f);
                Thread(tip, bobber.position, .05f);
                return;
            }

            if (reeling)
            {
                LiftCatch(cast, tip, hand, facing, water);
                Ring(pulse, surface, cast.ReelProgress * FishingCast.ReelSeconds, .52f, .62f, new(.84f, .98f, .89f, .90f));
                wake.enabled = false;
                return;
            }

            if (bite)
            {
                float dunk = Mathf.SmoothStep(0, 1, cast.BiteAge / .12f);
                bobber.position = water - Vector3.up * (.24f * dunk);
                bobber.rotation = Quaternion.Euler(12, 0, 22);
                Ring(pulse, surface, cast.BiteAge, .86f, .72f, new(.94f, 1f, .86f, .97f));
                Ring(wake, surface, cast.BiteAge - .11f, .84f, .94f, new(.68f, .94f, .89f, .74f));
            }
            else
            {
                float bob = .015f * Mathf.Sin(cast.WaterAge * 8.0f) - .045f * nibble;
                bobber.position = water + side * (.032f * Mathf.Sin(cast.WaterAge * 2.6f)) + Vector3.up * bob;
                bobber.rotation = Quaternion.Euler(4f * Mathf.Sin(cast.WaterAge * 3f), 0, -10f * nibble);
                if (cast.WaterAge < .51f)
                {
                    Ring(pulse, surface, cast.WaterAge, .51f, .46f, new(.90f, .97f, .88f, .85f));
                    Ring(wake, surface, cast.WaterAge - .08f, .43f, .61f, new(.70f, .92f, .88f, .58f));
                }
                else
                {
                    Ring(pulse, surface, cast.LatestTapAge, .15f, .23f, new(.80f, .94f, .86f, .58f));
                    wake.enabled = false;
                }
            }
            Thread(tip, bobber.position + Vector3.up * .081f, bite ? 0 : .16f);
        }

        void LiftCatch(FishingCast cast, Vector3 tip, Vector3 hand, Vector3 facing, Vector3 water)
        {
            if (!raisedFish)
            {
                if (!catches.TryGetValue(cast.Fish, out raisedFish))
                {
                    raisedFish = world.Model(cast.Fish.produceModel, Vector3.zero, parent: root);
                    catches.Add(cast.Fish, raisedFish);
                }
                raisedFish.gameObject.SetActive(true);
            }
            float progress = cast.ReelProgress;
            float t = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(0, .52f, progress));
            Vector3 right = Vector3.Cross(Vector3.up, facing);
            Vector3 hold = hand + facing * .23f + right * .14f + Vector3.up * .26f;
            raisedFish.position = Vector3.Lerp(water - Vector3.up * .08f, hold, t) +
                Vector3.up * (2.6f * t * (1f - t));
            float wag = 14f * Mathf.Sin(progress * 38f) * (1f - progress);
            var hooked = Quaternion.LookRotation(facing) * Quaternion.Euler(-65f, 0, 0);
            var held = Quaternion.LookRotation(world.View.transform.right) * Quaternion.Euler(-12f, 0, -16f);
            raisedFish.rotation = Quaternion.Slerp(hooked, held, t) * Quaternion.Euler(0, wag, 0);
            if (progress < .50f) Thread(tip, raisedFish.position + Vector3.up * .11f, 0);
            else line.enabled = false;
        }

        internal void Hide()
        {
            if (raisedFish) raisedFish.gameObject.SetActive(false);
            raisedFish = null;
            root.gameObject.SetActive(false);
        }

        public void Dispose()
        {
            UnityEngine.Object.Destroy(bodyShadow);
            if (root) UnityEngine.Object.Destroy(root.gameObject);
        }
    }
}
