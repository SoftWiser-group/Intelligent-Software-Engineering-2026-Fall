using System;
using System.Collections;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    public sealed class FruitVisibilityStudy : MonoBehaviour
    {
        const string TreeId = "west-path";
        const int Slots = 3, DetailMode = 2, StudyLayer = 30, Delta = 12;
        const float Clock = 2.25f;
        static readonly string[] Modes = { "original", "spec", "painted" };
        readonly StringBuilder views = new("view,style,pose,set_count,raw_compact_blobs,visible_fruit,orange_pixels,zero_repeat_changed_pixels,pass\n");
        readonly StringBuilder blobs = new("view,style,pose,component,orange_pixels,left_px,top_px,width_px,height_px,center_x_px,center_y_px,compact,unique_slot,reference_overlap_px\n");
        readonly StringBuilder cover = new("view,style,slot,center_x_px,center_y_px,isolated_orange_px,visible_surface_px,occlusion_percent,visible_orange_px,proxy_mismatch_px,pass\n");
        readonly StringBuilder cameras = new("view,style,width,height,player_x,player_z,camera_x,camera_y,camera_z,ortho_size,sun_x,sun_y,sun_z,wind_seconds\n");
        readonly string[] reports = { "fruit-views.csv", "fruit-components.csv", "fruit-occlusion.csv", "fruit-camera.csv" };
        HarborGame game;
        Camera eye;
        HarborOrchard orchard;
        RenderTexture target;
        Texture2D readback;
        int[] queue;
        string folder;
        bool passed = true;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Launch()
        {
            if (HarborGame.Flag("-harbor-fruit-study"))
                FindFirstObjectByType<HarborGame>().gameObject.AddComponent<FruitVisibilityStudy>();
        }

        IEnumerator Start()
        {
            game = GetComponent<HarborGame>();
            game.enabled = false;
            Time.timeScale = 0;
            yield return null;
            string error = "";
            try
            {
                folder = HarborGame.Arg("-harbor-stills") ?? Path.Combine(Application.temporaryCachePath, "harbor-fruit-study");
                Directory.CreateDirectory(folder);
                Prepare();
                foreach (string view in new[] { "farm", "close" })
                {
                    SetCamera(view);
                    for (int mode = 0; mode < Modes.Length; mode++) Measure(view, mode);
                }
            }
            catch (Exception ex)
            {
                passed = false;
                error = ex.ToString();
                Debug.LogException(ex);
            }
            if (readback) Destroy(readback);
            if (target) { target.Release(); Destroy(target); }
            string status = passed ? "PASS" : "FAIL";
            if (Directory.Exists(folder))
            {
                var tables = new[] { views, blobs, cover, cameras };
                for (int i = 0; i < reports.Length; i++)
                    File.WriteAllText(Path.Combine(folder, reports[i]), tables[i].ToString());
                File.WriteAllText(Path.Combine(folder, "fruit-check.txt"), status + "\n" + error +
                    "\nTree west-path. Farm uses the player's default orthographic camera at picking distance. Close uses the same camera rotation and sunlight, reframed on this tree. Screen-space HUD is excluded. PNG and CSV coordinates start at the top left.\n" +
                    "Count images directly set the same orchard visual state used by gameplay. Pairs render synchronously at wind/water time 2.25 s. The 0-to-N image keeps changed orange pixels, where max RGB delta >=12, R>=90, R-G>=28, 100R>=150G, 100G>=158B and 100(R-B)>=58R in 8-bit sRGB.\n" +
                    "8-connected patches qualify at >=16 pixels, both dimensions >=4 px, aspect <=2.5 and area >=40% of their box. All components >=16 px are reported. A compact patch must have actual changed orange pixels. Assign it to a fruit only if it intersects exactly one independently rendered skin reference. Multiple patches for that fruit are counted together only when the extra islands lie entirely inside its skin reference. Ambiguous/unassigned patches are kept as extra observed objects. Each expected fruit must have a separate compact patch. Zero is independently compared to the same shot with the subject mesh casting shadows only, to detect permanent orange fruit. After zero must also reproduce the pre-fruit frame at delta 12.\n" +
                    "For occlusion, each FBX fruit is rendered alone on black in its original position. Its isolated orange skin defines a 2-D reference. In the populated scene, blackening only that fruit gives its visible surface within that reference. Occlusion = 100*(1-visible/reference). Visible orange additionally requires the 0-to-3 difference and orange color in the shipping image. The proxy scene must reproduce >=97% of each reference region at delta 12.\n" +
                    "Diagnostic masks use white for visible orange. Coverage images use gray for obscured reference skin, blue for visible surface, and orange for visible skin that also reads orange in the populated view.\n");
            }
            Debug.Log("HARBOR_FRUIT_STUDY_" + status + " " + folder);
            Application.Quit(passed ? 0 : 2);
        }

        void Prepare()
        {
            foreach (var canvas in FindObjectsByType<Canvas>(FindObjectsSortMode.None)) canvas.enabled = false;
            HarborLighting.Apply(true);
            Shader.SetGlobalFloat("_HarborCrownClock", Clock);
            Shader.SetGlobalFloat("_HarborStudyClock", Clock);
            eye = game.World.View;
            orchard = game.World.Orchard;
            var root = game.World.FruitTreeTransform(TreeId);
            game.Warp(root.position + new Vector3(.8f, 0, -1.1f));
            if (game.World.PickableTreeNear(game.Player.position)?.id != TreeId)
                throw new InvalidOperationException("The player cannot reach the measured tree from this pose.");
            game.World.Target(-1, false);
            target = new RenderTexture(Screen.width, Screen.height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            if (!target.Create()) throw new InvalidOperationException("Could not create the fruit study render target.");
            readback = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            queue = new int[target.width * target.height];
        }

        void SetCamera(string view)
        {
            game.World.Frame(game.Player.position, true);
            if (view == "farm") return;
            var focus = game.World.FruitTreeTransform(TreeId).position + Vector3.up * 2.1f;
            eye.transform.position = focus - eye.transform.forward * 18f;
            eye.orthographicSize = 2.7f;
        }

        void Measure(string view, int mode)
        {
            string style = Modes[mode], prefix = view + "-" + style;
            orchard.SetMode(mode);
            var subject = orchard.RendererFor(TreeId);
            var sun = RenderSettings.sun.transform.forward;
            var at = eye.transform.position;
            var player = game.Player.position;
            cameras.AppendLine(FormattableString.Invariant($"{view},{style},{target.width},{target.height},{player.x:F3},{player.z:F3},{at.x:F3},{at.y:F3},{at.z:F3},{eye.orthographicSize:F3},{sun.x:F4},{sun.y:F4},{sun.z:F4},{Clock:F2}"));

            int frame = Time.frameCount;
            orchard.SetFruitCount(TreeId, 0);
            var empty = Capture(prefix + "-0");
            var casting = subject.shadowCastingMode;
            Color32[] noTree;
            try
            {
                subject.shadowCastingMode = ShadowCastingMode.ShadowsOnly;
                noTree = Capture();
            }
            finally { subject.shadowCastingMode = casting; }
            Record(view, style, "0", 0, empty, noTree, 0, null);

            var stages = new Color32[Slots + 1][];
            for (int count = mode == DetailMode ? 1 : Slots; count <= Slots; count++)
            {
                orchard.SetFruitCount(TreeId, count);
                stages[count] = Capture(prefix + "-" + count);
            }

            orchard.SetFruitCount(TreeId, 0);
            var picked = Capture(prefix + "-picked");
            int residue = 0;
            for (int i = 0; i < picked.Length; i++)
                if (Different(picked[i], empty[i])) residue++;
            var references = Occlusion(view, style, subject, stages[Slots], empty);
            for (int count = 1; count <= Slots; count++)
                if (stages[count] != null) Record(view, style, count.ToString(), count, stages[count], empty, 0, references);
            Record(view, style, "picked", 0, picked, noTree, residue, null);
            if (Time.frameCount != frame) throw new InvalidOperationException("The fruit sequence crossed frame boundaries.");
        }

        static bool Different(Color32 a, Color32 b) =>
            Mathf.Abs(a.r - b.r) >= Delta || Mathf.Abs(a.g - b.g) >= Delta || Mathf.Abs(a.b - b.b) >= Delta;

        static bool Orange(Color32 c) =>
            c.r >= 90 && c.r - c.g >= 28 && 100 * c.r >= 150 * c.g &&
            100 * c.g >= 158 * c.b && 100 * (c.r - c.b) >= 58 * c.r;

        void Record(string view, string style, string pose, int expected, Color32[] image, Color32[] baseline, int repeatChanged, bool[][] references)
        {
            int width = target.width, height = target.height;
            var mask = new bool[image.Length];
            var png = new Color32[image.Length];
            int rawCount = 0, unattributed = 0, pixels = 0, component = 0;
            var attributed = new int[Slots];
            var extendsBeyondSkin = new int[Slots];
            for (int i = 0; i < image.Length; i++)
            {
                mask[i] = Orange(image[i]) && Different(image[i], baseline[i]);
                if (mask[i]) pixels++;
                png[i] = mask[i] ? new Color32(255, 255, 255, 255) : new Color32(0, 0, 0, 255);
            }
            Save(view + "-" + style + "-" + pose + "-mask", png);
            for (int start = 0; start < mask.Length; start++)
            {
                if (!mask[start]) continue;
                queue[0] = start;
                mask[start] = false;
                int n = 1, xmin = width, ymin = height, xmax = 0, ymax = 0;
                long xsum = 0, ysum = 0;
                for (int cursor = 0; cursor < n; cursor++)
                {
                    int x = queue[cursor] % width, y = queue[cursor] / width;
                    xmin = Math.Min(x, xmin); xmax = Math.Max(x, xmax);
                    ymin = Math.Min(y, ymin); ymax = Math.Max(y, ymax);
                    xsum += x; ysum += y;
                    for (int yy = Math.Max(0, y - 1); yy <= Math.Min(height - 1, y + 1); yy++)
                    for (int xx = Math.Max(0, x - 1); xx <= Math.Min(width - 1, x + 1); xx++)
                    {
                        int next = yy * width + xx;
                        if (!mask[next]) continue;
                        mask[next] = false;
                        queue[n++] = next;
                    }
                }
                if (n < 16) continue;
                int w = xmax - xmin + 1, h = ymax - ymin + 1;
                bool compact = w >= 4 && h >= 4 && Math.Max(w, h) <= 2.5f * Math.Min(w, h) && n >= .4f * w * h;
                int slot = UniqueOverlap(references, n, out int overlap);
                if (compact)
                {
                    rawCount++;
                    if (slot < 0) unattributed++;
                    else
                    {
                        attributed[slot]++;
                        if (overlap < n) extendsBeyondSkin[slot]++;
                    }
                }
                blobs.AppendLine(FormattableString.Invariant($"{view},{style},{pose},{++component},{n},{xmin},{height-1-ymax},{w},{h},{xsum/(double)n:F2},{height-1-ysum/(double)n:F2},{compact},{slot+1},{overlap}"));
            }
            int observed = unattributed;
            bool matches = unattributed == 0;
            for (int slot = 0; slot < Slots; slot++)
            {
                matches &= (slot < expected) == (attributed[slot] > 0);
                if (attributed[slot] > 0) observed += Math.Max(1, extendsBeyondSkin[slot]);
            }
            bool ok = observed == expected && matches && repeatChanged == 0;
            passed &= ok;
            views.AppendLine($"{view},{style},{pose},{expected},{rawCount},{observed},{pixels},{repeatChanged},{ok}");
        }

        int UniqueOverlap(bool[][] references, int n, out int hits)
        {
            hits = 0;
            if (references == null) return -1;
            int owner = -1;
            for (int slot = 0; slot < Slots; slot++)
            {
                int found = 0;
                for (int i = 0; i < n; i++)
                    if (references[slot][queue[i]]) found++;
                if (found == 0) continue;
                hits += found;
                if (owner != -1) return -1;
                owner = slot;
            }
            return owner;
        }

        bool[][] Occlusion(string view, string style, MeshRenderer subject, Color32[] full, Color32[] empty)
        {
            // These objects duplicate only the authoring meshes. The count images above always use the shipping renderer.
            var copies = new MeshRenderer[Slots];
            var references = new bool[Slots][];
            var black = new Material(subject.sharedMaterial);
            black.SetColor("_BaseColor", Color.black);
            try
            {
                for (int slot = 0; slot < Slots; slot++)
                {
                    var obj = new GameObject("Fruit study slot " + slot) { layer = StudyLayer };
                    obj.transform.SetParent(subject.transform, false);
                    obj.AddComponent<MeshFilter>().sharedMesh = orchard.FruitMesh(slot);
                    copies[slot] = obj.AddComponent<MeshRenderer>();
                    copies[slot].sharedMaterial = subject.sharedMaterial;
                }
                var proxyScene = Capture();
                for (int slot = 0; slot < Slots; slot++)
                {
                    var solo = Isolate(slot, copies);
                    copies[slot].sharedMaterial = black;
                    var dark = Capture();
                    copies[slot].sharedMaterial = subject.sharedMaterial;
                    var diagnostic = new Color32[solo.Length];
                    references[slot] = new bool[solo.Length];
                    int reference = 0, visible = 0, readable = 0, mismatch = 0;
                    for (int i = 0; i < solo.Length; i++)
                    {
                        diagnostic[i] = new Color32(0, 0, 0, 255);
                        if (!Orange(solo[i])) continue;
                        references[slot][i] = true;
                        reference++;
                        if (Different(full[i], proxyScene[i])) mismatch++;
                        bool shown = Different(dark[i], proxyScene[i]);
                        bool colored = shown && Orange(full[i]) && Different(full[i], empty[i]);
                        if (shown) visible++;
                        if (colored) readable++;
                        diagnostic[i] = colored ? new Color32(255, 150, 45, 255) :
                            shown ? new Color32(83, 176, 229, 255) : new Color32(105, 105, 105, 255);
                    }
                    Save($"{view}-{style}-slot-{slot+1}-coverage", diagnostic);
                    var center = eye.WorldToScreenPoint(orchard.FruitPosition(TreeId, slot, Clock));
                    bool ok = reference >= 16 && readable >= 16 && mismatch <= reference * .03f;
                    passed &= ok;
                    float loss = reference == 0 ? float.NaN : 100f * (reference - visible) / reference;
                    cover.AppendLine(FormattableString.Invariant($"{view},{style},{slot+1},{center.x:F2},{target.height-center.y:F2},{reference},{visible},{loss:F2},{readable},{mismatch},{ok}"));
                }
            }
            finally
            {
                foreach (var mesh in copies)
                    if (mesh) { mesh.gameObject.SetActive(false); Destroy(mesh.gameObject); }
                Destroy(black);
            }
            return references;
        }

        Color32[] Isolate(int slot, MeshRenderer[] copies)
        {
            int oldMask = eye.cullingMask;
            var oldClear = eye.clearFlags;
            var oldColor = eye.backgroundColor;
            try
            {
                eye.cullingMask = 1 << StudyLayer;
                eye.clearFlags = CameraClearFlags.SolidColor;
                eye.backgroundColor = Color.black;
                for (int i = 0; i < Slots; i++) copies[i].enabled = i == slot;
                return Capture();
            }
            finally
            {
                eye.cullingMask = oldMask;
                eye.clearFlags = oldClear;
                eye.backgroundColor = oldColor;
                foreach (var mesh in copies) mesh.enabled = true;
            }
        }

        Color32[] Capture(string name = null)
        {
            ReadCamera(eye,target,readback);
            if (name != null) File.WriteAllBytes(Path.Combine(folder, name + ".png"), readback.EncodeToPNG());
            return readback.GetPixels32();
        }

        internal static void ReadCamera(Camera eye,RenderTexture target,Texture2D readback)
        {
            var request = new UniversalRenderPipeline.SingleCameraRequest { destination = target };
            if (!RenderPipeline.SupportsRenderRequest(eye, request)) throw new InvalidOperationException("Single-camera render unavailable.");
            RenderPipeline.SubmitRenderRequest(eye, request);
            var previous = RenderTexture.active;
            try
            {
                RenderTexture.active = target;
                readback.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0, false);
                readback.Apply(false);
            }
            finally { RenderTexture.active = previous; }
        }

        void Save(string name, Color32[] pixels)
        {
            readback.SetPixels32(pixels);
            readback.Apply(false);
            File.WriteAllBytes(Path.Combine(folder, name + ".png"), readback.EncodeToPNG());
        }
    }
}
