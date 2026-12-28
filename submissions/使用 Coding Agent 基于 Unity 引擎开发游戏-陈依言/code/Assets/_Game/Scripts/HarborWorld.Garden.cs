using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SproutHarbor
{
    public sealed partial class HarborWorld
    {
        readonly Dictionary<GardenItem, (Transform body, HarborSeasonalPlant plant, Light lamp)> gardenViews = new();
        readonly HashSet<GardenItem> placedGarden = new();
        readonly List<GardenItem> packedGarden = new();
        static Mesh gardenCorners;

        internal void RefreshGarden(FarmState state)
        {
            placedGarden.Clear();
            foreach (var item in state.Garden)
            {
                if (!item.placed || item.Definition is not { } definition) continue;
                if (item.indoor && !Cottage.FitsFloor(item, definition)) state.PackGarden(item);
                else placedGarden.Add(item);
            }

            packedGarden.Clear();
            foreach (var (item, view) in gardenViews)
            {
                if (placedGarden.Contains(item)) continue;
                if (view.lamp) NightGlow.Unregister(view.body);
                PracticalLights.RemoveGardenLamp(view.lamp);
                view.body.gameObject.SetActive(false);
                Object.Destroy(view.body.gameObject);
                packedGarden.Add(item);
            }
            foreach (var item in packedGarden) gardenViews.Remove(item);
            bool collidersChanged = packedGarden.Count > 0;
            foreach (var item in state.Garden)
            {
                if (!placedGarden.Contains(item)) continue;
                if (!gardenViews.TryGetValue(item, out var view))
                {
                    var definition = item.Definition;
                    var body = CreateGardenModel(definition, item.position, state.day, out var plant,
                        item.indoor ? Cottage.Root : null);
                    var collider = body.gameObject.AddComponent<BoxCollider>();
                    collider.center = definition.ColliderCenter;
                    collider.size = definition.ColliderSize;
                    var lamp = PracticalLights.AddGardenLamp(body, definition.lamp);
                    if (lamp) NightGlow.Register(body);
                    gardenViews.Add(item, (body, plant, lamp));
                    body.rotation = item.Rotation;
                    collidersChanged = true;
                }
            }
            Cottage.RefreshFurniture(state.Garden);
            if (collidersChanged) Physics.SyncTransforms();
        }

        internal Transform GardenModel(GardenItem item) =>
            item != null && gardenViews.TryGetValue(item, out var view) ? view.body : null;

        internal HarborSeasonalPlant GardenPlant(GardenItem item) =>
            item != null && gardenViews.TryGetValue(item, out var view) ? view.plant : null;

        Transform CreateGardenModel(GardenFurniture definition, Vector3 point, int day, out HarborSeasonalPlant plant,
            Transform parent = null)
        {
            var body = Model(definition.model, point, parent: parent);
            if (definition.windFish != null && !string.IsNullOrEmpty(definition.windFish.bodyModel))
                BuildWindFish(body, definition.windFish);
            plant = null;
            var flower = definition.plant;
            if (flower != null && !string.IsNullOrEmpty(flower.model))
            {
                plant = new HarborSeasonalPlant(Model(flower.model, Vector3.up * flower.height, flower.scale, flower.angle, body));
                plant.Apply(FarmCalendar.On(day).FlowerPhase);
            }
            return body;
        }

        internal (Transform body, MeshRenderer frame) CreateGardenPreview(GardenFurniture definition, Vector3 point, int day)
        {
            var body = CreateGardenModel(definition, point, day, out _);
            foreach (var mesh in body.GetComponentsInChildren<MeshRenderer>(true))
                mesh.shadowCastingMode = ShadowCastingMode.Off;

            var outline = new GameObject("Garden footprint", typeof(MeshFilter), typeof(MeshRenderer));
            outline.transform.SetParent(body, false);
            outline.transform.localPosition = Vector3.up * .043f;
            outline.transform.localScale = new Vector3(definition.footprint.x + .10f, 1, definition.footprint.y + .10f);
            if (!gardenCorners) gardenCorners = MakeGardenCorners();
            outline.GetComponent<MeshFilter>().sharedMesh = gardenCorners;
            var frame = outline.GetComponent<MeshRenderer>();
            frame.shadowCastingMode = ShadowCastingMode.Off;
            frame.receiveShadows = false;
            return (body, frame);
        }

        static Mesh MakeGardenCorners()
        {
            var vertices = new List<Vector3>(32);
            var triangles = new List<int>(48);
            void Rail(float x0, float z0, float x1, float z1)
            {
                int i = vertices.Count;
                vertices.Add(new Vector3(Mathf.Min(x0, x1), 0, Mathf.Min(z0, z1)));
                vertices.Add(new Vector3(Mathf.Min(x0, x1), 0, Mathf.Max(z0, z1)));
                vertices.Add(new Vector3(Mathf.Max(x0, x1), 0, Mathf.Max(z0, z1)));
                vertices.Add(new Vector3(Mathf.Max(x0, x1), 0, Mathf.Min(z0, z1)));
                triangles.Add(i); triangles.Add(i + 1); triangles.Add(i + 2);
                triangles.Add(i); triangles.Add(i + 2); triangles.Add(i + 3);
            }

            for (int x = -1; x <= 1; x += 2)
            for (int z = -1; z <= 1; z += 2)
            {
                Rail(x * .50f, z * .50f, x * .28f, z * .445f);
                Rail(x * .50f, z * .445f, x * .445f, z * .28f);
            }

            var mesh = new Mesh { name = "Courtyard placement corners" };
            mesh.SetVertices(vertices);
            mesh.SetTriangles(triangles, 0);
            mesh.RecalculateNormals();
            return mesh;
        }

        internal bool CanPlaceGarden(GardenFurniture definition, Vector3 point, int turn)
        {
            var half = definition.footprint * .5f;
            if ((turn & 1) != 0) half = new Vector2(half.y, half.x);
            return GardenCatalog.Current.Allows(point, half) && FurnitureClear(definition, point, turn);
        }

        internal static bool FurnitureClear(GardenFurniture definition, Vector3 point, int turn) =>
            !Physics.CheckBox(point + definition.ColliderCenter, definition.ColliderSize * .5f,
                Quaternion.Euler(0, turn * 90, 0), Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore);
    }
}
