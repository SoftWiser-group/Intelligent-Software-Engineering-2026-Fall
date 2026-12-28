using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    public sealed class SoilReadStudy : MonoBehaviour
    {
        const int Measured = 12;
        const float Inset = .34f;
        static readonly string[] Labels = { "untilled", "dry", "wet" };
        static readonly double[] Linear = Enumerable.Range(0,256).Select(n =>
        {
            double s = n / 255.0;
            return s <= .04045 ? s / 12.92 : Math.Pow((s + .055) / 1.055, 2.4);
        }).ToArray();

        readonly MeshCollider[] surfaces = new MeshCollider[Measured];
        readonly StringBuilder samples = new("view,variant,frame,plot,state,screen_x,screen_y,pixels,L10,L50,L90\n");
        readonly StringBuilder metrics = new("view,variant,untilled_L,dry_L,wet_L,untilled_minus_dry_L,dry_minus_wet_L,dry_L90_minus_L10,wet_L90_minus_L10,gray_balanced_accuracy\n");
        readonly StringBuilder confusion = new("view,variant,actual,predicted,pixels\n");
        HarborGame game;
        string output;
        Mesh oldTurf, oldFurrows;
        RenderTexture target;
        Rect farmerOnScreen;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Launch()
        {
            if (HarborGame.Flag("-harbor-soil-study"))
                FindFirstObjectByType<HarborGame>().gameObject.AddComponent<SoilReadStudy>();
        }

        IEnumerator Start()
        {
            game = GetComponent<HarborGame>();
            game.enabled = false;
            Time.timeScale = 0;
            yield return null; // Allow URP to create its active pipeline.
            bool passed = false;
            string result;
            try
            {
                output = HarborGame.Arg("-harbor-stills") ?? Path.Combine(Application.temporaryCachePath, "soil-study");
                Directory.CreateDirectory(output);
                Prepare();
                bool near = StudyZoom("near", 100);
                bool far = StudyZoom("far", -100);
                File.WriteAllText(Path.Combine(output, "soil-samples.csv"), samples.ToString());
                File.WriteAllText(Path.Combine(output, "soil-metrics.csv"), metrics.ToString());
                File.WriteAllText(Path.Combine(output, "soil-confusion.csv"), confusion.ToString());
                passed = near && far;
                result = $"near={near} far={far} size={target.width}x{target.height} camera=GardenCamera stylized={HarborLighting.Stylized} GPU={SystemInfo.graphicsDeviceName}\n"
                    + "Per zoom: 12 inset plot ROIs, 4 independent plots per class, old and new in the same player frame. "
                    + "L* is from linear sRGB Y (D65). Accuracy is leave-one-plot-out, balanced across states. "
                    + "ROI PNG red channel=(zero-based plot+1)*16, green=(zero-based state+1)*64; black=outside. "
                    + "CSV screen coordinates start at bottom left.\n"
                    + "Gate at each zoom: both new adjacent median L* gaps >=12 and each increases by >=2; "
                    + "dry and wet within-plot median P90-P10 >=5 and each increases by >=3; grayscale accuracy >=0.95.\n";
            }
            catch (Exception ex)
            {
                result = ex.ToString();
                Debug.LogException(ex);
            }
            if (target) { target.Release(); Destroy(target); }
            if (oldTurf) Destroy(oldTurf);
            if (oldFurrows) Destroy(oldFurrows);
            if (!string.IsNullOrEmpty(output) && Directory.Exists(output))
                File.WriteAllText(Path.Combine(output, "soil-check.txt"), (passed ? "PASS\n" : "FAIL\n") + result);
            Debug.Log("HARBOR_SOIL_STUDY_" + (passed ? "PASS " : "FAIL ") + result);
            Application.Quit(passed ? 0 : 2);
        }

        static int ClassOf(int i) => (i % 4 + i / 4) % 3;

        void Prepare()
        {
            foreach (var canvas in FindObjectsByType<Canvas>(FindObjectsSortMode.None)) canvas.enabled = false;
            HarborLighting.Apply(true);
            game.Warp(new Vector3(4.85f, 0, -2.75f));
            game.World.Target(-1, false);
            for (int i = 0; i < game.State.plots.Length; i++)
            {
                var plot = game.State.plots[i];
                int state = ClassOf(i);
                plot.tilled = state != 0 || i >= Measured;
                plot.wet = state == 2;
                plot.crop = "";
                plot.nights = 0;
                plot.plantRegrowing = false;
                if (i < Measured)
                {
                    surfaces[i] = game.World.PlotSurface(i).gameObject.AddComponent<MeshCollider>();
                }
                else
                {
                    // Retain real crops as a visual reference behind the empty measured rows.
                    // Keep the original benchmark workload when new crops are added to the shop.
                    var crop = game.State.Definition(i % 2 == 0 ? "radish" : "pumpkin");
                    plot.crop = crop.id;
                    plot.nights = i < 14 ? 1 : crop.nights;
                }
            }
            game.World.Refresh(game.State);
            oldTurf = HarborWorld.MakeBed(false);
            oldFurrows = HarborWorld.MakeBed(true);
            target = new RenderTexture(Screen.width, Screen.height, 24, RenderTextureFormat.ARGB32,
                RenderTextureReadWrite.sRGB) { name = "Matched field renders" };
            if (!target.Create()) throw new InvalidOperationException("Field render target creation failed.");
        }

        sealed class PlotRead
        {
            public int index, state;
            public double[] pixels;
            public double Median => Quantile(pixels, .5);
            public double Spread => Quantile(pixels, .9) - Quantile(pixels, .1);
        }

        sealed class Score
        {
            public double turfGap, waterGap, drySpread, wetSpread, accuracy;
        }

        bool StudyZoom(string view, float zoom)
        {
            game.World.Zoom(zoom);
            game.World.Frame(game.Player.position, true);
            int frame = Time.frameCount;
            farmerOnScreen = ProjectFarmerBounds(game.World.View);
            // Same geometry, white vertices and material tints as the previous shipping build.
            for (int i = 0; i < game.State.plots.Length; i++)
            {
                var plot = game.State.plots[i];
                var surface = game.World.PlotSurface(i);
                surface.sharedMesh = plot.tilled ? oldFurrows : oldTurf;
                surface.GetComponent<MeshRenderer>().sharedMaterial = game.World.Tint(plot.wet ? "89664f" : plot.tilled ? "bd9469" : "bec18a");
            }
            var before = Capture(view, "before");
            game.World.Refresh(game.State);
            var after = Capture(view, "after");
            if (Time.frameCount != frame) throw new InvalidOperationException("The paired render crossed a frame boundary.");
            return after.turfGap >= 12 && after.waterGap >= 12 && after.turfGap >= before.turfGap + 2
                && after.waterGap >= before.waterGap + 2 && after.drySpread >= 5 && after.wetSpread >= 5
                && after.drySpread >= before.drySpread + 3 && after.wetSpread >= before.wetSpread + 3
                && after.accuracy >= .95;
        }

        Rect ProjectFarmerBounds(Camera camera)
        {
            var low = new Vector2(float.PositiveInfinity, float.PositiveInfinity);
            var high = new Vector2(float.NegativeInfinity, float.NegativeInfinity);
            foreach (var renderer in game.Player.GetComponentsInChildren<Renderer>())
            {
                if (!renderer.enabled) continue;
                var bounds = renderer.bounds;
                for (int corner = 0; corner < 8; corner++)
                {
                    Vector3 p = new((corner & 1) == 0 ? bounds.min.x : bounds.max.x,
                        (corner & 2) == 0 ? bounds.min.y : bounds.max.y,
                        (corner & 4) == 0 ? bounds.min.z : bounds.max.z);
                    Vector2 screen = camera.WorldToScreenPoint(p);
                    low = Vector2.Min(low, screen);
                    high = Vector2.Max(high, screen);
                }
            }
            return Rect.MinMaxRect(low.x, low.y, high.x, high.y);
        }

        Score Capture(string view, string variant)
        {
            var camera = game.World.View;
            var request = new UniversalRenderPipeline.SingleCameraRequest { destination = target };
            if (!RenderPipeline.SupportsRenderRequest(camera, request))
                throw new InvalidOperationException("URP cannot render a single camera on the current device.");
            for (int i = 0; i < Measured; i++) surfaces[i].sharedMesh = game.World.PlotSurface(i).sharedMesh;
            Physics.SyncTransforms();
            RenderPipeline.SubmitRenderRequest(camera, request);
            var texture = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            var previous = RenderTexture.active;
            try
            {
                RenderTexture.active = target;
                texture.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0, false);
                texture.Apply(false);
            }
            finally { RenderTexture.active = previous; }
            string prefix = Path.Combine(output, $"soil-{view}-{variant}");
            File.WriteAllBytes(prefix + ".png", texture.EncodeToPNG());
            var rgb = texture.GetPixels32();
            var mask = new Color32[rgb.Length];
            var observed = new PlotRead[Measured];
            for (int i = 0; i < Measured; i++) observed[i] = ReadPlot(i, camera, rgb, mask, view, variant);
            texture.SetPixels32(mask);
            texture.Apply(false);
            File.WriteAllBytes(prefix + "-roi.png", texture.EncodeToPNG());
            Destroy(texture);
            return Compare(view, variant, observed);
        }

        PlotRead ReadPlot(int index, Camera camera, Color32[] rgb, Color32[] mask, string view, string variant)
        {
            var collider = surfaces[index];
            var origin = collider.transform.TransformPoint(Vector3.up * .067f);
            var center = camera.WorldToScreenPoint(origin);
            float xmin = center.x, xmax = center.x, ymin = center.y, ymax = center.y;
            // Project a box surrounding the inset area at both base and ridge height.
            foreach (float x in new[]{-Inset, Inset})
            foreach (float y in new[]{.06f, .10f})
            foreach (float z in new[]{-Inset, Inset})
            {
                var point = camera.WorldToScreenPoint(collider.transform.TransformPoint(new Vector3(x, y, z)));
                xmin = Mathf.Min(xmin, point.x); xmax = Mathf.Max(xmax, point.x);
                ymin = Mathf.Min(ymin, point.y); ymax = Mathf.Max(ymax, point.y);
            }
            if (center.z <= 0 || xmin < 1 || xmax > target.width-1 || ymin < 1 || ymax > target.height-1)
                throw new InvalidOperationException("A measured plot is cropped: " + index);
            var values = new List<double>();
            int state = ClassOf(index);
            for (int y = Mathf.FloorToInt(ymin); y < Mathf.CeilToInt(ymax); y++)
            for (int x = Mathf.FloorToInt(xmin); x < Mathf.CeilToInt(xmax); x++)
            {
                var ray = camera.ScreenPointToRay(new Vector3(x + .5f, y + .5f, 0));
                if (!collider.Raycast(ray, out var hit, 100)) continue;
                var local = collider.transform.InverseTransformPoint(hit.point);
                if (Mathf.Abs(local.x) > Inset || Mathf.Abs(local.z) > Inset) continue;
                if (farmerOnScreen.Contains(new Vector2(x + .5f, y + .5f)))
                    throw new InvalidOperationException("Farmer overlaps the measured interior of plot " + index);
                int pixel = y * target.width + x;
                var c = rgb[pixel];
                double luminance = .2126 * Linear[c.r] + .7152 * Linear[c.g] + .0722 * Linear[c.b];
                values.Add(luminance > 216.0 / 24389 ? 116 * Math.Pow(luminance, 1.0/3) - 16 : (24389.0/27) * luminance);
                mask[pixel] = new Color32((byte)((index+1)*16), (byte)((state+1)*64), 0, 255);
            }
            if (values.Count < 64) throw new InvalidOperationException($"Too few plot pixels: {view} {index} {values.Count}.");
            var read = new PlotRead { index = index, state = state, pixels = values.OrderBy(v => v).ToArray() };
            samples.AppendLine(FormattableString.Invariant(
                $"{view},{variant},{Time.frameCount},{index},{Labels[state]},{center.x:F2},{center.y:F2},{values.Count},{Quantile(read.pixels,.1):F3},{read.Median:F3},{Quantile(read.pixels,.9):F3}"));
            return read;
        }

        static double Quantile(double[] sorted, double fraction)
        {
            double rank = (sorted.Length - 1) * fraction;
            int low = (int)rank, high = (int)Math.Ceiling(rank);
            return sorted[low] + (sorted[high] - sorted[low]) * (rank - low);
        }

        static double Median(IEnumerable<double> values) => Quantile(values.OrderBy(v => v).ToArray(), .5);

        Score Compare(string view, string variant, PlotRead[] plots)
        {
            var mid = new double[3];
            var spread = new double[3];
            int[,] predictions = new int[3,3];
            for (int i = 0; i < 3; i++)
            {
                var group = plots.Where(p => p.state == i);
                mid[i] = Median(group.Select(p => p.Median));
                spread[i] = Median(group.Select(p => p.Spread));
            }
            foreach (var held in plots)
            {
                var reference = new double[3];
                for (int i = 0; i < 3; i++)
                    reference[i] = Median(plots.Where(p => p != held && p.state == i).Select(p => p.Median));
                foreach (double pixel in held.pixels)
                {
                    int best = 0;
                    for (int i = 1; i < 3; i++)
                        if (Math.Abs(pixel-reference[i]) < Math.Abs(pixel-reference[best])) best = i;
                    predictions[held.state,best]++;
                }
            }
            double accuracy = 0;
            for (int i = 0; i < 3; i++)
            {
                int total = 0;
                for (int j = 0; j < 3; j++)
                {
                    total += predictions[i,j];
                    confusion.AppendLine($"{view},{variant},{Labels[i]},{Labels[j]},{predictions[i,j]}");
                }
                accuracy += (double)predictions[i,i] / total / 3;
            }
            var result = new Score { turfGap = mid[0]-mid[1], waterGap = mid[1]-mid[2],
                drySpread = spread[1], wetSpread = spread[2], accuracy = accuracy };
            metrics.AppendLine(FormattableString.Invariant(
                $"{view},{variant},{mid[0]:F3},{mid[1]:F3},{mid[2]:F3},{result.turfGap:F3},{result.waterGap:F3},{spread[1]:F3},{spread[2]:F3},{accuracy:F6}"));
            return result;
        }
    }
}
