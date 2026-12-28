using System;
using System.Collections;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy
    {
        static readonly BankMode[] BankModes = { BankMode.Original, BankMode.Vibe, BankMode.Spec };

        IEnumerator RunBankStudy()
        {
            PrepareStudy();
            HarborLighting.Apply(true);
            game.SelectSceneLook("storybook", false);
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            HarborSceneLooks.SetRelief(true);
            game.World.GroundContact.Select(GroundContactMode.Spec);
            game.World.ShoreReflection.Select(ShoreReflectionMode.Spec);
            game.SetWorkshopMaterials(true);
            game.SetEdgeStability(EdgeStabilityMode.Spec);
            game.Hud.Close();
            GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;
            HarborSceneLooks.SetFarmTime(12.5f * 60f);

            var bank = game.World.Bank;
            float waterY = bank.WaterHeight;
            Require(Mathf.Abs(GameObject.Find("River").transform.position.y - waterY) < .001f,
                "The river diverged from the height used to bake the shoreline");

            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            var frames = new StringBuilder("view,mode,changed_rgb6,bank_triangles\n");
            var overhead = new Vector3(6.4f, 12.5f, -15);
            var bankAngle = new Vector3(.93f, .91f, -1.22f);
            try
            {
                Weather(false);
                game.Warp(new Vector3(7.16f, 0, -.82f));
                game.Player.rotation = Quaternion.Euler(0, 153, 0);

                FrameSubject(new Vector3(.82f, .72f, .79f), overhead, 5.79f);
                yield return null;
                CaptureBank("farm-clear", bank, target, reader, frames);
                FrameSubject(new Vector3(8.41f, .36f, -.66f), bankAngle, 2.75f);
                yield return null;
                CaptureBank("bank-clear", bank, target, reader, frames);
                VerifyRiverDepth(bank, target, reader);

                Weather(true);
                yield return null;
                CaptureBank("bank-rain", bank, target, reader, frames);
            }
            finally
            {
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }
            File.WriteAllText(Path.Combine(path, "bank-frames.csv"), frames.ToString());

            var measurement = MeasureFrames(BankModes, bank.Select, blocks: 2, startupFrames: 75);
            while (measurement.MoveNext()) yield return measurement.Current;
        }

        void CaptureBank(string view, HarborBank bank, RenderTexture target, Texture2D reader, StringBuilder frames)
        {
            Color32[] original = null;
            Color32[] vibe = null;
            foreach (var mode in BankModes)
            {
                bank.Select(mode);
                game.World.ShoreReflection.Refresh(true);
                // The shore is scenery. The established ledge stays safe to walk along.
                Require(Physics.Raycast(new Vector3(7.25f, .45f, -.82f), Vector3.down, out var hit, .60f) &&
                    hit.collider.name == "Grass collision" && Mathf.Abs(hit.point.y) < .025f,
                    $"The playable shelf lost its walking surface in {mode}");

                var frame = ReadFrame(target, reader, $"{view}-{mode.ToString().ToLowerInvariant()}");
                if (mode == BankMode.Original) original = frame;
                if (mode == BankMode.Vibe) vibe = frame;
                int changed = CountChanged(frame, original, 6);
                if (mode != BankMode.Original)
                    Require(changed > 3000, $"{view}: no readable shoreline change for {mode}: {changed}");
                if (mode == BankMode.Spec)
                    Require(CountChanged(frame, vibe, 6) > 3000, $"{view}: both shoreline profiles look the same");
                uint triangles = bank.ActiveMesh.GetIndexCount(0) / 3;
                frames.AppendLine($"{view},{mode},{changed},{triangles}");
                Debug.Log($"SPROUT_BANK_FRAME view={view} mode={mode} changed={changed} triangles={triangles}");
            }
        }

        void VerifyRiverDepth(HarborBank bank, RenderTexture target, Texture2D reader)
        {
            bank.Select(BankMode.Spec);
            Require(bank.ActiveDepth.format == TextureFormat.R8,
                $"The bed depth should use one 8-bit channel, got {bank.ActiveDepth.format}");
            Shader.SetGlobalFloat(ShoreMaskProbe, 2);
            try
            {
                var pixels = ReadFrame(target, reader);
                byte DepthCode(float x)
                {
                    var screen = eye.WorldToScreenPoint(new Vector3(x, bank.WaterHeight, -.7f));
                    int px = Mathf.Clamp((int)screen.x, 0, reader.width - 1);
                    int py = Mathf.Clamp((int)screen.y, 0, reader.height - 1);
                    var pixel = pixels[py * reader.width + px];
                    Require(Mathf.Abs(pixel.r - pixel.g) <= 2 && Mathf.Abs(pixel.r - pixel.b) <= 2,
                        $"The depth probe at x={x} was occluded by land");
                    return pixel.r;
                }

                int shelf = DepthCode(9.24f), slope = DepthCode(9.75f), pool = DepthCode(11.12f);
                Require(shelf > 26 && shelf < 157 && slope > shelf + 41 && pool >= 244,
                    $"Depth must increase outward from the wet shelf: {shelf}, {slope}, {pool}");
                Debug.Log($"SPROUT_BANK_DEPTH texture={bank.ActiveDepth.width}x{bank.ActiveDepth.height} format={bank.ActiveDepth.format} shelf={shelf} slope={slope} pool={pool}");
            }
            finally
            {
                Shader.SetGlobalFloat(ShoreMaskProbe, 0);
            }
        }
    }
}
