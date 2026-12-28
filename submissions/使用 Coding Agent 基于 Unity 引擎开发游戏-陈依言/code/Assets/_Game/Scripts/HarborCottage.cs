using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    internal sealed class HarborCottage
    {
        [Serializable]
        internal sealed class Layout
        {
            public string model, welcomeItem;
            public Vector2 min, max, door, entry, bed;
            public Fixture[] fixtures;
            public Lamp lamp;
            public HarborWindowLight.Layout window;
        }

        [Serializable]
        internal sealed class Fixture
        {
            public string id;
            public Vector2 center, size;
            public float height;
        }

        [Serializable]
        internal sealed class Lamp
        {
            public Vector3 position;
            public float range, intensity;
        }

        const float FarmerRadius = HarborGame.FarmerRadius;
        static readonly Vector3 RoomOrigin = new(76f, 0, -76f);
        static readonly Vector3 CameraOffset = new Vector3(.38f, .87f, -1f).normalized * 14f;
        static readonly Quaternion CameraRotation = Quaternion.LookRotation(-CameraOffset);
        static readonly Color DayBackdrop = new(.42f, .48f, .44f);
        static readonly Color NightBackdrop = new(.19f, .24f, .25f);
        readonly Layout layout;
        readonly Camera view;
        readonly List<Rect> fixtures = new();
        readonly List<Rect> occupied = new();
        readonly CottageAccessVibe vibe = new();
        readonly CottageAccessSpec spec = new();
        float exteriorFarClip;
        float zoom = 3.54f;

        internal Transform Root { get; }
        internal HarborWindowLight WindowLight { get; }
        internal Rect Floor { get; }
        internal bool Active => Root.gameObject.activeSelf;
        internal string WelcomeItem => layout.welcomeItem;
        internal Vector3 Entry => ToWorld(layout.entry);
        internal Vector3 Door => ToWorld(layout.door);
        internal Vector3 Bed => ToWorld(layout.bed);

        internal HarborCottage(HarborWorld world, Transform parent)
        {
            var data = Resources.Load<TextAsset>("CottageLayout");
            if (!data) throw new InvalidOperationException("Missing CottageLayout");
            layout = JsonUtility.FromJson<Layout>(data.text);
            view = world.View;
            var room = new GameObject("Riverside cottage interior");
            Root = room.transform;
            Root.SetParent(parent, false);
            Root.position = RoomOrigin;
            Floor = Rect.MinMaxRect(layout.min.x, layout.min.y, layout.max.x, layout.max.y);
            var shell = world.Model(layout.model, Vector3.zero, parent: Root);
            WindowLight = view.gameObject.AddComponent<HarborWindowLight>();
            WindowLight.Bind(layout.window, RoomOrigin, Floor);
            AddCollider("Plank floor", Floor, .24f, -.12f);

            foreach (var fixture in layout.fixtures)
            {
                var footprint = new Rect(fixture.center - fixture.size * .5f, fixture.size);
                fixtures.Add(footprint);
                AddCollider(fixture.id, footprint, fixture.height, fixture.height * .5f);
                WindowLight.AddBlocker(footprint, fixture.height);
            }
            occupied.AddRange(fixtures);
            WindowLight.SaveStaticBlockers();

            var emitter = new GameObject("Cottage lantern").transform;
            emitter.SetParent(Root, false);
            emitter.localPosition = layout.lamp.position + Vector3.up * .20f;
            world.PracticalLights.AddGardenLamp(emitter, new GardenFurniture.Lamp
            {
                range = layout.lamp.range,
                intensity = layout.lamp.intensity
            });
            world.NightGlow.Register(shell);
            room.SetActive(false);
        }

        void AddCollider(string name, Rect footprint, float height, float y)
        {
            var node = new GameObject(name + " collision");
            node.transform.SetParent(Root, false);
            var box = node.AddComponent<BoxCollider>();
            box.center = new Vector3(footprint.center.x, y, footprint.center.y);
            box.size = new Vector3(footprint.width, height, footprint.height);
        }

        internal void SetActive(bool active)
        {
            if (active == Active) return;
            if (active)
            {
                exteriorFarClip = view.farClipPlane;
                view.farClipPlane = 32f;
            }
            else
            {
                view.farClipPlane = exteriorFarClip;
                view.backgroundColor = HarborSceneLooks.OutdoorSky;
            }
            HarborSceneLooks.SetCottageInterior(active);
            WindowLight.Indoors = active;
            Root.gameObject.SetActive(active);
            Physics.SyncTransforms();
        }

        internal void Zoom(float delta) => zoom = Mathf.Clamp(zoom - delta * .30f, 2.37f, 3.77f);

        internal void Frame(bool snap, Vector3? subject, float sideZoom)
        {
            float wholeRoom = zoom * Mathf.Max(1f, 1.60f / view.aspect);
            float size = subject.HasValue ? Mathf.Min(wholeRoom, sideZoom) : wholeRoom;
            var center = subject.HasValue
                ? subject.Value - (CameraRotation * Vector3.right) * (size * .63f)
                : ToWorld(new Vector3(0, .94f, .36f));
            float blend = snap ? 1f : 1f - Mathf.Exp(-9f * Time.deltaTime);
            view.orthographicSize = Mathf.Lerp(view.orthographicSize, size, blend);
            view.backgroundColor = Color.Lerp(DayBackdrop, NightBackdrop, HarborSceneLooks.NightAmount);
            view.transform.SetPositionAndRotation(
                Vector3.Lerp(view.transform.position, center + CameraOffset, blend), CameraRotation);
        }

        internal Vector3 ToWorld(Vector2 p) => ToWorld(new Vector3(p.x, 0, p.y));
        internal Vector3 ToWorld(Vector3 p) => Root.position + p;
        internal Vector3 ToLocal(Vector3 p) => p - Root.position;

        internal Vector3 Clamp(Vector3 p)
        {
            var local = ToLocal(p);
            p.x = Root.position.x + Mathf.Clamp(local.x, Floor.xMin + FarmerRadius, Floor.xMax - FarmerRadius);
            p.z = Root.position.z + Mathf.Clamp(local.z, Floor.yMin + FarmerRadius, Floor.yMax - FarmerRadius);
            return p;
        }

        internal Vector3 SafeArrival(Vector3 local)
        {
            if (!float.IsFinite(local.x) || !float.IsFinite(local.z)) return Entry;
            var world = Clamp(ToWorld(local));
            var clamped = ToLocal(world);
            var p = new Vector2(clamped.x, clamped.z);
            foreach (var box in occupied)
            {
                var nearest = new Vector2(Mathf.Clamp(p.x, box.xMin, box.xMax), Mathf.Clamp(p.y, box.yMin, box.yMax));
                if ((p - nearest).sqrMagnitude < FarmerRadius * FarmerRadius) return Entry;
            }
            return world;
        }

        internal void RefreshFurniture(IReadOnlyList<GardenItem> items)
        {
            occupied.Clear();
            occupied.AddRange(fixtures);
            WindowLight.ResetFurniture();
            foreach (var item in items)
            {
                if (!item.placed || !item.indoor || item.Definition is not { } definition) continue;
                var footprint = Footprint(definition, item.position, item.turn);
                occupied.Add(footprint);
                WindowLight.AddBlocker(footprint, definition.height);
            }
        }

        internal bool CanPlace(GardenFurniture definition, Vector3 point, int turn, bool useVibe)
        {
            var box = Footprint(definition, ToLocal(point), turn);
            if (!FitsFloor(box) || !HarborWorld.FurnitureClear(definition, point, turn)) return false;

            return useVibe
                ? vibe.Allows(Floor, layout.entry, layout.bed, occupied, box, FarmerRadius)
                : spec.Allows(Floor, layout.entry, layout.bed, occupied, box, FarmerRadius);
        }

        internal bool FitsFloor(GardenItem item, GardenFurniture definition) =>
            FitsFloor(Footprint(definition, item.position, item.turn));

        bool FitsFloor(Rect box) => box.xMin >= Floor.xMin && box.xMax <= Floor.xMax &&
            box.yMin >= Floor.yMin && box.yMax <= Floor.yMax;

        static Rect Footprint(GardenFurniture definition, Vector3 local, int turn)
        {
            var size = definition.footprint;
            if ((turn & 1) != 0) size = new Vector2(size.y, size.x);
            return new Rect(new Vector2(local.x, local.z) - size * .5f, size);
        }
    }
}
