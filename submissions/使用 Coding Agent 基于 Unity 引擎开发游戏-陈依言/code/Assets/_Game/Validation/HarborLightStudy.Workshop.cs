using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy
    {
        static readonly int WorkshopProbe = Shader.PropertyToID("_HarborWorkshopProbe");
        static readonly string[] WorkshopRoles = { "other", "timber", "linen", "lime", "terracotta" };
        readonly StringBuilder workshopPhotos = new("view,material,pixels,changed_rgb4,darker_y4,brighter_y4,mean_before_y,mean_after_y\n");

        IEnumerator RunWorkshopStudy()
        {
            PrepareStudy();
            game.SelectSceneLook("storybook", false);
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            HarborSceneLooks.SetRelief(true);
            game.World.GroundContact.Select(GroundContactMode.Spec);
            game.World.ShelterLight.Select(ShelterLightMode.Spec);
            Require(game.World.ShelterLight.LoadedSpecBake, "The build did not include the prepared shelter texture");
            game.SetCharacterFinish(CharacterFinishMode.Spec);
            game.SetGlazeFinish(GlazeFinishMode.Off);
            game.SetGroundFinish(GroundFinishMode.Off);
            game.SetWorkshopMaterials(false);

            game.Hud.Open(ScreenPanel.SceneLooks);
            var clicks = new List<RaycastResult>();
            var pointer = new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left };
            foreach (bool expected in new[] { true, false })
            {
                yield return null;
                var row = GameObject.Find("场景材质")?.GetComponent<Button>();
                Require(row && row.interactable, "Missing scenery material control");
                row.GetComponentInParent<ScrollRect>().verticalNormalizedPosition = 0;
                Canvas.ForceUpdateCanvases();
                var rect = (RectTransform)row.transform;
                pointer.position = RectTransformUtility.WorldToScreenPoint(null, rect.TransformPoint(rect.rect.center));
                EventSystem.current.RaycastAll(pointer, clicks);
                Require(clicks.Count > 0 && clicks[0].gameObject.GetComponentInParent<Button>() == row,
                    "The scenery material control is clipped");
                ExecuteEvents.ExecuteHierarchy(clicks[0].gameObject, pointer, ExecuteEvents.pointerClickHandler);
                Require(game.WorkshopMaterials == expected, "Scenery material switch did not affect rendering");
            }
            game.Hud.Close();
            GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;

            // The debug render requests need a fixed AO contribution for exact difference checks.
            int relief = Shader.PropertyToID("_HarborLightRelief");
            float saved = Shader.GetGlobalFloat(relief);
            Shader.SetGlobalFloat(relief, 0);
            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            var eave = new Vector3(-4.99f, 1.44f, 2.94f);
            var stall = new Vector3(5.17f, 1.41f, 2.98f);
            var angle = new Vector3(.62f, .78f, -1f);
            try
            {
                Weather(false);
                FrameSubject(eave, angle, 2.43f);
                yield return null;
                CaptureWorkshop("cottage-clear", target, reader, 1, 3, 4);
                Weather(true);
                yield return null;
                CaptureWorkshop("cottage-rain", target, reader, 1, 3, 4);
                FrameSubject(eave, new Vector3(-.78f, .67f, -1f), 2.43f);
                yield return null;
                CaptureWorkshop("cottage-rain-side", target, reader, 1, 3, 4);

                game.SelectSceneLook("wuthering", false);
                FrameSubject(stall, angle, 1.97f);
                yield return null;
                CaptureWorkshop("stall-rain", target, reader, 1, 2);
                Weather(false);
                yield return null;
                CaptureWorkshop("stall-clear", target, reader, 1, 2);
            }
            finally
            {
                Shader.SetGlobalFloat(relief, saved);
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }

            File.WriteAllText(Path.Combine(path, "materials-frames.csv"), workshopPhotos.ToString());
            game.SetEdgeStability(EdgeStabilityMode.Spec);
            game.World.CharacterLines.Select(CharacterLineMode.Spec);
            FrameFarm();
            var measure = MeasureFrames(new[] { false, true }, game.SetWorkshopMaterials, blocks: 2, startupFrames: 65);
            while (measure.MoveNext()) yield return measure.Current;
        }

        void CaptureWorkshop(string view, RenderTexture target, Texture2D reader, params int[] required)
        {
            int frame = Time.frameCount;
            game.SetWorkshopMaterials(false);
            var before = ReadFrame(target, reader, view + "-off");
            var ids = ReadPaintProbe(WorkshopProbe, target, reader);
            game.SetWorkshopMaterials(true);
            var after = ReadFrame(target, reader, view + "-on");
            var counts = new int[WorkshopRoles.Length];
            var changed = new int[counts.Length];
            var darkened = new int[counts.Length];
            var brightened = new int[counts.Length];
            var beforeY = new long[counts.Length];
            var afterY = new long[counts.Length];
            for (int i = 0; i < before.Length; i++)
            {
                byte role = PortraitRole(ids[i]);
                counts[role]++;
                int a = Luma(before[i]), b = Luma(after[i]);
                beforeY[role] += a;
                afterY[role] += b;
                if (a - b >= 400) darkened[role]++;
                if (b - a >= 400) brightened[role]++;
                if (ColorChanged(before[i], after[i], 4)) changed[role]++;
            }

            foreach (int role in required)
                Require(counts[role] > 800 && changed[role] > 60,
                    $"Missing material response in {view}/{WorkshopRoles[role]}: {changed[role]}/{counts[role]}");
            Require(changed[0] == 0, $"The scenery finish changed {changed[0]} unmarked pixels in {view}");
            for (int role = 0; role < counts.Length; role++)
            {
                if (counts[role] == 0) continue;
                double scale = 100.0 * counts[role];
                workshopPhotos.AppendLine(FormattableString.Invariant(
                    $"{view},{WorkshopRoles[role]},{counts[role]},{changed[role]},{darkened[role]},{brightened[role]},{beforeY[role]/scale:F4},{afterY[role]/scale:F4}"));
            }
            game.SetWorkshopMaterials(false);
            var restored = ReadFrame(target, reader);
            for (int i = 0; i < before.Length; i++)
                Require(!ColorChanged(before[i], restored[i], 4), "Scenery material state could not be restored");
            Require(Time.frameCount == frame, "Scenery material comparison advanced the game clock");
            Debug.Log($"SPROUT_WORKSHOP_FRAME view={view} timber={changed[1]} linen={changed[2]} lime={changed[3]} tile={changed[4]} other={changed[0]}");
        }
    }
}
