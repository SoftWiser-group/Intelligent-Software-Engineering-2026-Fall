using System;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        // This close-up keeps the shipping meshes, their vertex paint and the scene lighting.
        // Only the signed detail mask on the two market renderers changes between exposures.
        void MarketCraftStudy()
        {
            const string textured = "62-MarketCraft", plain = "63-MarketPlain";
            const string coat = "78-AruBrush", blankCoat = "79-AruPlain";
            bool checkStall = CaptureRequested(textured) || CaptureRequested(plain);
            bool checkAru = CaptureRequested(coat) || CaptureRequested(blankCoat);
            if (!checkStall && !checkAru) return;
            Need(game.State.Open && !game.State.IsRainy && !game.World.RainVisible,
                "market detail study needs an open stall on a clear day");

            var stallRoot = game.transform.Find("Stall");
            Need(stallRoot && game.World.Awning, "market fixtures are missing");
            var stall = stallRoot.GetComponentInChildren<MeshRenderer>();
            var canopy = Array.Find(game.World.Awning.GetComponentsInChildren<MeshRenderer>(),
                r => !r.transform.IsChildOf(game.World.SeedDisplay));
            int grain = Shader.PropertyToID("_WorkshopGrain");
            bool HasWorkshopMask(Renderer subject) => subject && subject.sharedMaterials.Length == 1
                && subject.sharedMaterial && subject.sharedMaterial.IsKeywordEnabled("HARBOR_WORKSHOP_UV")
                && subject.sharedMaterial.HasProperty(grain) && subject.sharedMaterial.GetTexture(grain);
            Need(HasWorkshopMask(stall) && HasWorkshopMask(canopy), "market detail masks are missing");

            var sources = new[] { stall.sharedMaterial, canopy.sharedMaterial };
            var flat = new Texture2D(1, 1, TextureFormat.RGBAHalf, false, true);
            flat.SetPixel(0, 0, new Color(.5f, .5f, .5f, .5f));
            flat.Apply(false, true);
            var plainStall = new Material(sources[0]);
            var plainCanopy = new Material(sources[1]);
            plainStall.SetTexture(grain, flat);
            plainCanopy.SetTexture(grain, flat);

            var eye = game.World.View;
            var pose = eye.transform;
            var position = pose.position;
            var rotation = pose.rotation;
            float zoom = eye.orthographicSize;
            var look = HarborSceneLooks.Current.id;
            bool styled = HarborLighting.Stylized;
            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false, false);
            var request = new UniversalRenderPipeline.SingleCameraRequest { destination = target };
            Color32[] Capture(string name = null)
            {
                RenderPipeline.SubmitRenderRequest(eye, request);
                var previous = RenderTexture.active;
                try
                {
                    RenderTexture.active = target;
                    reader.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0, false);
                    reader.Apply(false, false);
                }
                finally { RenderTexture.active = previous; }
                if (name != null && CaptureRequested(name))
                {
                    File.WriteAllBytes(Path.Combine(shots, name + ".jpg"), reader.EncodeToJPG(94));
                    Debug.Log($"SPROUT_STILL {name} size={target.width}x{target.height} frame={Time.frameCount}");
                }
                return reader.GetPixels32();
            }

            try
            {
                Need(RenderPipeline.SupportsRenderRequest(eye, request), "URP cannot read the market detail camera");
                Directory.CreateDirectory(shots);
                HarborLighting.Apply(true);
                HarborSceneLooks.Apply("wuthering");
                if (checkStall)
                {
                    var focus = stallRoot.position + new Vector3(0, 1.26f, -.05f);
                    var offset = new Vector3(.51f, .43f, -1f).normalized;
                    pose.SetPositionAndRotation(focus + offset * 5.2f, Quaternion.LookRotation(-offset));
                    eye.orthographicSize = 1.67f;
                    int frame = Time.frameCount;
                    var original = Capture(textured);
                    canopy.sharedMaterial = plainCanopy;
                    var bareCanopy = Capture();
                    stall.sharedMaterial = plainStall;
                    var bothPlain = Capture(plain);
                    stall.sharedMaterial = sources[0];
                    canopy.sharedMaterial = sources[1];
                    var restored = Capture();
                    int stallPixels = 0, canopyPixels = 0, upperCanopyPixels = 0, maxRestore = 0;
                    // Above the counter and its display baskets, the awning's contribution is cloth.
                    float counterTop = eye.WorldToViewportPoint(stallRoot.position + new Vector3(0, 1.65f, 0)).y;
                    int upperBegin = Mathf.Clamp(Mathf.CeilToInt(counterTop * target.height), 0, target.height) * target.width;
                    for (int i = 0; i < original.Length; i++)
                    {
                        if (MarketPixelDelta(bareCanopy[i], bothPlain[i]) >= 4) stallPixels++;
                        if (MarketPixelDelta(original[i], bareCanopy[i]) >= 4)
                        {
                            canopyPixels++;
                            if (i >= upperBegin) upperCanopyPixels++;
                        }
                        maxRestore = Math.Max(maxRestore, MarketPixelDelta(original[i], restored[i]));
                    }
                    Debug.Log(FormattableString.Invariant($"SPROUT_MARKET_CRAFT frame={frame} day={game.State.day} look={HarborSceneLooks.Current.id} clear=true stallChanged4={stallPixels} awningChanged4={canopyPixels} upperAwningChanged4={upperCanopyPixels} restoreMax={maxRestore} camera={pose.position:F4} forward={pose.forward:F4} ortho={eye.orthographicSize:F3} screen={target.width}x{target.height}"));
                    Need(frame == Time.frameCount && stallPixels > 0 && upperCanopyPixels > 0 && maxRestore <= 1,
                        "market wood or upper awning had no visible grain, or restoring the materials changed the frame");
                }
                if (checkAru)
                {
                    var aru = game.World.Aru;
                    var mesh = aru.GetComponentsInChildren<Renderer>();
                    Need(mesh.Length == 3 && Array.Exists(mesh,part=>part is SkinnedMeshRenderer) &&
                        HasWorkshopMask(mesh[0]) && Array.TrueForAll(mesh,part=>part.sharedMaterial==mesh[0].sharedMaterial),
                        "Aru's head, body and receiving arm must share the brush texture");
                    var source = mesh[0].sharedMaterial;
                    var brush = source.GetTexture(grain) as Texture2D;
                    Need(brush && brush.width == 256 && brush.height == 256 && brush.mipmapCount > 1,
                        "Aru's brush must be a 256x256 mipmapped texture");
                    var neutralCoat = new Material(source);
                    neutralCoat.SetTexture(grain, flat);
                    var offset = (aru.forward + aru.right * .52f + Vector3.up * .35f).normalized;
                    var focus = aru.TransformPoint(new Vector3(.02f,.66f,.04f));
                    pose.SetPositionAndRotation(focus + offset * 3.25f, Quaternion.LookRotation(-offset));
                    eye.orthographicSize = .90f;
                    var farmer = game.Player.Find("Farmer").gameObject;
                    bool wasVisible = farmer.activeSelf;
                    try
                    {
                        farmer.SetActive(false);
                        var original = Capture(coat);
                        foreach (var renderer in mesh) renderer.sharedMaterial = neutralCoat;
                        var withoutBrush = Capture(blankCoat);
                        foreach (var renderer in mesh) renderer.sharedMaterial = source;
                        var restored = Capture();
                        int changed = 0, restoreMax = 0;
                        for (int i = 0; i < original.Length; i++)
                        {
                            if (MarketPixelDelta(original[i], withoutBrush[i]) >= 4) changed++;
                            restoreMax = Math.Max(restoreMax, MarketPixelDelta(original[i], restored[i]));
                        }
                        Debug.Log($"SPROUT_ARU_BRUSH changed4={changed} restoreMax={restoreMax} format={brush.format} mips={brush.mipmapCount} screen={target.width}x{target.height}");
                        Need(changed > 0 && restoreMax <= 1, "Aru's brush did not reach the frame or restore consistently");
                    }
                    finally
                    {
                        foreach (var renderer in mesh) renderer.sharedMaterial = source;
                        farmer.SetActive(wasVisible);
                        Destroy(neutralCoat);
                    }
                }
            }
            finally
            {
                stall.sharedMaterial = sources[0];
                canopy.sharedMaterial = sources[1];
                HarborSceneLooks.Apply(look);
                HarborLighting.Apply(styled);
                pose.SetPositionAndRotation(position, rotation);
                eye.orthographicSize = zoom;
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
                Destroy(plainStall);
                Destroy(plainCanopy);
                Destroy(flat);
            }
        }

        static int MarketPixelDelta(Color32 a, Color32 b) =>
            Math.Max(Math.Abs(a.r - b.r), Math.Max(Math.Abs(a.g - b.g), Math.Abs(a.b - b.b)));
    }
}
