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
    public sealed class SceneLookStudy : MonoBehaviour
    {
        const float Clock = 2.25f;
        readonly StringBuilder cameras = new("view,shot,unity_frame,width,height,player_x,player_y,player_z,player_yaw,camera_x,camera_y,camera_z,forward_x,forward_y,forward_z,ortho_size,sun_x,sun_y,sun_z,sun_intensity,clock,ripe,orchard_mode\n");
        readonly StringBuilder regions = new("view,subject,left,top,width,height,world_x,world_y,world_z,visible_px\n");
        readonly StringBuilder ui = new("widget,left,top,width,height\n");
        readonly StringBuilder timings = new("round,order,look,valid_frames,median_gpu_ms\n");
        HarborGame game;
        Camera eye;
        Vector3 defaultSunDirection;
        RenderTexture target;
        Texture2D reader;
        string folder;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Launch()
        {
            if (HarborGame.Flag("-harbor-look-study"))
                FindAnyObjectByType<HarborGame>().gameObject.AddComponent<SceneLookStudy>();
        }

        IEnumerator Start()
        {
            // Drive the nested iterator here so player-side failures always return a nonzero exit code.
            var run = Run();
            while (true)
            {
                bool more;
                try { more = run.MoveNext(); }
                catch (Exception e)
                {
                    Debug.LogException(e);
                    if (Directory.Exists(folder))
                    {
                        File.WriteAllText(Path.Combine(folder, "camera.csv"), cameras.ToString());
                        File.WriteAllText(Path.Combine(folder, "regions.csv"), regions.ToString());
                        File.WriteAllText(Path.Combine(folder, "capture-check.txt"), "FAIL\n" + e);
                    }
                    Application.Quit(2);
                    yield break;
                }
                if (!more) break;
                yield return run.Current;
            }
            File.WriteAllText(Path.Combine(folder, "capture-check.txt"), "PASS\n");
            Debug.Log("HARBOR_LOOK_CAPTURE_PASS " + folder);
            Application.Quit(0);
        }

        IEnumerator Run()
        {
            folder = HarborGame.Arg("-harbor-stills") ?? Path.Combine(Application.temporaryCachePath, "harbor-look-study");
            Directory.CreateDirectory(folder);
            var profiles = HarborSceneLooks.All;
            var ids = profiles.Select(profile => profile.id).ToArray();
            var looks = ids.Concat(new[] { ids[0] }).ToArray();
            var shots = ids.Concat(new[] { "return" }).ToArray();
            var labels = profiles.Select(profile => profile.id + ",\"" + profile.label.Replace("\"", "\"\"") + "\"");
            File.WriteAllLines(Path.Combine(folder, "look-order.csv"), new[] { "id,label" }.Concat(labels));
            game = GetComponent<HarborGame>();
            defaultSunDirection = RenderSettings.sun.transform.forward;
            game.enabled = false;
            Time.timeScale = 0;
            Application.runInBackground = true;
            eye = game.World.View;
            game.Warp(game.World.Kitchen + new Vector3(.93f, 0, -1.10f));
            game.Player.rotation = Quaternion.Euler(0, 195, 0);
            for (int i = 0; i < game.State.plots.Length; i++)
            {
                var plot = game.State.plots[i];
                // Keep the original benchmark workload when new crops are added to the shop.
                var crop = game.State.Definition(i % 2 == 0 ? "radish" : "pumpkin");
                plot.tilled = true;
                plot.plantRegrowing = false;
                plot.wet = i % 3 == 1;
                plot.crop = i % 4 == 0 ? "" : crop.id;
                plot.nights = plot.crop == "" ? 0 : crop.nights;
            }
            game.World.Refresh(game.State);
            game.World.Orchard.SetMode(2);
            game.World.Target(-1, false);
            Shader.SetGlobalFloat("_HarborCrownClock", Clock);
            Shader.SetGlobalFloat("_HarborStudyClock", Clock);
            yield return null; // allow Unity to finish pending mesh destruction and HUD layout

            target = new RenderTexture(Screen.width, Screen.height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            if (!target.Create()) throw new IOException("Could not allocate the scene render target.");
            reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            foreach (string view in new[] { "farm", "close" })
            {
                Frame(view);
                int frame = Time.frameCount;
                Color32[] reference = null;
                for (int i = 0; i < looks.Length; i++)
                {
                    SelectLook(looks[i]);
                    var pixels = Render(view + "-" + shots[i]);
                    if (i == 0) reference = pixels;
                    RecordCamera(view, shots[i]);
                }
                if (Time.frameCount != frame) throw new InvalidOperationException("Scene switches crossed simulation frames.");
                SubjectMasks(view, reference);
            }
            FinishStudy();
            if (profiles.Any(profile => profile.id == "wuthering"))
            {
                // A higher angle keeps both roof pitches and the front door in the completed building portrait.
                SelectLook("wuthering");
                var house = game.transform.Find("Cottage");
                var aim = house.position + new Vector3(0, 1.51f, 0);
                var offset = new Vector3(.58f, .49f, -1f).normalized;
                eye.transform.SetPositionAndRotation(aim + offset * 8f, Quaternion.LookRotation(-offset));
                eye.orthographicSize = 2.53f;
                var reference = Render();
                File.WriteAllBytes(Path.Combine(folder, "cottage-portrait.jpg"), reader.EncodeToJPG(94));
                var material = house.GetComponentInChildren<Renderer>().sharedMaterial;
                const string grainKeyword = "HARBOR_WORKSHOP_UV";
                if (material.IsKeywordEnabled(grainKeyword))
                {
                    Color32[] off;
                    try
                    {
                        material.DisableKeyword(grainKeyword);
                        off = Render();
                    }
                    finally { material.EnableKeyword(grainKeyword); }
                    var restored = Render();
                    int aboveTwo = 0, aboveFour = 0, maxRestore = 0;
                    long total = 0;
                    for (int i = 0; i < reference.Length; i++)
                    {
                        var a = reference[i];
                        var b = off[i];
                        int dr = Mathf.Abs(a.r - b.r), dg = Mathf.Abs(a.g - b.g), db = Mathf.Abs(a.b - b.b);
                        int delta = Math.Max(dr, Math.Max(dg, db));
                        if (delta >= 2) aboveTwo++;
                        if (delta >= 4) aboveFour++;
                        total += dr + dg + db;
                        var c = restored[i];
                        maxRestore = Math.Max(maxRestore, Math.Max(Mathf.Abs(a.r - c.r), Math.Max(Mathf.Abs(a.g - c.g), Mathf.Abs(a.b - c.b))));
                    }
                    string data = FormattableString.Invariant($"{reference.Length},{aboveTwo},{aboveFour},{total / (3.0 * reference.Length):F4},{maxRestore}");
                    File.WriteAllText(Path.Combine(folder, "cottage-grain.csv"), "frame_pixels,changed_2,changed_4,mean_abs_rgb,restored_max\n" + data + "\n");
                    if (maxRestore > 1 || aboveFour < 300)
                        throw new InvalidOperationException("Cottage grain failed to change or restore the camera frame: " + data);
                }
            }
            File.WriteAllText(Path.Combine(folder, "camera.csv"), cameras.ToString());
            File.WriteAllText(Path.Combine(folder, "regions.csv"), regions.ToString());
            target.Release();
            Destroy(target);
            Destroy(reader);

            Frame("farm");
            var eof = new WaitForEndOfFrame();
            Canvas.ForceUpdateCanvases();
            var hud = GameObject.Find("Harbor HUD").transform.Find("Field HUD");
            foreach (string name in new[] { "Calendar", "Purse", "Controls", "Tool pockets" })
            {
                var corners = new Vector3[4];
                var widget = (RectTransform)hud.Find(name);
                if (!widget || !widget.gameObject.activeInHierarchy) throw new InvalidOperationException("Missing visible HUD region: " + name);
                widget.GetWorldCorners(corners);
                var lo = RectTransformUtility.WorldToScreenPoint(null, corners[0]);
                var hi = RectTransformUtility.WorldToScreenPoint(null, corners[2]);
                int x = Mathf.CeilToInt(lo.x + (hi.x - lo.x) * .14f);
                int y = Mathf.CeilToInt(lo.y + (hi.y - lo.y) * .25f);
                int w = Mathf.FloorToInt((hi.x - lo.x) * .72f);
                int h = Mathf.FloorToInt((hi.y - lo.y) * .50f);
                ui.AppendLine($"{name},{x},{Screen.height-y-h},{w},{h}");
            }
            File.WriteAllText(Path.Combine(folder, "hud-regions.csv"), ui.ToString());
            for (int i = 0; i < looks.Length; i++)
            {
                SelectLook(looks[i]);
                yield return eof;
                var image = ScreenCapture.CaptureScreenshotAsTexture();
                File.WriteAllBytes(Path.Combine(folder, "hud-" + shots[i] + ".png"), image.EncodeToPNG());
                Destroy(image);
                yield return null;
            }

            Application.targetFrameRate = -1;
            QualitySettings.vSyncCount = 0;
            var timing = new FrameTiming[1];
            // Balanced orders put every look in each position. Paired whole-frame samples
            // are descriptive; a missing timestamp is never reported as zero rendering cost.
            for (int round = 0; round < ids.Length; round++)
            for (int order = 0; order < ids.Length; order++)
            {
                string id = ids[(round + order) % ids.Length];
                SelectLook(id);
                for (int i = 0; i < 12; i++) { FrameTimingManager.CaptureFrameTimings(); yield return null; }
                var samples = new List<double>();
                ulong last = 0;
                for (int i = 0; i < 24; i++)
                {
                    FrameTimingManager.CaptureFrameTimings();
                    yield return null;
                    if (FrameTimingManager.GetLatestTimings(1, timing) == 0) continue;
                    var t = timing[0];
                    if (t.gpuFrameTime <= 0 || t.frameStartTimestamp == last) continue;
                    samples.Add(t.gpuFrameTime);
                    last = t.frameStartTimestamp;
                }
                samples.Sort();
                int n = samples.Count;
                string median = n > 0 ? FormattableString.Invariant($"{(samples[(n-1)/2]+samples[n/2])*.5:F4}") : "";
                timings.AppendLine($"{round+1},{order+1},{id},{n},{median}");
            }
            File.WriteAllText(Path.Combine(folder, "gpu.csv"), timings.ToString());
            File.WriteAllText(Path.Combine(folder, "device.txt"), $"{SystemInfo.graphicsDeviceName}\n{SystemInfo.graphicsDeviceType}\n{Screen.width}x{Screen.height}\nUnity {Application.unityVersion}\n");
        }

        void SelectLook(string id)
        {
            if (!game.SelectSceneLook(id, false))
                throw new InvalidOperationException("Unavailable scene look " + id);
            var profile = HarborSceneLooks.Current;
            var expected = profile.overrideSunAngles
                ? Quaternion.Euler(profile.sunAngles.x, profile.sunAngles.y, 0f) * Vector3.forward
                : defaultSunDirection;
            if ((RenderSettings.sun.transform.forward - expected).sqrMagnitude > .000001f)
                throw new InvalidOperationException("Unexpected sun direction for " + id);
        }

        void Frame(string view)
        {
            game.World.Frame(game.Player.position, true);
            if (view == "farm") return;
            // Look across the stove toward the far river bank, with the farmer in the foreground.
            var focus = game.World.Kitchen + new Vector3(.55f, 1.10f, -.60f);
            var offset = new Vector3(-.77f, .18f, -.61f).normalized;
            eye.transform.SetPositionAndRotation(focus + offset * 6f, Quaternion.LookRotation(-offset));
            eye.orthographicSize = 1.72f;
        }

        void RecordCamera(string view, string shot)
        {
            var p = game.Player.position;
            var c = eye.transform.position;
            var f = eye.transform.forward;
            var s = RenderSettings.sun;
            var d = s.transform.forward;
            cameras.AppendLine(FormattableString.Invariant($"{view},{shot},{Time.frameCount},{target.width},{target.height},{p.x:F5},{p.y:F5},{p.z:F5},{game.Player.eulerAngles.y:F5},{c.x:F5},{c.y:F5},{c.z:F5},{f.x:F6},{f.y:F6},{f.z:F6},{eye.orthographicSize:F4},{d.x:F6},{d.y:F6},{d.z:F6},{s.intensity:F4},{Clock:F2},{game.State.plots.Count(game.State.Ripe)},{game.World.Orchard.Mode}"));
        }

        Color32[] Render(string file = null)
        {
            var request = new UniversalRenderPipeline.SingleCameraRequest { destination = target };
            if (!RenderPipeline.SupportsRenderRequest(eye, request)) throw new InvalidOperationException("URP cannot capture this camera.");
            RenderPipeline.SubmitRenderRequest(eye, request);
            var previous = RenderTexture.active;
            try
            {
                RenderTexture.active = target;
                reader.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0, false);
                reader.Apply(false);
            }
            finally { RenderTexture.active = previous; }
            if (file != null) File.WriteAllBytes(Path.Combine(folder, file + ".png"), reader.EncodeToPNG());
            return reader.GetPixels32();
        }

        void FinishStudy()
        {
            SelectLook("endfield");
            int property = Shader.PropertyToID("_HarborLookFinish");
            Vector4 authored = Shader.GetGlobalVector(property);
            if (authored.x <= 0 || authored.y <= 0) throw new InvalidOperationException("Endfield needs both surface contributions.");
            var states = new StringBuilder("view,shot,unity_frame,camera_x,camera_y,camera_z,forward_x,forward_y,forward_z,ortho_size,sun_x,sun_y,sun_z,clock,metal,glass,sharpness,crown\n");
            var cottage = game.transform.Find("Cottage");
            var farmer = game.Player.Find("Farmer");
            var head = farmer.GetComponentsInChildren<MeshRenderer>().First(r => r.name == "FarmerHead");
            var pot = GameObject.Find("EnameledStockpot").GetComponent<Renderer>();
            try
            {
                foreach (string view in new[] { "finish-cottage", "finish-kitchen" })
                {
                    if (view == "finish-cottage")
                    {
                        var aim = cottage.position + new Vector3(.04f, 1.20f, -1.43f);
                        var offset = new Vector3(.15f, .10f, -1f).normalized;
                        eye.transform.SetPositionAndRotation(aim + offset * 3.6f, Quaternion.LookRotation(-offset));
                        eye.orthographicSize = .88f;
                    }
                    else Frame("close");
                    int frame = Time.frameCount;
                    Color32[] reference = null;
                    foreach (string shot in new[] { "on", "metal-off", "glass-off", "return" })
                    {
                        Vector4 treatment = authored;
                        if (shot == "metal-off") treatment.x = 0;
                        if (shot == "glass-off") treatment.y = 0;
                        Shader.SetGlobalVector(property, treatment);
                        var pixels = Render(view + "-" + shot);
                        if (shot == "on") reference = pixels;
                        var pos = eye.transform.position;
                        var f = eye.transform.forward;
                        var s = RenderSettings.sun.transform.forward;
                        states.AppendLine(FormattableString.Invariant($"{view},{shot},{Time.frameCount},{pos.x:F5},{pos.y:F5},{pos.z:F5},{f.x:F6},{f.y:F6},{f.z:F6},{eye.orthographicSize:F4},{s.x:F6},{s.y:F6},{s.z:F6},{Clock:F2},{treatment.x:F5},{treatment.y:F5},{treatment.z:F5},{treatment.w:F5}"));
                    }
                    if (Time.frameCount != frame) throw new InvalidOperationException("Surface treatments crossed frame boundaries.");
                    // These projected boxes lie inside the named parts of the shipping meshes.
                    // The cottage's window, knob and painted wooden door share the same renderer.
                    if (view == "finish-cottage")
                    {
                        var house = cottage.GetComponentInChildren<Renderer>();
                        Region(view, "window", house, cottage.TransformPoint(new Vector3(1.025f,1.315f,-1.427f)), .050f, reference);
                        Region(view, "knob", house, cottage.TransformPoint(new Vector3(-.15f,.85f,-1.532f)), .017f, reference);
                        Region(view, "wood", house, cottage.TransformPoint(new Vector3(-.30f,1.12f,-1.463f)), .047f, reference);
                    }
                    else
                    {
                        Region(view, "enamel", pot, game.World.CookMotion.Pot + new Vector3(-.144f,-.104f,-.152f), .044f, reference);
                        Region(view, "skin", head, farmer.TransformPoint(new Vector3(.065f,1.105f,.238f)), .045f, reference);
                    }
                }
            }
            finally { Shader.SetGlobalVector(property, authored); }
            File.WriteAllText(Path.Combine(folder, "finish-camera.csv"), states.ToString());
        }

        void SubjectMasks(string view, Color32[] reference)
        {
            var farmer = game.Player.Find("Farmer");
            var meshes = farmer.GetComponentsInChildren<MeshRenderer>();
            Region(view, "face", meshes.First(r => r.name == "FarmerHead"), farmer.TransformPoint(new Vector3(0,1.12f,.215f)), .115f, reference);
            Region(view, "clothing", meshes.First(r => r.name == "FarmerBody"), farmer.TransformPoint(new Vector3(0,.69f,.17f)), .12f, reference);
            Region(view, "pot", GameObject.Find("EnameledStockpot").GetComponent<Renderer>(), game.World.CookMotion.Pot + new Vector3(0,-.064f,-.122f), .14f, reference);
            if (view == "farm")
            {
                Region(view, "soil", game.World.PlotSurface(0).GetComponent<Renderer>(), HarborWorld.Center(0) + Vector3.up * .075f, .28f, reference);
                var plant = game.transform.Cast<Transform>().First(t => t.name == game.State.Definition(game.State.plots[5].crop).ripe && Vector3.Distance(t.position, HarborWorld.Center(5)) < .2f);
                var crop = plant.GetComponentInChildren<Renderer>();
                Region(view, "crop", crop, crop.bounds.center, .17f, reference);
                var roof = game.transform.Find("Cottage");
                Region(view, "roof", roof.GetComponentInChildren<Renderer>(), roof.position + new Vector3(.85f,2.78f,-.35f), .37f, reference);
            }
            Region(view, "river", GameObject.Find("River").GetComponent<Renderer>(), Vector3.zero, view == "farm" ? .30f : .08f, reference);
        }

        static bool Visible(Color32 a, Color32 b) =>
            Math.Abs(a.r - b.r) >= 5 || Math.Abs(a.g - b.g) >= 5 || Math.Abs(a.b - b.b) >= 5;

        void Region(string view, string name, Renderer subject, Vector3 center, float radius, Color32[] reference)
        {
            // Disable just the measured shipping mesh, then retain only visibly changed pixels
            // in a tight projected box. Preserve shadow maps to exclude cast shadows from masks.
            var shadow = subject.shadowCastingMode;
            bool hide = subject.forceRenderingOff;
            Color32[] hidden;
            try
            {
                if (shadow == ShadowCastingMode.Off) subject.forceRenderingOff = true;
                else subject.shadowCastingMode = ShadowCastingMode.ShadowsOnly;
                hidden = Render();
            }
            finally { subject.shadowCastingMode = shadow; subject.forceRenderingOff = hide; }

            int width = target.width, height = target.height;
            int r = Mathf.Max(4, Mathf.RoundToInt(radius * height / (2f * eye.orthographicSize)));
            var selected = eye.WorldToViewportPoint(center);
            if (name == "river")
            {
                // Find an actually visible water patch in this composition, including the river behind the stove.
                // Search only through visible river pixels and record the point on its real world-space plane.
                float best = float.PositiveInfinity;
                for (int j = 2; j < 39; j++)
                for (int i = 2; i < 59; i++)
                {
                    float u = i / 60f, v = j / 40f;
                    int x = Mathf.RoundToInt(u * width), y = Mathf.RoundToInt(v * height);
                    if (x-r < 0 || x+r >= width || y-r < 0 || y+r >= height) continue;
                    float score = (u-.80f)*(u-.80f) + (v-.69f)*(v-.69f);
                    if (score >= best) continue;
                    var plane = new Plane(Vector3.up, subject.transform.position);
                    var ray = eye.ViewportPointToRay(new Vector3(u,v));
                    if (!plane.Raycast(ray, out float distance)) continue;
                    bool clear = true;
                    int step = Mathf.Max(1, r/3);
                    for (int yy = -r; clear && yy <= r; yy += step)
                    for (int xx = -r; clear && xx <= r; xx += step)
                    {
                        int k = (y+yy)*width+x+xx;
                        clear = Visible(reference[k], hidden[k]);
                    }
                    if (!clear) continue;
                    center = ray.GetPoint(distance);
                    selected = new Vector3(u,v,distance);
                    best = score;
                }
                if (float.IsPositiveInfinity(best)) throw new InvalidOperationException($"No unobstructed water patch in {view}.");
            }
            int left = Mathf.RoundToInt(selected.x * width) - r;
            int bottom = Mathf.RoundToInt(selected.y * height) - r;
            int span = 2*r+1;
            if (selected.z <= 0 || left < 0 || bottom < 0 || left+span > width || bottom+span > height)
                throw new InvalidOperationException($"Subject {view}/{name} outside the camera.");
            var mask = new Color32[span*span];
            int count = 0;
            for (int y = 0; y < span; y++)
            for (int x = 0; x < span; x++)
            {
                int k = (bottom+y)*width+left+x;
                bool visible = Visible(reference[k],hidden[k]);
                if (visible) count++;
                byte gray = visible ? (byte)255 : (byte)0;
                mask[y*span+x] = new Color32(gray,gray,gray,255);
            }
            var texture = new Texture2D(span,span,TextureFormat.RGBA32,false);
            texture.SetPixels32(mask);
            texture.Apply(false);
            File.WriteAllBytes(Path.Combine(folder, $"{view}-{name}-mask.png"), texture.EncodeToPNG());
            Destroy(texture);
            regions.AppendLine(FormattableString.Invariant($"{view},{name},{left},{height-bottom-span},{span},{span},{center.x:F4},{center.y:F4},{center.z:F4},{count}"));
        }
    }
}
