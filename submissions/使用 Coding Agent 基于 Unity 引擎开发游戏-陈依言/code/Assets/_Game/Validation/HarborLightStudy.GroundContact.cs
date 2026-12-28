using System;
using System.Collections;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using System.Collections.Generic;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy
    {
        enum GroundLight { Original, Relief, Vibe, Spec }

        readonly StringBuilder groundPhotos = new("view,mode,frame,changed_rgb4,luma_down_4,luma_up_4,mean_luma_delta,p95_abs_luma_delta\n");
        readonly Vector3 groundAngle = new(6.4f, 12.5f, -15f);

        IEnumerator RunGroundStudy()
        {
            PrepareStudy();
            var contacts = game.World.GroundContact;
            contacts.Select(GroundContactMode.Original);
            HarborSceneLooks.SetRelief(false);
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            Require(contacts.Stamps.Count > 20, "Static footprint data did not reach the farm");
            Debug.Log($"SPROUT_GROUND_REGION stamps={contacts.Stamps.Count} meadowMin={contacts.Meadow.bounds.min} meadowMax={contacts.Meadow.bounds.max}");

            game.Hud.Open(ScreenPanel.SceneLooks);
            var clicks = new List<RaycastResult>();
            var pointer = new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left };
            foreach (var expected in new[] { GroundContactMode.Spec, GroundContactMode.Original })
            {
                yield return null;
                var row = GameObject.Find("接地阴影")?.GetComponent<Button>();
                Require(row && row.interactable, "Missing ground-contact toggle");
                var scroll = row.GetComponentInParent<ScrollRect>();
                if (scroll) scroll.verticalNormalizedPosition = 0;
                Canvas.ForceUpdateCanvases();
                var rect = (RectTransform)row.transform;
                pointer.position = RectTransformUtility.WorldToScreenPoint(null, rect.TransformPoint(rect.rect.center));
                EventSystem.current.RaycastAll(pointer, clicks);
                Require(clicks.Count > 0 && clicks[0].gameObject.GetComponentInParent<Button>() == row,
                    "The ground-contact toggle is clipped");
                ExecuteEvents.ExecuteHierarchy(clicks[0].gameObject, pointer, ExecuteEvents.pointerClickHandler);
                Require(contacts.Mode == expected, "Ground-contact preference did not change the live mode");
            }
            game.Hud.Close();
            GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;

            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24, RenderTextureFormat.ARGB32,
                RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            try
            {
                Weather(false);
                FrameFarm();
                yield return null;
                CaptureGround("farm-clear", target, reader);
                Weather(true);
                yield return null;
                CaptureGround("farm-rain", target, reader);
                FrameSubject(game.World.ChickenYard.ViewCenter, groundAngle, 1.55f);
                CaptureGround("ranch-rain", target, reader, testReceiver: true);
                Weather(false);
                yield return null;
                CaptureGround("ranch-clear", target, reader);
                Weather(true);
                FrameSubject(new Vector3(-5.01f, .91f, 2.39f), groundAngle, 2.16f);
                yield return null;
                CaptureGround("cottage-rain", target, reader);
                game.SelectSceneLook("planet-spec", false);
                FrameSubject(new Vector3(4.66f, .73f, 2.5f), groundAngle, 2.13f);
                yield return null;
                CaptureGround("market-rain", target, reader);
            }
            finally
            {
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }

            File.WriteAllText(Path.Combine(path, "ground-frames.csv"), groundPhotos.ToString());
            game.SelectSceneLook("storybook", false);
            FrameFarm();
            var measure = MeasureFrames(new[] { GroundLight.Original, GroundLight.Relief, GroundLight.Vibe, GroundLight.Spec },
                SetGroundLight, blocks: 2, startupFrames: 80);
            while (measure.MoveNext()) yield return measure.Current;
            SetGroundLight(GroundLight.Original);
        }

        void SetGroundLight(GroundLight mode)
        {
            HarborSceneLooks.SetRelief(mode != GroundLight.Original);
            game.World.GroundContact.Select(mode switch
            {
                GroundLight.Vibe => GroundContactMode.Vibe,
                GroundLight.Spec => GroundContactMode.Spec,
                _ => GroundContactMode.Original
            });
        }

        void CaptureGround(string view, RenderTexture target, Texture2D reader, bool testReceiver = false)
        {
            int frame = Time.frameCount;
            var contacts = game.World.GroundContact;
            SetGroundLight(GroundLight.Original);
            var original = ReadFrame(target, reader, view + "-original");
            contacts.Original.gameObject.SetActive(false);
            var bare = ReadFrame(target, reader);
            contacts.Original.gameObject.SetActive(true);
            RecordGroundDelta(view, "OriginalStatic", bare, original, frame);

            foreach (GroundContactMode mode in new[] { GroundContactMode.Vibe, GroundContactMode.Spec })
            {
                contacts.Select(mode);
                var pixels = ReadFrame(target, reader, view + "-" + mode.ToString().ToLowerInvariant());
                int changed = RecordGroundDelta(view, mode.ToString(), bare, pixels, frame);
                if (mode == GroundContactMode.Spec)
                    Require(changed > 300, "The baked ground field is imperceptible in " + view);
            }

            SetGroundLight(GroundLight.Relief);
            var relief = ReadFrame(target, reader, view + "-relief");
            RecordGroundDelta(view, "ReliefOnly", original, relief, frame);
            SetGroundLight(GroundLight.Spec);
            var finished = ReadFrame(target, reader, view + "-finished");
            RecordGroundDelta(view, "Combined", original, finished, frame);

            SetGroundLight(GroundLight.Original);
            var restored = ReadFrame(target, reader);
            Require(Time.frameCount == frame && RecordGroundDelta(view, "Restored", original, restored, frame) == 0,
                "Ground lighting could not restore the original frame in " + view);

            if (!testReceiver) return;
            SetGroundLight(GroundLight.Relief);
            Shader.SetGlobalFloat("_HarborLightRelief", 0);
            var noScreenOcclusion = ReadFrame(target, reader);
            Shader.SetGlobalFloat("_HarborLightRelief", 1);
            var withScreenOcclusion = ReadFrame(target, reader);
            int screenOcclusion = RecordGroundDelta(view, "ScreenOcclusionOnly", noScreenOcclusion, withScreenOcclusion, frame);
            Debug.Log($"SPROUT_GROUND_SSAO pixels={screenOcclusion} params={Shader.GetGlobalVector("_AmbientOcclusionParam")}");
            Require(screenOcclusion > 300, "The PC painted surfaces did not receive screen-space occlusion");
            SetGroundLight(GroundLight.Original);

            var block = new MaterialPropertyBlock();
            contacts.Select(GroundContactMode.Spec);
            contacts.Meadow.GetPropertyBlock(block);
            var field = block.GetTexture("_HarborGroundField");
            Require(field && field is Texture2D tex && tex.format == TextureFormat.R8
                && tex.width * tex.height <= 512 * 1024, "The receiver does not have a compact linear R8 mask");
            Debug.Log($"SPROUT_GROUND_TEXTURE size={field.width}x{field.height} format=R8 bytes={field.width * field.height}");
            contacts.Select(GroundContactMode.Original);

            contacts.Meadow.forceRenderingOff = true;
            try
            {
                contacts.Original.gameObject.SetActive(false);
                var noReceiver = ReadFrame(target, reader);
                contacts.Select(GroundContactMode.Vibe);
                var vibePixels = ReadFrame(target, reader);
                RecordGroundDelta(view, "VibeWithoutMeadow", noReceiver, vibePixels, frame);
                contacts.Select(GroundContactMode.Spec);
                var specPixels = ReadFrame(target, reader);
                Require(RecordGroundDelta(view, "SpecWithoutMeadow", noReceiver, specPixels, frame) == 0,
                    "The baked mask darkened an object other than the meadow");
            }
            finally
            {
                contacts.Select(GroundContactMode.Original);
                contacts.Original.gameObject.SetActive(true);
                contacts.Meadow.forceRenderingOff = false;
            }
        }

        int RecordGroundDelta(string view, string mode, Color32[] baseline, Color32[] frame, int frameNumber)
        {
            int changed = 0, lower = 0, higher = 0;
            long summedLuma = 0;
            var distribution = new int[256];
            for (int i = 0; i < frame.Length; i++)
            {
                if (ColorChanged(baseline[i], frame[i], 4)) changed++;
                int delta = Luma(frame[i]) - Luma(baseline[i]);
                summedLuma += delta;
                if (delta < -400) lower++;
                if (delta > 400) higher++;
                if (Mathf.Abs(delta) > 400) distribution[Mathf.Min(255, Mathf.Abs(delta) / 100)]++;
            }
            int significant = lower + higher;
            int percentileRank = Mathf.CeilToInt(significant * .95f);
            int p95 = 0;
            if (percentileRank > 0)
            {
                int cumulative = 0;
                for (p95 = 4; p95 < distribution.Length; p95++)
                {
                    cumulative += distribution[p95];
                    if (cumulative >= percentileRank) break;
                }
            }
            groundPhotos.AppendLine(FormattableString.Invariant(
                $"{view},{mode},{frameNumber},{changed},{lower},{higher},{summedLuma/(100.0*frame.Length):F4},{p95}"));
            Debug.Log($"SPROUT_GROUND_FRAME view={view} mode={mode} changed={changed} lumaDown={lower} lumaUp={higher} p95={p95}");
            return changed;
        }
    }
}
