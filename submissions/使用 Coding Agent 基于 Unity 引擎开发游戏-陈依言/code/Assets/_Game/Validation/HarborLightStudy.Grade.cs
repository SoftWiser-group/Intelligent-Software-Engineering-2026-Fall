using System;
using System.Collections;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy
    {
        IEnumerator RunGradeStudy()
        {
            PrepareStudy();
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            HarborSceneLooks.SetRelief(true);
            game.World.GroundContact.Select(GroundContactMode.Spec);
            game.World.ShelterLight.Select(ShelterLightMode.Spec);
            game.SetCharacterFinish(CharacterFinishMode.Spec);
            game.SetEdgeStability(EdgeStabilityMode.Off);
            var cameraData = eye.GetUniversalAdditionalCameraData();
            var volume = eye.GetComponent<Volume>();
            Require(volume && volume.enabled && cameraData.renderPostProcessing &&
                cameraData.antialiasing == AntialiasingMode.None, "Color grading must work with antialiasing disabled");
            Require(game.SelectSceneLook("genshin", false) && !volume.enabled && !cameraData.renderPostProcessing,
                "Switching to a neutral look left the previous grade active");
            game.SetEdgeStability(EdgeStabilityMode.Spec);
            Require(cameraData.renderPostProcessing, "A look without a grade still needs its antialiasing pass");

            GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;
            bool ambientOcclusion = game.AmbientOcclusionEnabled;
            game.SetAmbientOcclusion(false);
            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            try
            {
                Weather(false);
                HarborSceneLooks.SetFarmTime(12.5f * 60f);
                game.SelectSceneLook("storybook", false);
                FrameFarm();
                yield return null;
                CompareGrade("farm", target, reader);
                game.SelectSceneLook("wuthering", false);
                FrameSubject(new Vector3(4.66f, .85f, 2.47f), new Vector3(.65f, .67f, -1f), 2.13f);
                yield return null;
                CompareGrade("stall-clear", target, reader);
                float dayWeight = volume.weight;

                Weather(true);
                yield return null;
                Require(volume.weight > 0f && volume.weight < dayWeight, "Rain did not soften the color grade");
                CompareGrade("stall-rain", target, reader);

                Weather(false);
                HarborSceneLooks.SetFarmTime(22f * 60f);
                FrameSubject(new Vector3(-3.27f, .93f, 2.6f), new Vector3(.66f, .91f, -1.4f), 2.85f);
                yield return null;
                Require(volume.weight > 0f && volume.weight < dayWeight, "Night did not soften the color grade");
                CompareGrade("cottage-night", target, reader);
            }
            finally
            {
                HarborSceneLooks.SetColorGradeEnabled(true);
                game.SetAmbientOcclusion(ambientOcclusion);
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }

            FrameFarm();
            HarborSceneLooks.SetFarmTime(12.5f * 60f);
            var measure = MeasureFrames(new[] { false, true }, HarborSceneLooks.SetColorGradeEnabled,
                blocks: 3, startupFrames: 64);
            while (measure.MoveNext()) yield return measure.Current;
        }

        void CompareGrade(string view, RenderTexture target, Texture2D reader)
        {
            HarborSceneLooks.SetColorGradeEnabled(false);
            var baseline = ReadFrame(target, reader, view + "-before", useCameraStack: true);
            HarborSceneLooks.SetColorGradeEnabled(true);
            var graded = ReadFrame(target, reader, view + "-after", useCameraStack: true);
            int changed = 0, darker = 0, brighter = 0;
            long sum = 0;
            for (int i = 0; i < baseline.Length; i++)
            {
                var before = baseline[i];
                var after = graded[i];
                if (Math.Abs(before.r - after.r) >= 4 || Math.Abs(before.g - after.g) >= 4 ||
                    Math.Abs(before.b - after.b) >= 4) changed++;
                int delta = Luma(after) - Luma(before);
                if (delta <= -400) darker++;
                if (delta >= 400) brighter++;
                sum += delta;
            }
            Require(changed > baseline.Length / 20, "The grade did not reach the player image in " + view);
            Debug.Log(FormattableString.Invariant($"SPROUT_GRADE view={view} pixels={changed}/{baseline.Length} darker={darker} brighter={brighter} deltaY={sum/(100.0*baseline.Length):F2}"));
        }
    }
}
