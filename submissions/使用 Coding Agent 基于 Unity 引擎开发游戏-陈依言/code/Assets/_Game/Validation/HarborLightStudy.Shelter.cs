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
        static readonly ShelterLightMode[] ShelterModes = { ShelterLightMode.Off, ShelterLightMode.Vibe, ShelterLightMode.Spec };
        readonly StringBuilder shelterPhotos = new("view,mode,changed_rgb4,darker_y4,brighter_y4,mean_y_delta,farmer_pixels,farmer_darker_y4,farmer_y_delta\n");

        IEnumerator RunShelterStudy()
        {
            PrepareStudy();
            var field = game.World.ShelterLight;
            field.Select(ShelterLightMode.Off);
            game.SetWorkshopMaterials(false);
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            HarborSceneLooks.SetRelief(true);
            game.World.GroundContact.Select(GroundContactMode.Spec);
            game.SetCharacterFinish(CharacterFinishMode.Spec);
            game.SelectSceneLook("storybook", false);

            var ceiling = new[] { new HarborSkyOccluder(new Vector3(-96, .6f, -96), new Vector3(96, .8f, 96)) };
            foreach (var mode in new[] { ShelterLightMode.Vibe, ShelterLightMode.Spec })
            {
                Func<Vector3, IReadOnlyList<HarborSkyOccluder>, Vector4> evaluate = mode == ShelterLightMode.Vibe
                    ? VibeShelterProbe.Evaluate : SpecShelterProbe.Evaluate;
                var under = evaluate(Vector3.zero, ceiling);
                var above = evaluate(Vector3.up, ceiling);
                Require(above == Vector4.zero && under.x + under.z > .85f, "A roof sample is on the wrong side");
                if (mode == ShelterLightMode.Spec)
                    Require(Mathf.Abs(under.x - under.z) < .12f, "The blocked sky shaded a downward normal");
                Debug.Log(FormattableString.Invariant(
                    $"SPROUT_SHELTER_ROOF mode={mode} up={Mathf.Clamp01(under.x + under.z):F4} down={Mathf.Clamp01(under.x - under.z):F4} above={above.x:F4}"));
            }

            game.Hud.Open(ScreenPanel.SceneLooks);
            var clicks = new List<RaycastResult>();
            var pointer = new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left };
            foreach (var expected in new[] { ShelterLightMode.Spec, ShelterLightMode.Off })
            {
                yield return null;
                var row = GameObject.Find("檐下光照")?.GetComponent<Button>();
                Require(row && row.interactable, "Missing shelter light control");
                row.GetComponentInParent<ScrollRect>().verticalNormalizedPosition = 0;
                Canvas.ForceUpdateCanvases();
                var rect = (RectTransform)row.transform;
                pointer.position = RectTransformUtility.WorldToScreenPoint(null, rect.TransformPoint(rect.rect.center));
                EventSystem.current.RaycastAll(pointer, clicks);
                Require(clicks.Count > 0 && clicks[0].gameObject.GetComponentInParent<Button>() == row,
                    "Shelter light control is clipped");
                ExecuteEvents.ExecuteHierarchy(clicks[0].gameObject, pointer, ExecuteEvents.pointerClickHandler);
                Require(field.Mode == expected, "The shelter light control did not update the scene");
            }
            game.Hud.Close();
            GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;

            int relief = Shader.PropertyToID("_HarborLightRelief");
            float savedRelief = Shader.GetGlobalFloat(relief);
            // The URP AO pass changes its noise offset on repeated camera requests.
            Shader.SetGlobalFloat(relief, 0);
            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            var angle = new Vector3(.66f, .62f, -1f);
            var forward = Vector3.ProjectOnPlane(angle, Vector3.up);
            try
            {
                Weather(false);
                game.Warp(new Vector3(-5.10f, 0, 1.28f));
                game.Player.rotation = Quaternion.LookRotation(forward);
                FrameSubject(new Vector3(-5.08f, 1.30f, 1.66f), angle, 2.19f);
                yield return null;
                CaptureShelter("eave-clear", target, reader, actor: true);
                Weather(true);
                yield return null;
                CaptureShelter("eave-rain", target, reader, actor: true);

                game.Warp(new Vector3(-2.88f, 0, 2.91f));
                game.Player.rotation = Quaternion.LookRotation(new Vector3(.35f, 0, -.87f));
                FrameSubject(new Vector3(-3.19f, 1.30f, 2.92f), new Vector3(1.0f, .56f, -.82f), 1.97f);
                yield return null;
                CaptureShelter("eave-side-rain", target, reader, actor: true);

                Weather(false);
                game.Warp(new Vector3(4.81f, 0, 2.14f));
                game.Player.rotation = Quaternion.LookRotation(forward);
                FrameSubject(new Vector3(4.95f, 1.24f, 2.67f), angle, 2.34f);
                yield return null;
                CaptureShelter("market-clear", target, reader, actor: true);
                Weather(true);
                yield return null;
                CaptureShelter("market-rain", target, reader, actor: true);

                int delivered = game.State.deliveryDay;
                try
                {
                    game.State.deliveryDay = game.State.day;
                    game.World.Refresh(game.State);
                    Require(!game.World.Awning.gameObject.activeInHierarchy, "The stall is still open");
                    // Look straight across the stall so the other registered site is outside the rays.
                    FrameSubject(new Vector3(5.03f, 1.24f, 2.56f), new Vector3(0, .73f, -1), 1.82f);
                    yield return null;
                    CaptureShelter("market-closed", target, reader, expectChange: false, expectedActive: 1);
                }
                finally
                {
                    game.State.deliveryDay = delivered;
                    game.World.Refresh(game.State);
                }

                game.Warp(new Vector3(.15f, 0, -2.8f));
                FrameSubject(new Vector3(.52f, .42f, -2.70f), new Vector3(0, .9f, -1), .92f);
                yield return null;
                CaptureShelter("open-field", target, reader, expectChange: false);
            }
            finally
            {
                Shader.SetGlobalFloat(relief, savedRelief);
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }

            File.WriteAllText(Path.Combine(path, "shelter-frames.csv"), shelterPhotos.ToString());
            var bakes = new StringBuilder("mode,milliseconds,texture_bytes,prepared_in_editor\n");
            foreach (var mode in new[] { ShelterLightMode.Vibe, ShelterLightMode.Spec })
            {
                bool loaded = mode == ShelterLightMode.Spec && field.LoadedSpecBake;
                var entry = FormattableString.Invariant($"{mode},{field.BakeMilliseconds(mode):F3},{field.AtlasBytes},{loaded}");
                bakes.AppendLine(entry);
                Debug.Log("SPROUT_SHELTER_BAKE " + entry);
            }
            File.WriteAllText(Path.Combine(path, "shelter-bakes.csv"), bakes.ToString());
            Require(field.AtlasBytes <= 96 * 1024, "Shelter field allocation exceeds the farm budget");

            game.SetEdgeStability(EdgeStabilityMode.Spec);
            game.World.CharacterLines.Select(CharacterLineMode.Spec);
            game.Warp(new Vector3(4.81f, 0, 2.14f));
            FrameSubject(new Vector3(4.95f, 1.24f, 2.67f), angle, 3.06f);
            var measure = MeasureFrames(ShelterModes, field.Select, blocks: 2, startupFrames: 80);
            while (measure.MoveNext()) yield return measure.Current;
            field.Select(ShelterLightMode.Off);
        }

        void CaptureShelter(string view, RenderTexture target, Texture2D reader, bool expectChange = true,
                            bool actor = false, int expectedActive = 2)
        {
            var field = game.World.ShelterLight;
            int frame = Time.frameCount;
            field.Select(ShelterLightMode.Off);
            var original = ReadFrame(target, reader, expectChange ? view + "-off" : null);
            var ids = actor ? ReadPaintProbe(PortraitProbe, target, reader) : null;
            var floor = eye.WorldToScreenPoint(game.Player.position);
            var crown = eye.WorldToScreenPoint(game.Player.position + Vector3.up * 1.92f);
            float margin = target.height / (eye.orthographicSize * 2f) * .56f;
            var patch = Rect.MinMaxRect(floor.x - margin, floor.y - margin, floor.x + margin, crown.y + margin);
            var farmer = new bool[original.Length];
            if (actor)
            {
                for (int i = 0; i < farmer.Length; i++)
                    farmer[i] = PortraitRole(ids[i]) > 0 && patch.Contains(new Vector2(i % target.width, i / target.width));
            }
            foreach (var mode in new[] { ShelterLightMode.Vibe, ShelterLightMode.Spec })
            {
                field.Select(mode);
                Require(field.ActiveCount == expectedActive, $"Active shelter volume mismatch in {view}");
                var pixels = ReadFrame(target, reader, expectChange ? view + "-" + mode.ToString().ToLowerInvariant() : null);
                int changed = 0, darkened = 0, brightened = 0, actorSamples = 0, actorDarkened = 0;
                long total = 0, actorTotal = 0;
                for (int i = 0; i < pixels.Length; i++)
                {
                    int delta = Luma(pixels[i]) - Luma(original[i]);
                    if (ColorChanged(pixels[i], original[i], 4)) changed++;
                    if (delta <= -400) darkened++;
                    if (delta >= 400) brightened++;
                    total += delta;
                    if (farmer[i])
                    {
                        actorTotal += delta;
                        if (delta <= -400) actorDarkened++;
                        actorSamples++;
                    }
                }
                double mean = total / (100.0 * pixels.Length);
                double actorMean = actorSamples == 0 ? 0 : actorTotal / (100.0 * actorSamples);
                shelterPhotos.AppendLine(FormattableString.Invariant(
                    $"{view},{mode},{changed},{darkened},{brightened},{mean:F4},{actorSamples},{actorDarkened},{actorMean:F4}"));
                Debug.Log(FormattableString.Invariant(
                    $"SPROUT_SHELTER_FRAME view={view} mode={mode} changed={changed} darker={darkened} farmer={actorDarkened}/{actorSamples} mean={actorMean:F3} active={field.ActiveCount}"));
                if (expectChange)
                {
                    Require(changed > 500 && darkened > 100, "Shelter lighting is imperceptible in " + view);
                    if (actor)
                        Require(actorSamples > 1500, "Farmer material IDs are missing in " + view);
                    if (view is "eave-side-rain" or "market-rain")
                        Require(actorDarkened > 100, "The sheltered farmer received no visible local lighting in " + view);
                }
                else
                    Require(changed == 0, "The field shaded an open or disabled area in " + view);
            }
            field.Select(ShelterLightMode.Off);
            var restored = ReadFrame(target, reader);
            for (int i = 0; i < original.Length; i++)
                Require(!ColorChanged(restored[i], original[i], 4), "Shelter lighting left a visible residue in " + view);
            Require(frame == Time.frameCount, "Shelter comparison advanced the game clock");
        }
    }
}
