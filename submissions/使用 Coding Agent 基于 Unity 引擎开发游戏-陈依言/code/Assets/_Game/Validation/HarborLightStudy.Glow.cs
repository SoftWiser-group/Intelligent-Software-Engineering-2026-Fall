using System.Collections;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy
    {
        static readonly HarborGlowMode[] GlowModes =
        {
            HarborGlowMode.Off, HarborGlowMode.Vibe, HarborGlowMode.Spec
        };

        RenderTexture glowDisplay;

        IEnumerator RunGlowStudy()
        {
            PrepareStudy();
            HarborLighting.Apply(true);
            game.SelectSceneLook("storybook", false);
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            HarborSceneLooks.SetRelief(true);
            game.SetEdgeStability(EdgeStabilityMode.Vibe);
            game.SetAmbientOcclusion(false);
            game.SetWorkshopMaterials(true);
            game.SetGroundFinish(GroundFinishMode.Spec);
            game.World.GroundContact.Select(GroundContactMode.Spec);
            game.World.Foreground.Enabled = false;
            game.World.ShelterLight.Select(ShelterLightMode.Spec);
            game.World.PracticalLights.Mode = HarborPracticalMode.Vibe;

            var glow = game.World.NightGlow;
            int fixedSources = glow.Sources.Count;
            Require(fixedSources >= 3, $"Cottage and two fixed lanterns must register: {fixedSources}");
            var lamp = game.State.GrantGarden("garden_lantern");
            var bench = game.State.GrantGarden("garden_bench");
            var planter = game.State.GrantGarden(GardenCatalog.Planter);
            Require(game.State.PlaceGarden(lamp, new(-6.50f, 0, .37f), 0) &&
                game.State.PlaceGarden(bench, new(-7.02f, 0, -.27f), 0) &&
                game.State.PlaceGarden(planter, new(-5.92f, 0, -.28f), 1), "Set up the cottage yard");
            Weather(false);
            Require(glow.Sources.Count > fixedSources && game.World.GardenModel(lamp), "Placed lantern did not register");
            game.Warp(new Vector3(-4.98f, 0, -.74f));
            game.Player.rotation = Quaternion.Euler(0, 151, 0);
            FrameSubject(new Vector3(-5.36f, .95f, 1.07f), new(.69f, .99f, -1.47f), 2.42f);

            var canvas = GameObject.Find("Harbor HUD").GetComponent<Canvas>();
            canvas.enabled = false;
            // URP inherits the camera target texture format for its intermediate color.
            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGBHalf, RenderTextureReadWrite.Linear);
            glowDisplay = RenderTexture.GetTemporary(Screen.width, Screen.height, 0,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            var frames = new StringBuilder("view,urp_changed,spec_changed,urp_region,spec_region\n");
            try
            {
                HarborSceneLooks.SetFarmTime(13 * 60);
                yield return null;
                var daytime = GlowFrame(glow, HarborGlowMode.Off, target, reader);
                int dayVibe = CountChanged(daytime, GlowFrame(glow, HarborGlowMode.Vibe, target, reader), 4);
                int daySpec = CountChanged(daytime, GlowFrame(glow, HarborGlowMode.Spec, target, reader), 4);
                frames.AppendLine($"day,{dayVibe},{daySpec},0,0");
                Require(dayVibe == 0 && daySpec == 0 && !glow.BloomActive && glow.SelectiveStrength == 0f,
                    $"Glow affected daylight: {dayVibe}, {daySpec}");

                HarborSceneLooks.SetFarmTime(22 * 60);
                yield return null;
                CaptureGlow(glow, "courtyard-clear", new(-4.51f, 1.60f, 1.53f), target, reader, frames);
                VerifyBrightPropIsolation(glow, target, reader, frames);

                Weather(true);
                game.Warp(new Vector3(5.46f, 0, 1.33f));
                game.Player.rotation = Quaternion.Euler(0, 150, 0);
                FrameSubject(new(4.86f, 1.0f, 2.16f), new(.60f, .73f, -1.44f), 2.43f);
                yield return null;
                CaptureGlow(glow, "market-rain", new(4.06f, 1.84f, 2.24f), target, reader, frames);

                Weather(false);
                Require(game.State.PackGarden(lamp), "Pack the placed lantern");
                game.World.Refresh(game.State);
                Require(glow.Sources.Count == fixedSources, "Packing the lantern left a mask source behind");
                Require(game.State.PlaceGarden(lamp, new(.84f, 0, -4.84f), 0), "Place the lantern in the south yard");
                game.World.Refresh(game.State);
                Require(glow.Sources.Count > fixedSources, "Moving the lantern did not restore the source");
                Vector3 glass = lamp.position + Vector3.up * .66f;
                FrameSubject(glass, new(.62f, 1.10f, 1.32f), 1.08f);
                yield return null;
                VerifyGlowOcclusion(glow, glass, target, reader, frames);
            }
            finally
            {
                RenderTexture.ReleaseTemporary(target);
                RenderTexture.ReleaseTemporary(glowDisplay);
                glowDisplay = null;
                Destroy(reader);
                canvas.enabled = true;
            }

            File.WriteAllText(Path.Combine(path, "glow-frames.csv"), frames.ToString());
            if (HarborGame.Flag("-harbor-glow-timings"))
            {
                game.SetAmbientOcclusion(true);
                game.World.ShoreReflection.Select(ShoreReflectionMode.Spec);
                game.World.RiverMist.Mode = RiverMistMode.Spec;
                FrameFarm();
                var timing = MeasureFrames(GlowModes, glow.Select, startupFrames: 72);
                while (timing.MoveNext()) yield return timing.Current;
            }
            glow.Select(HarborGlowMode.Spec);
        }

        Color32[] GlowFrame(HarborNightGlow glow, HarborGlowMode mode, RenderTexture target,
            Texture2D reader, string name = null)
        {
            glow.Select(mode);
            return ReadFrame(target, reader, name, useCameraStack: true, display: glowDisplay);
        }

        void CaptureGlow(HarborNightGlow glow, string view, Vector3 nearGlass, RenderTexture target,
            Texture2D reader, StringBuilder frames)
        {
            var baseline = GlowFrame(glow, HarborGlowMode.Off, target, reader, view + "-off");
            var vibe = GlowFrame(glow, HarborGlowMode.Vibe, target, reader, view + "-vibe");
            var spec = GlowFrame(glow, HarborGlowMode.Spec, target, reader, view + "-spec");
            var center = eye.WorldToViewportPoint(nearGlass);
            int vibeChanged = CountChanged(baseline, vibe, 4);
            int specChanged = CountChanged(baseline, spec, 4);
            int vibeNear = GlowRegion(baseline, vibe, target, center, 94);
            int specNear = GlowRegion(baseline, spec, target, center, 94);
            string row = $"{view},{vibeChanged},{specChanged},{vibeNear},{specNear}";
            Debug.Log("SPROUT_NIGHT_GLOW_FRAME " + row);
            frames.AppendLine(row);
            Require(vibeChanged > 200 && specChanged > 200 && vibeNear > 30 && specNear > 30,
                "Both methods must add a visible halo around a fixture in " + view);
        }

        void VerifyBrightPropIsolation(HarborNightGlow glow, RenderTexture target, Texture2D reader,
            StringBuilder frames)
        {
            Vector3 center = new(.87f, .21f, 17f);
            var probe = GlowProbe(eye.ViewportToWorldPoint(center), new(.27f, .27f, .12f));
            var material = new Material(Resources.Load<Material>("HarborArt/Painted"));
            material.SetColor("_BaseColor", new Color(9f, 9f, 9f));
            probe.GetComponent<Renderer>().sharedMaterial = material;
            try
            {
                var baseline = GlowFrame(glow, HarborGlowMode.Off, target, reader);
                int vibe = GlowRegion(baseline, GlowFrame(glow, HarborGlowMode.Vibe, target, reader), target, center, 64);
                int spec = GlowRegion(baseline, GlowFrame(glow, HarborGlowMode.Spec, target, reader), target, center, 64);
                Debug.Log($"SPROUT_NIGHT_GLOW_PROBE bright_prop_urp={vibe} bright_prop_spec={spec}");
                frames.AppendLine($"bright-prop,0,0,{vibe},{spec}");
                Require(vibe > 100 && spec == 0, "The untargeted HDR prop should only bloom with brightness extraction");
            }
            finally
            {
                probe.SetActive(false);
                Destroy(probe);
                Destroy(material);
            }
        }

        void VerifyGlowOcclusion(HarborNightGlow glow, Vector3 lampGlass, RenderTexture target, Texture2D reader,
            StringBuilder frames)
        {
            var baseline = GlowFrame(glow, HarborGlowMode.Off, target, reader);
            int open = CountChanged(baseline, GlowFrame(glow, HarborGlowMode.Spec, target, reader), 4);
            if (open <= 150) GlowFrame(glow, HarborGlowMode.Spec, target, reader, "occlusion-open-debug");
            var cover = GlowProbe(lampGlass - eye.transform.forward * .58f, new(.70f, .75f, .11f));
            try
            {
                var covered = GlowFrame(glow, HarborGlowMode.Off, target, reader);
                int hidden = CountChanged(covered, GlowFrame(glow, HarborGlowMode.Spec, target, reader), 4);
                Debug.Log($"SPROUT_NIGHT_GLOW_OCCLUSION open={open} covered={hidden}");
                frames.AppendLine($"occlusion,0,{open},0,{hidden}");
                Require(open > 150 && hidden == 0, "Fully occluded glass must produce no mask or glow");
            }
            finally
            {
                cover.SetActive(false);
                Destroy(cover);
            }
        }

        GameObject GlowProbe(Vector3 center, Vector3 size)
        {
            var probe = GameObject.CreatePrimitive(PrimitiveType.Cube);
            probe.transform.SetPositionAndRotation(center, eye.transform.rotation);
            probe.transform.localScale = size;
            probe.GetComponent<Collider>().enabled = false;
            var renderer = probe.GetComponent<MeshRenderer>();
            renderer.sharedMaterial = Resources.Load<Material>("HarborArt/Painted");
            renderer.shadowCastingMode = ShadowCastingMode.Off;
            return probe;
        }

        static int GlowRegion(Color32[] baseline, Color32[] enabled, RenderTexture target, Vector3 viewport, int radius)
        {
            int x = Mathf.RoundToInt(viewport.x * target.width);
            int y = Mathf.RoundToInt(viewport.y * target.height);
            int changed = 0;
            for (int row = Mathf.Max(0, y - radius); row < Mathf.Min(target.height, y + radius); row++)
            for (int col = Mathf.Max(0, x - radius); col < Mathf.Min(target.width, x + radius); col++)
            {
                int pixel = row * target.width + col;
                if (ColorChanged(baseline[pixel], enabled[pixel], 4)) changed++;
            }
            return changed;
        }
    }
}
