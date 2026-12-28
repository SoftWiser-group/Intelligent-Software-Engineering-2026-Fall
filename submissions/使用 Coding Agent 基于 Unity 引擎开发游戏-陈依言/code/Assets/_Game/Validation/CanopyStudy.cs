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
    public sealed class CanopyStudy : MonoBehaviour
    {
        const int Frames = 48, Warmup = 24;
        const float StillTime = 2.25f, WindTime = 3.95f;
        static readonly string[] Styles = { "Original", "Spec", "Vibe" };
        // Every style appears twice in each position; each pair is ordered AB and BA three times.
        static readonly int[,] Orders = { {0,1,2}, {2,1,0}, {1,2,0}, {0,2,1}, {2,0,1}, {1,0,2} };
        static readonly Vector3 TreeBase = new(-9, 0, 1);
        static readonly int Clock = Shader.PropertyToID("_HarborCrownClock");
        static readonly double[] Linear = Enumerable.Range(0,256).Select(i =>
            i <= 10 ? i / (255.0 * 12.92) : Math.Pow((i / 255.0 + .055) / 1.055, 2.4)).ToArray();

        HarborGame game;
        Camera cameraView;
        MeshRenderer subject;
        RenderTexture target;
        string output, device;
        bool passed = true, extra;
        readonly StringBuilder lighting = new("variant,common_pixels,turn_degrees,elevation_degrees,right_minus_left_light_gain_L,mean_shadow_drop_L,shadow_L90_minus_L10,pass\n");
        readonly StringBuilder small = new("variant,width_px,matched_interior_pixels,half_pixel_mean_residual_255,half_pixel_p95_residual_255,width_pass\n");
        readonly FrameTiming[] timing = new FrameTiming[1];
        readonly StringBuilder frames = new("view,round,order,variant,frame,wall_ms,gpu_ms,gpu_timestamp\n");
        readonly StringBuilder visual = new("view,variant,pose,visible_crown_pixels,mask_width_px,L10,L50,L90,mean_red,mean_green,mean_blue,pink_frame_pixels\n");
        readonly StringBuilder differences = new("view,left,right,shared_crown_pixels,mean_max_rgb_delta_255,channel_threshold,changed_percent,pass\n");

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Launch()
        {
            if (HarborGame.Flag("-harbor-canopy-study"))
                FindFirstObjectByType<HarborGame>().gameObject.AddComponent<CanopyStudy>();
        }

        IEnumerator Start()
        {
            extra = HarborGame.Flag("-harbor-canopy-extra");
            output = HarborGame.Arg("-harbor-stills") ?? Path.Combine(Application.temporaryCachePath, extra ? "canopy-extra" : "canopy-study");
            Directory.CreateDirectory(output);
            game = GetComponent<HarborGame>();
            game.enabled = false;
            yield return null;
            string error = "";
            var run = Measure();
            while (true)
            {
                bool more;
                try { more = run.MoveNext(); }
                catch (Exception ex) { passed = false; error = ex.ToString(); Debug.LogException(ex); break; }
                if (!more) break;
                yield return run.Current;
            }
            if (target) { target.Release(); Destroy(target); }
            if (extra)
            {
                string verdict = passed ? "PASS" : "FAIL";
                File.WriteAllText(Path.Combine(output,"canopy-extra-visual.csv"), visual.ToString());
                File.WriteAllText(Path.Combine(output,"canopy-extra-light.csv"), lighting.ToString());
                File.WriteAllText(Path.Combine(output,"canopy-extra-small.csv"), small.ToString());
                File.WriteAllText(Path.Combine(output,"canopy-extra-check.txt"), verdict+"\n"+device+"\n"+error+
                    "\nSame tree, stationary camera and wind time 2.25 s. At elevation 35 degrees turn the sun " +
                    "90 degrees from camera-left to camera-right. On their common visible crown compare the " +
                    "L* change per half: right minus left must exceed 1. Fully block the right-hand sun " +
                    "using a shadow-only caster. Average drop must exceed 1 L* and shaded L90-L10 must exceed 2. " +
                    "Small crown target is 60-90 visible pixels wide. Panning by half a screen pixel checks the " +
                    "interior against an interpolated original (sRGB luma 0-255). Residual is descriptive.\n");
                Debug.Log("HARBOR_CANOPY_EXTRA_"+verdict+" "+output);
                Application.Quit(passed ? 0 : 2);
                yield break;
            }
            File.WriteAllText(Path.Combine(output,"canopy-visual.csv"), visual.ToString());
            File.WriteAllText(Path.Combine(output,"canopy-differences.csv"), differences.ToString());
            File.WriteAllText(Path.Combine(output,"canopy-frames.csv"), frames.ToString());
            string status = passed ? "PASS" : "FAIL";
            File.WriteAllText(Path.Combine(output,"canopy-check.txt"), status + "\n" + device + "\n" + error +
                "\nMask = target visible vs shadows-only (any channel differs by >2), above projected trunk junction. " +
                "L* percentiles use D65 linear-sRGB luminance. RGB means and differences use 8-bit sRGB. " +
                "Style pairs require mean maximum channel difference >=3 and >=10% shared pixels changing by >=8. " +
                "Static original must stay within 0.2% at >=3; moving variants require >=1% at >=3. " +
                "At least half of each 48-frame timing block must provide unique GPU samples.\n");
            Debug.Log("HARBOR_CANOPY_STUDY_" + status + " " + output);
            Application.Quit(passed ? 0 : 2);
        }

        IEnumerator Measure()
        {
            foreach (var canvas in FindObjectsByType<Canvas>(FindObjectsSortMode.None)) canvas.enabled = false;
            Time.timeScale = 0;
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = -1;
            HarborLighting.Apply(true);
            Shader.SetGlobalFloat("_HarborStudyClock", StillTime);
            cameraView = game.World.View;
            subject = game.World.Orchard.Trees.OrderBy(r =>
                Vector2.Distance(new Vector2(r.bounds.center.x, r.bounds.center.z), new Vector2(TreeBase.x,TreeBase.z))).First();
            game.Warp(new Vector3(0,0,-1.6f));
            game.World.Target(-1,false);
            target = new RenderTexture(Screen.width, Screen.height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            if (!target.Create()) throw new InvalidOperationException("Failed to allocate camera capture.");
            var urp = (UniversalRenderPipelineAsset)GraphicsSettings.currentRenderPipeline;
            device = $"GPU={SystemInfo.graphicsDeviceName} API={SystemInfo.graphicsDeviceType} screen={Screen.width}x{Screen.height} scale={urp.renderScale} msaa={urp.msaaSampleCount} trees={game.World.Orchard.Trees.Count} warmup={Warmup} frames={Frames}";
            Debug.Log("HARBOR_CANOPY_DEVICE " + device);
            if (extra)
            {
                for (int mode = 1; mode <= 2; mode++)
                {
                    StudyExtra(mode);
                    yield return null;
                }
                yield break;
            }
            foreach (string view in new[]{"Close","Farm"})
            {
                if (view == "Close") SetCloseView();
                else
                {
                    game.World.Zoom(-100);
                    game.World.Frame(game.Player.position,true);
                }
                StudyPictures(view);
                yield return null;
                // Drop capture buffers and avoid a screenshot-triggered collection inside a measured block.
                GC.Collect();
                for (int round = 0; round < Orders.GetLength(0); round++)
                for (int order = 0; order < Styles.Length; order++)
                {
                    int mode = Orders[round,order];
                    game.World.Orchard.SetMode(mode);
                    Shader.SetGlobalFloat(Clock,StillTime);
                    for (int i = 0; i < Warmup; i++) { FrameTimingManager.CaptureFrameTimings(); yield return null; }
                    var wall = new double[Frames];
                    var gpu = new double[Frames];
                    var timestamps = new ulong[Frames];
                    ulong lastStamp = FrameTimingManager.GetLatestTimings(1,timing) == 0 ? 0 : timing[0].frameStartTimestamp;
                    int valid = 0;
                    for (int i = 0; i < Frames; i++)
                    {
                        Shader.SetGlobalFloat(Clock, StillTime + i / 60f);
                        FrameTimingManager.CaptureFrameTimings();
                        double start = Time.realtimeSinceStartupAsDouble;
                        yield return null;
                        wall[i] = 1000 * (Time.realtimeSinceStartupAsDouble - start);
                        if (FrameTimingManager.GetLatestTimings(1,timing) == 0) continue;
                        var frame = timing[0];
                        if (frame.gpuFrameTime <= 0 || frame.frameStartTimestamp == lastStamp) continue;
                        lastStamp = frame.frameStartTimestamp;
                        timestamps[i] = lastStamp;
                        gpu[i] = frame.gpuFrameTime;
                        valid++;
                    }
                    passed &= valid >= Frames/2;
                    for (int i = 0; i < Frames; i++)
                        frames.AppendLine(FormattableString.Invariant($"{view},{round+1},{order+1},{Styles[mode]},{i+1},{wall[i]:F6},{gpu[i]:F6},{timestamps[i]}"));
                }
            }
        }

        sealed class Picture
        {
            public Color32[] pixels;
            public bool[] mask;
            public int firstX, width;
        }

        void SetCloseView()
        {
            var focus = TreeBase + Vector3.up * 2.08f;
            var offset = new Vector3(6.4f,3.2f,-2.6f);
            cameraView.transform.SetPositionAndRotation(focus+offset,Quaternion.LookRotation(-offset));
            cameraView.orthographicSize = 2.78f;
        }

        void StudyExtra(int mode)
        {
            string style = Styles[mode];
            game.World.Orchard.SetMode(mode);
            Shader.SetGlobalFloat(Clock,StillTime);
            SetCloseView();
            var sun = RenderSettings.sun;
            var normalRotation = sun.transform.rotation;
            float normalStrength = sun.shadowStrength;
            // Symmetric azimuths about the subject-to-camera direction, both 35 degrees above the horizon.
            var towardCamera = Vector3.ProjectOnPlane(-cameraView.transform.forward,Vector3.up).normalized;
            Vector3 TowardSun(float azimuth) =>
                Quaternion.AngleAxis(azimuth,Vector3.up)*towardCamera*Mathf.Cos(35*Mathf.Deg2Rad)
                + Vector3.up*Mathf.Sin(35*Mathf.Deg2Rad);

            sun.shadowStrength = 1;
            sun.transform.rotation = Quaternion.LookRotation(-TowardSun(45));
            var left = Capture("SunLeft",style,"still");
            var toSun = TowardSun(-45);
            sun.transform.rotation = Quaternion.LookRotation(-toSun);
            var right = Capture("SunRight",style,"still");
            var blocker = GameObject.CreatePrimitive(PrimitiveType.Cube);
            blocker.name = "Study light occluder";
            blocker.transform.SetPositionAndRotation(TreeBase+Vector3.up*2.45f+5*toSun,Quaternion.LookRotation(toSun));
            blocker.transform.localScale = new Vector3(7,7,.45f);
            var surface = blocker.GetComponent<Renderer>();
            surface.sharedMaterial = subject.sharedMaterial;
            surface.shadowCastingMode = ShadowCastingMode.ShadowsOnly;
            var shaded = Capture("Shade",style,"still");
            blocker.SetActive(false);
            Destroy(blocker);
            sun.transform.rotation = normalRotation;
            sun.shadowStrength = normalStrength;
            CompareLight(style,left,right,shaded);

            // Measured visible width accounts for the authoring mesh, view and actual device resolution.
            cameraView.orthographicSize *= left.width / 75f;
            var distant = Capture("Small",style,"still");
            float halfPixel = cameraView.orthographicSize / target.height;
            cameraView.transform.position += cameraView.transform.right * halfPixel;
            var pan = Capture("Small",style,"pan");
            CompareSmall(style,distant,pan);
        }

        void CompareLight(string style, Picture left, Picture right, Picture shaded)
        {
            int nLeft=0, nRight=0;
            double leftGain=0, rightGain=0, shadowDrop=0;
            var shadowLight = new List<double>();
            float middle = left.firstX + (left.width-1)*.5f;
            for (int i=0; i<left.mask.Length; i++)
            {
                if (!left.mask[i] || !right.mask[i] || !shaded.mask[i]) continue;
                double day = Lightness(right.pixels[i]), shade = Lightness(shaded.pixels[i]);
                double gain = day - Lightness(left.pixels[i]);
                if (i%target.width < middle) { leftGain+=gain; nLeft++; }
                else { rightGain+=gain; nRight++; }
                shadowDrop += day-shade;
                shadowLight.Add(shade);
            }
            if (nLeft<128 || nRight<128) throw new InvalidOperationException("Insufficient common illumination pixels.");
            shadowLight.Sort();
            int n = shadowLight.Count;
            double balance = rightGain/nRight - leftGain/nLeft;
            double drop = shadowDrop/n;
            double spread = shadowLight[(int)Math.Round(.9*(n-1))] - shadowLight[(int)Math.Round(.1*(n-1))];
            bool ok = balance>1 && drop>1 && spread>2;
            passed &= ok;
            lighting.AppendLine(FormattableString.Invariant($"{style},{n},90,35,{balance:F4},{drop:F4},{spread:F4},{ok}"));
        }

        void CompareSmall(string style, Picture original, Picture pan)
        {
            int w=target.width, h=target.height;
            var errors = new List<double>();
            double Luma(Color32 c) => .2126*c.r + .7152*c.g + .0722*c.b;
            for (int y=1; y<h-1; y++)
            for (int x=1; x<w-2; x++)
            {
                int i=y*w+x;
                // Exclude the silhouette and its one-pixel neighbourhood on both frames.
                if (!Interior(original.mask,i,w) || !Interior(original.mask,i+1,w) || !Interior(pan.mask,i,w)) continue;
                double expected = .5*(Luma(original.pixels[i])+Luma(original.pixels[i+1]));
                errors.Add(Math.Abs(Luma(pan.pixels[i])-expected));
            }
            if (errors.Count<128) throw new InvalidOperationException("Insufficient matched interior pixels in small crown.");
            errors.Sort();
            bool ok = original.width>=60 && original.width<=90;
            passed &= ok;
            small.AppendLine(FormattableString.Invariant($"{style},{original.width},{errors.Count},{errors.Average():F4},{errors[(int)Math.Round(.95*(errors.Count-1))]:F4},{ok}"));
        }

        static bool Interior(bool[] mask,int at,int stride)
        {
            return mask[at] && mask[at-1] && mask[at+1] && mask[at-stride] && mask[at+stride]
                && mask[at-stride-1] && mask[at-stride+1] && mask[at+stride-1] && mask[at+stride+1];
        }

        static double Lightness(Color32 c)
        {
            double Y=.2126*Linear[c.r]+.7152*Linear[c.g]+.0722*Linear[c.b];
            return Y>216.0/24389 ? 116*Math.Pow(Y,1.0/3)-16 : 24389.0/27*Y;
        }

        void StudyPictures(string view)
        {
            var primary = new Picture[Styles.Length];
            game.World.Orchard.SetGeometryOnlyForStudy();
            Shader.SetGlobalFloat(Clock, StillTime);
            var geometryOnly=Capture(view,"GeometryOnly","still");
            for (int mode = 0; mode < Styles.Length; mode++)
            {
                game.World.Orchard.SetMode(mode);
                Shader.SetGlobalFloat(Clock, StillTime);
                primary[mode] = Capture(view, Styles[mode], "still");
                if (view != "Close") continue;
                Shader.SetGlobalFloat(Clock, WindTime);
                var moved = Capture(view, Styles[mode], "wind");
                Compare(view,Styles[mode],Styles[mode]+"-wind",primary[mode],moved,3,mode==0);
            }
            Compare(view,"Original","GeometryOnly",primary[0],geometryOnly,8,false);
            for (int left = 0; left < Styles.Length; left++)
            for (int right = left+1; right < Styles.Length; right++)
                Compare(view,Styles[left],Styles[right],primary[left],primary[right],8,false);
        }

        Color32[] Render(string file = null)
        {
            var request = new UniversalRenderPipeline.SingleCameraRequest { destination = target };
            if (!RenderPipeline.SupportsRenderRequest(cameraView, request))
                throw new InvalidOperationException("URP single-camera request unsupported.");
            RenderPipeline.SubmitRenderRequest(cameraView, request);
            var texture = new Texture2D(target.width,target.height,TextureFormat.RGBA32,false);
            var previous = RenderTexture.active;
            try
            {
                RenderTexture.active = target;
                texture.ReadPixels(new Rect(0,0,target.width,target.height),0,0,false);
                texture.Apply(false);
                if (file != null) File.WriteAllBytes(file, texture.EncodeToPNG());
                return texture.GetPixels32();
            }
            finally { RenderTexture.active = previous; Destroy(texture); }
        }

        Picture Capture(string view,string style,string pose)
        {
            string prefix = Path.Combine(output,view+"-"+style+(pose=="still"?"":"-"+pose));
            var shown = Render(prefix+".png");
            var cast = subject.shadowCastingMode;
            Color32[] hidden;
            try { subject.shadowCastingMode = ShadowCastingMode.ShadowsOnly; hidden = Render(); }
            finally { subject.shadowCastingMode = cast; }

            // Shown vs hidden isolates the visible tree and preserves other objects' shadows.
            // Keep the crown above the central fork. Ignore any unrelated pixels outside its projected bounds.
            var bounds = subject.bounds;
            bounds.Expand(.40f); // Includes wind displacement beyond the rest mesh.
            var min = new Vector2(float.MaxValue,float.MaxValue);
            var max = new Vector2(float.MinValue,float.MinValue);
            for (int corner=0; corner<8; corner++)
            {
                Vector3 p = cameraView.WorldToScreenPoint(new Vector3(
                    (corner&1)==0?bounds.min.x:bounds.max.x,(corner&2)==0?bounds.min.y:bounds.max.y,(corner&4)==0?bounds.min.z:bounds.max.z));
                min = Vector2.Min(min,p); max = Vector2.Max(max,p);
            }
            float forkHeight = cameraView.WorldToScreenPoint(TreeBase+Vector3.up*2.08f).y;
            var mask = new bool[shown.Length];
            var maskPng = new Color32[shown.Length];
            var luminance = new List<double>();
            long red=0, green=0, blue=0;
            int firstX=target.width, lastX=-1;
            for (int y=Mathf.Max(0,Mathf.CeilToInt(Mathf.Max(min.y,forkHeight))); y<Mathf.Min(target.height,Mathf.CeilToInt(max.y)); y++)
            for (int x=Mathf.Max(0,Mathf.FloorToInt(min.x)); x<Mathf.Min(target.width,Mathf.CeilToInt(max.x)); x++)
            {
                int i=y*target.width+x;
                var c=shown[i];
                if (MaxDelta(c,hidden[i])<=2) continue;
                mask[i]=true; maskPng[i]=new Color32(255,255,255,255);
                firstX=Math.Min(firstX,x); lastX=Math.Max(lastX,x);
                red+=c.r; green+=c.g; blue+=c.b;
                luminance.Add(Lightness(c));
            }
            int n=luminance.Count;
            if (n<512) throw new InvalidOperationException($"Insufficient visible crown: {view} {style} {n}.");
            int pink=shown.Count(c=>c.r>200 && c.b>200 && c.g<65);
            passed &= pink == 0;
            luminance.Sort();
            double L(double q) => luminance[(int)Math.Round((n-1)*q)];
            if (pose == "still")
            {
                var overlay = new Texture2D(target.width,target.height,TextureFormat.RGBA32,false);
                overlay.SetPixels32(maskPng); overlay.Apply();
                File.WriteAllBytes(prefix+"-roi.png", overlay.EncodeToPNG());
                Destroy(overlay);
            }
            visual.AppendLine(FormattableString.Invariant($"{view},{style},{pose},{n},{lastX-firstX+1},{L(.10):F3},{L(.50):F3},{L(.90):F3},{(double)red/n:F3},{(double)green/n:F3},{(double)blue/n:F3},{pink}"));
            return new Picture{pixels=shown,mask=mask,firstX=firstX,width=lastX-firstX+1};
        }

        static int MaxDelta(Color32 a, Color32 b) => Math.Max(Math.Abs(a.r-b.r),Math.Max(Math.Abs(a.g-b.g),Math.Abs(a.b-b.b)));

        void Compare(string view,string left,string right,Picture a,Picture b,int threshold,bool staticWind)
        {
            int total=0, changed=0; long sum=0;
            for(int i=0; i<a.mask.Length; i++)
            {
                if (!a.mask[i] || !b.mask[i]) continue;
                int delta=MaxDelta(a.pixels[i],b.pixels[i]);
                sum+=delta; total++;
                if (delta>=threshold) changed++;
            }
            if (total<512) throw new InvalidOperationException("Too few paired crown pixels: "+view+" "+left+" "+right);
            double percent=100.0*changed/total, mean=(double)sum/total;
            bool ok = staticWind ? percent<=.2 : threshold==3 ? percent>=1 : mean>=3 && percent>=10;
            passed &= ok;
            differences.AppendLine(FormattableString.Invariant($"{view},{left},{right},{total},{mean:F4},{threshold},{percent:F4},{ok}"));
        }
    }
}
