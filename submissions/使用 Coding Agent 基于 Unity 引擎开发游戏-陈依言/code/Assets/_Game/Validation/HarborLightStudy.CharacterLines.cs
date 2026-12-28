using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.Rendering;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy
    {
        static readonly CharacterLineMode[] LineModes = { CharacterLineMode.Off, CharacterLineMode.Vibe, CharacterLineMode.Spec };
        readonly StringBuilder lineFrames =
            new("view,mode,frame,actor_mask_pixels,actor_boundary_pixels,changed_pixels,outer_band_pixels,inner_band_pixels,interior_pixels,occlusion_edge_pixels,unrelated_pixels,fully_occluded_changed\n");
        readonly Vector3 portraitAngle = new(.54f, .38f, -1f);

        IEnumerator RunCharacterLineStudy()
        {
            PrepareStudy();
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Original);
            Require(game.SelectSceneLook("storybook", false), "Missing the storybook look");
            var lines = game.World.CharacterLines;
            lines.Select(CharacterLineMode.Off);
            Weather(false);
            FrameFarm();

            game.Hud.Open(ScreenPanel.SceneLooks);
            var hits = new List<RaycastResult>();
            var pointer = new PointerEventData(EventSystem.current) { button = PointerEventData.InputButton.Left };
            foreach (var mode in new[] { CharacterLineMode.Spec, CharacterLineMode.Off })
            {
                yield return null;
                var row = GameObject.Find("角色描边")?.GetComponent<Button>();
                Require(row && row.interactable, "Missing character line toggle");
                var rect = (RectTransform)row.transform;
                RevealLookControl(rect);
                pointer.position = RectTransformUtility.WorldToScreenPoint(null, rect.TransformPoint(rect.rect.center));
                EventSystem.current.RaycastAll(pointer, hits);
                Require(hits.Count > 0 && hits[0].gameObject.GetComponentInParent<Button>() == row,
                    "The character line toggle is clipped");
                ExecuteEvents.ExecuteHierarchy(hits[0].gameObject, pointer, ExecuteEvents.pointerClickHandler);
                Require(lines.Mode == mode, "The character line toggle did not change actual renderer mode");
            }
            game.Hud.Close();
            GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;

            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            try
            {
                yield return null;
                CaptureCharacterLines("farm-clear", target, reader);

                var player = game.Player;
                player.rotation = Quaternion.LookRotation(Vector3.ProjectOnPlane(portraitAngle, Vector3.up));
                FrameSubject(player.position + Vector3.up * .80f, portraitAngle, 1.28f);
                CaptureCharacterLines("farmer-clear", target, reader);
                Weather(true);
                Require(game.World.AruRainHat.gameObject.activeSelf && !game.World.AruDryCap.gameObject.activeSelf,
                    "The dry cap must not intersect the rain hat");
                CaptureCharacterLines("farmer-rain", target, reader);

                var merchant = game.World.Aru;
                merchant.rotation = player.rotation;
                FrameSubject(merchant.position + Vector3.up * .77f, portraitAngle, 1.37f);
                CaptureCharacterLines("aru-rain", target, reader, checkOcclusion: true);
                merchant.rotation *= Quaternion.Euler(0, 43f, 0);
                // Let the receiving arm evaluate its new parent transform before the same-frame comparisons.
                yield return null;
                CaptureCharacterLines("aru-rain-turn", target, reader);
                merchant.rotation = player.rotation;
                Weather(false);
                yield return null;
                Require(!game.World.AruRainHat.gameObject.activeSelf && game.World.AruDryCap.gameObject.activeSelf,
                    "The dry cap did not return after rain");
                CaptureCharacterLines("aru-clear", target, reader);

                Weather(true);
                game.SelectSceneLook("wuthering", false);
                var access = game.World.ChickenYard.Access;
                game.Warp(access + Vector3.left * 1.34f + Vector3.forward * .43f);
                player.rotation = Quaternion.LookRotation(Vector3.ProjectOnPlane(portraitAngle, Vector3.up));
                FrameSubject(player.position + Vector3.up * .70f, portraitAngle, 1.48f);
                CaptureCharacterLines("ranch-rail", target, reader);
            }
            finally
            {
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }
            File.WriteAllText(Path.Combine(path, "line-frames.csv"), lineFrames.ToString());

            game.Warp(new Vector3(-1.86f, 0, -.79f));
            game.SelectSceneLook("storybook", false);
            FrameFarm();
            var measure = MeasureFrames(LineModes, lines.Select, blocks: 2, startupFrames: 80);
            while (measure.MoveNext()) yield return measure.Current;
            lines.Select(CharacterLineMode.Off);
        }

        void CaptureCharacterLines(string view, RenderTexture target, Texture2D reader, bool checkOcclusion = false)
        {
            var lines = game.World.CharacterLines;
            int frame = Time.frameCount;
            lines.Select(CharacterLineMode.Off);
            var source = lines.Surfaces.Select(s => s.Renderer).ToArray();
            var projection = ReadCharacterProjection(source, target, reader);
            var opening = ReadFrame(target, reader);
            Color32[] empty;
            // Keep the characters' shadows in this frame so the mask tracks their paint and not their cast shadows.
            var savedModes = source.Select(r => (r.shadowCastingMode, r.forceRenderingOff)).ToArray();
            try
            {
                foreach (var surface in source)
                {
                    if (surface.shadowCastingMode == ShadowCastingMode.Off) surface.forceRenderingOff = true;
                    else surface.shadowCastingMode = ShadowCastingMode.ShadowsOnly;
                }
                empty = ReadFrame(target, reader);
            }
            finally
            {
                for (int i = 0; i < source.Length; i++)
                    (source[i].shadowCastingMode, source[i].forceRenderingOff) = savedModes[i];
            }

            var before = ReadFrame(target, reader, view + "-off");
            int controlDrift = 0;
            for (int i = 0; i < before.Length; i++)
                if (!before[i].Equals(opening[i])) controlDrift++;
            int width = target.width, height = target.height;
            var mask = new bool[before.Length];
            int occupied = 0, boundary = 0;
            for (int i = 0; i < mask.Length; i++)
            {
                mask[i] = ColorChanged(before[i], empty[i], 4);
                if (mask[i]) occupied++;
            }
            for (int y = 1; y < height - 1; y++)
            for (int x = 1; x < width - 1; x++)
            {
                int i = y * width + x;
                if (mask[i] && !(mask[i - 1] && mask[i + 1] && mask[i - width] && mask[i + width])) boundary++;
            }
            Require(occupied > 1000 && boundary > 100, "There is no useful character silhouette in " + view);

            var wall = checkOcclusion ? FullDepthOccluder() : null;
            var cover = wall ? ReadFrame(target, reader) : null;
            if (wall) wall.SetActive(false);
            try
            {
                foreach (var mode in LineModes)
                {
                    lines.Select(mode);
                    var pixels = mode == CharacterLineMode.Off ? before : ReadFrame(target, reader, view + "-" + mode.ToString().ToLowerInvariant());
                    int outer = 0, inner = 0, interior = 0, occlusionEdge = 0, stray = 0;
                    for (int i = 0; i < pixels.Length; i++)
                    {
                        if (!ColorChanged(pixels[i], before[i], 4)) continue;
                        bool nearDifferent = NearMaskBoundary(mask, i, width, height);
                        if (mask[i])
                        {
                            if (nearDifferent) inner++;
                            else interior++;
                        }
                        else if (nearDifferent) outer++;
                        else if (NearMaskBoundary(projection, i, width, height)) occlusionEdge++;
                        else stray++;
                    }

                    int hiddenChanged = 0;
                    if (wall && mode != CharacterLineMode.Off)
                    {
                        wall.SetActive(true);
                        var occluded = ReadFrame(target, reader);
                        wall.SetActive(false);
                        for (int i = 0; i < cover.Length; i++)
                            if (ColorChanged(cover[i], occluded[i], 4)) hiddenChanged++;
                    }
                    int total = outer + inner + interior + occlusionEdge + stray;
                    lineFrames.AppendLine(FormattableString.Invariant(
                        $"{view},{mode},{frame},{occupied},{boundary},{total},{outer},{inner},{interior},{occlusionEdge},{stray},{hiddenChanged}"));
                    Debug.Log($"SPROUT_CHARACTER_LINE_FRAME view={view} mode={mode} changed={total} outside={outer} interior={interior} occlusionEdge={occlusionEdge} stray={stray} occluded={hiddenChanged}");
                    if (mode != CharacterLineMode.Off)
                        Require(outer > boundary / 4 && stray <= 4 && hiddenChanged == 0,
                            $"Incomplete or misplaced {mode} outline in {view}");
                }
            }
            finally
            {
                if (wall) Destroy(wall);
                lines.Select(CharacterLineMode.Off);
            }
            var restored = ReadFrame(target, reader);
            int residue = 0, significant = 0;
            for (int i = 0; i < before.Length; i++)
            {
                if (!before[i].Equals(restored[i])) residue++;
                if (ColorChanged(before[i], restored[i], 4)) significant++;
            }
            Debug.Log($"SPROUT_CHARACTER_LINE_RESTORE view={view} controlDrift={controlDrift} residue={residue} significant={significant}");
            // Use the same four-code-value threshold as the image and occlusion statistics.
            Require(Time.frameCount == frame && significant == 0,
                $"Turning character lines off left {significant} visible differences in {view}");
        }

        bool[] ReadCharacterProjection(Renderer[] source, RenderTexture target, Texture2D reader)
        {
            const int studyLayer = 30;
            int cullingMask = eye.cullingMask;
            var clearFlags = eye.clearFlags;
            var background = eye.backgroundColor;
            var layers = source.Select(renderer => renderer.gameObject).Distinct()
                .Where(node => (cullingMask & (1 << node.layer)) != 0)
                .Select(node => (node, node.layer)).ToArray();
            try
            {
                // A partially hidden character can leave a thin outline beyond the cover's edge.
                // Compare that trace to the projected character, then test full depth occlusion separately.
                foreach (var (node, _) in layers) node.layer = studyLayer;
                eye.clearFlags = CameraClearFlags.SolidColor;
                eye.backgroundColor = Color.magenta;
                eye.cullingMask = 0;
                var clear = ReadFrame(target, reader);
                eye.cullingMask = 1 << studyLayer;
                var characters = ReadFrame(target, reader);
                var shape = new bool[characters.Length];
                for (int i = 0; i < shape.Length; i++) shape[i] = ColorChanged(characters[i], clear[i], 4);
                return shape;
            }
            finally
            {
                foreach (var (node, layer) in layers) node.layer = layer;
                eye.cullingMask = cullingMask;
                eye.clearFlags = clearFlags;
                eye.backgroundColor = background;
            }
        }

        GameObject FullDepthOccluder()
        {
            var block = GameObject.CreatePrimitive(PrimitiveType.Cube);
            block.name = "Character line study depth blocker";
            block.transform.SetPositionAndRotation(eye.transform.position + eye.transform.forward * 10f, eye.transform.rotation);
            block.transform.localScale = new(2f * eye.orthographicSize * eye.aspect + 1f, 2f * eye.orthographicSize + 1f, .05f);
            var surface = block.GetComponent<MeshRenderer>();
            surface.sharedMaterial = Resources.Load<Material>("HarborArt/Painted");
            surface.shadowCastingMode = ShadowCastingMode.Off;
            return block;
        }

        static bool NearMaskBoundary(bool[] mask, int index, int width, int height)
        {
            const int radius = 4;
            int x = index % width, y = index / width;
            for (int j = Mathf.Max(0, y - radius); j <= Mathf.Min(height - 1, y + radius); j++)
            for (int i = Mathf.Max(0, x - radius); i <= Mathf.Min(width - 1, x + radius); i++)
                if ((i - x) * (i - x) + (j - y) * (j - y) <= radius * radius && mask[j * width + i] != mask[index])
                    return true;
            return false;
        }
    }
}
