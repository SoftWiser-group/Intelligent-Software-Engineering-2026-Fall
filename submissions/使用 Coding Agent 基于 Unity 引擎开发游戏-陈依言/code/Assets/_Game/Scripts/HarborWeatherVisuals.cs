using System;
using UnityEngine;
using UnityEngine.Rendering;

namespace SproutHarbor
{
    // One stationary ribbon mesh covers the playable island. Its vertex shader advances
    // the drops, so running the farm never moves individual transforms or updates a buffer.
    [RequireComponent(typeof(MeshFilter), typeof(MeshRenderer))]
    internal sealed class HarborWeatherVisuals : MonoBehaviour
    {
        const int Columns = 52, Rows = 46;
        // Every other rain attribute is unchanged. Negative motion.w values below -1
        // identify a paired bead/impact, outside the range of ordinary landing heights.
        static readonly int[] TileChannels = {0, 2, 3, 5, 7};
        static readonly int[] CanvasScallops = {0, 4, 6, 8};
        static readonly int Runoff = Shader.PropertyToID("_EaveRunoff");
        static readonly int AwningUp = Shader.PropertyToID("_AwningUp");
        MeshRenderer rain;
        Mesh ribbons;
        Material drops;
        Bounds cottageRoof, stallRoof;
        Matrix4x4 cottagePose, stallPose;
        bool roofRaised;

        public bool RunoffEnabled { get; private set; } = true;
        public int RunoffCount => Visible && RunoffEnabled
            ? 2 * TileChannels.Length + (roofRaised ? CanvasScallops.Length : 0) : 0;

        public bool Visible => rain && rain.enabled && gameObject.activeInHierarchy;
        public int StreakCount => ribbons ? Rows * Columns : 0;

        public static HarborWeatherVisuals Create(Transform parent, Renderer cottage, Renderer awning)
        {
            var node = new GameObject("Spring rain");
            node.transform.SetParent(parent, false);
            var weather = node.AddComponent<HarborWeatherVisuals>();
            weather.cottageRoof = cottage.bounds;
            weather.stallRoof = awning.bounds;
            weather.cottagePose = ModelPose(parent, cottage);
            weather.stallPose = ModelPose(parent, awning);
            weather.rain = node.GetComponent<MeshRenderer>();
            weather.rain.enabled = false;
            weather.rain.shadowCastingMode = ShadowCastingMode.Off;
            weather.rain.receiveShadows = false;
            weather.rain.lightProbeUsage = LightProbeUsage.Off;
            weather.rain.reflectionProbeUsage = ReflectionProbeUsage.Off;
            weather.rain.motionVectorGenerationMode = MotionVectorGenerationMode.ForceNoMotion;
            return weather;
        }

        static Matrix4x4 ModelPose(Transform scenery, Renderer part)
        {
            // HarborWorld places each FBX inside a model-space wrapper; skip FBX conversion nodes.
            var model = part.transform;
            while (model.parent && model.parent != scenery) model = model.parent;
            return scenery.worldToLocalMatrix * model.localToWorldMatrix;
        }

        public void SetRunoff(bool enabled)
        {
            RunoffEnabled = enabled;
            if (drops) drops.SetFloat(Runoff, enabled ? 1 : 0);
        }

        public void SetWeather(bool raining, bool awningUp)
        {
            if (raining && !ribbons)
            {
                var shader = Resources.Load<Shader>("HarborArt/SpringRain");
                if (!shader) throw new InvalidOperationException("Missing spring rain shader");
                drops = new Material(shader) {name = "Spring shower"};
                drops.SetFloat(Runoff, RunoffEnabled ? 1 : 0);
                ribbons = MakeRibbons();
                GetComponent<MeshFilter>().sharedMesh = ribbons;
                rain.sharedMaterial = drops;
            }
            if (raining && roofRaised != awningUp)
            {
                roofRaised = awningUp;
                drops.SetFloat(AwningUp, awningUp ? 1 : 0);
            }
            rain.enabled = raining;
        }

        Mesh MakeRibbons()
        {
            const int showers = Columns * Rows;
            int count = showers + 2 * (2 * TileChannels.Length + CanvasScallops.Length);
            var landings = new Vector3[count * 4];
            var corners = new Vector2[count * 4];
            var motion = new Vector4[count * 4];
            var indices = new int[count * 6];
            var random = new System.Random(5917);
            float Next() => (float)random.NextDouble();

            void Quad(int quad, Vector3 origin, Vector4 seed)
            {
                int first = quad * 4;
                for (int j = 0; j < 4; j++)
                {
                    landings[first + j] = origin;
                    corners[first + j] = new Vector2(j == 1 || j == 2 ? 1 : -1, j >= 2 ? 1 : 0);
                    motion[first + j] = seed;
                }
                int t = quad * 6;
                indices[t] = first; indices[t + 1] = first + 1; indices[t + 2] = first + 2;
                indices[t + 3] = first; indices[t + 4] = first + 2; indices[t + 5] = first + 3;
            }

            for (int drop = 0; drop < showers; drop++)
            {
                // Stratification avoids large empty holes. Independent phase, speed and
                // drift keep neighbouring columns from reading as synchronized stripes.
                float x = drop % Columns + Next() - Columns * .5f;
                float z = drop / Columns + Next() - Rows * .5f;
                float bottom = OverRoof(cottageRoof, x, z) ? cottageRoof.max.y : -.39f;
                float awningHeight = OverRoof(stallRoof, x, z) ? stallRoof.max.y : bottom;
                Vector4 seed = new(Next(), .70f + Next() * .39f, .16f + Next() * .17f, awningHeight);
                Quad(drop, new Vector3(x, bottom, z), seed);
            }

            int next = showers;
            void Eave(Vector3 outlet, bool canvas)
            {
                // The drop and its landing share a phase, cadence and side drift.
                var seed = new Vector4(Next(), Mathf.Lerp(.67f, .84f, Next()), Next(), canvas ? -4 : -2);
                Quad(next++, outlet, seed);
                seed.w -= 1;
                Quad(next++, outlet, seed);
            }
            // model_cottage_detail.py: two 2.12 m half-spans; the lowest tile course
            // is offset half a tile. Water leaves the end of each selected tile joint.
            for (int side = -1; side <= 1; side += 2)
                foreach (int channel in TileChannels)
                {
                    float z = -1.81f + (channel + .5f) * (3.62f / 8);
                    Eave(cottagePose.MultiplyPoint3x4(new Vector3(side * 2.145f, 2.005f, side * z)), false);
                }
            // model_market_canopy.py: one low tip per stripe on the canvas front.
            // Avoid the two left-centre tips directly over the seller and her rain hat.
            foreach (int scallop in CanvasScallops)
            {
                float x = -1.45f + (scallop + .5f) * (2.90f / 9);
                Eave(stallPose.MultiplyPoint3x4(new Vector3(x, 2.162f, -.923f)), true);
            }
            var mesh = new Mesh { name = "Spring shower ribbons", vertices = landings, uv = corners };
            mesh.SetUVs(1, motion);
            mesh.triangles = indices;
            // The renderer culls before the GPU lifts ribbons from their landing positions.
            mesh.bounds = new Bounds(new Vector3(0, 4, 0), new Vector3(Columns + 4, 11, Rows + 3));
            mesh.UploadMeshData(true);
            return mesh;
        }

        static bool OverRoof(Bounds b, float x, float z) =>
            x >= b.min.x && x <= b.max.x && z >= b.min.z && z <= b.max.z;

        void OnDestroy()
        {
            if (ribbons) Destroy(ribbons);
            if (drops) Destroy(drops);
        }
    }
}
